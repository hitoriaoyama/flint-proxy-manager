package io.github.hitoriaoyama.flint;

import android.app.*;
import android.content.*;
import android.os.*;
import org.json.*;
import java.util.*;
import java.util.concurrent.*;
import static java.nio.charset.StandardCharsets.UTF_8;

public final class MonitorService extends Service {
    static volatile String currentServer="";
    private static final String CHANNEL="flint-monitor";
    private static final int ID=100;
    private static final ExecutorService queue=Executors.newSingleThreadExecutor();
    private volatile boolean stopped;
    private volatile Thread worker;
    private Vault vault;
    private NotificationManager notifications;
    private String previous="";
    private long checked, nextRound, hold;
    private final Map<String,Long> cooldown=new HashMap<>();
    private final List<Profile> profiles=new ArrayList<>();
    private JSONObject settings;
    private boolean voiceFailed;
    private int stale;
    private final Random random=new Random();

    static final class Unsafe extends Exception {}
    static String script(Context c,String name) throws Exception {
        return Profile.read(c.getAssets().open(name+".sh"));
    }
    static String health(Context c,Router r) throws Exception {
        String result=r.read(script(c,"health")).trim();
        if (!result.matches("full|off|(xray|hysteria) (up|down)")) throw new java.io.IOException();
        return result;
    }
    static Router open(JSONObject cfg) throws Exception {
        return new Router(cfg.getString("host"),cfg.getString("password"),cfg.getString("pin"));
    }

    private Notification notification(String status) {
        PendingIntent show=PendingIntent.getActivity(this,0,new Intent(this,MainActivity.class),PendingIntent.FLAG_IMMUTABLE);
        PendingIntent halt=PendingIntent.getService(this,1,new Intent(this,MonitorService.class).setAction("stop"),PendingIntent.FLAG_IMMUTABLE);
        return new Notification.Builder(this,CHANNEL).setSmallIcon(R.drawable.status)
                .setContentTitle("Flint 2  ·  Автовыбор").setContentText(status).setContentIntent(show)
                .setOngoing(true).setOnlyAlertOnce(true).setShowWhen(false)
                .addAction(new Notification.Action.Builder(null,"Остановить",halt).build()).build();
    }
    private void report(String text) {
        if (stopped || previous.equals(text)) return;
        previous=text;
        vault.prefs.edit().putString("status",text).apply();
        notifications.notify(ID,notification(text));
    }
    @Override public void onCreate() {
        vault=new Vault(this);
        currentServer="";
        notifications=getSystemService(NotificationManager.class);
        notifications.createNotificationChannel(new NotificationChannel(CHANNEL,"Связь с Flint 2",NotificationManager.IMPORTANCE_LOW));
    }
    @Override public int onStartCommand(Intent intent,int flags,int startId) {
        if (intent!=null && "stop".equals(intent.getAction()))
            vault.prefs.edit().putBoolean("enabled",false).remove("status").commit();
        if (!vault.enabled()) {
            stopSelf();
            return START_NOT_STICKY;
        }
        startForeground(ID,notification(previous.isEmpty()?"Подключаюсь к роутеру…":previous));
        if (worker==null && !started) {
            started=true;
            queue.execute(this::loop);
        }
        return START_STICKY;
    }
    private boolean started;
    @Override public IBinder onBind(Intent intent) { return null; }
    @Override public void onDestroy() {
        stopped=true;
        Thread thread=worker;
        if (thread!=null && !applying) thread.interrupt();
        stopForeground(STOP_FOREGROUND_REMOVE);
        super.onDestroy();
    }
    private void checkStop() throws InterruptedException {
        if (stopped || !vault.enabled() || Thread.currentThread().isInterrupted()) throw new InterruptedException();
    }
    private void loop() {
        worker=Thread.currentThread();
        try {
            settings=vault.get("config");
            load(false,null);
            while (!stopped && vault.enabled()) {
                try (Router r=open(settings)) {
                    while (!stopped && vault.enabled()) {
                        String state=health(this,r);
                        checked=SystemClock.elapsedRealtime();
                        vault.prefs.edit().putLong("check",System.currentTimeMillis()).apply();
                        if (state.equals("full")) report("Полный VPN включён · автовыбор на паузе");
                        else if (state.equals("off")) report("Выборочная маршрутизация выключена");
                        else if (profiles.isEmpty() && settings.optString("sources").trim().isEmpty()) {
                            report(state.endsWith("up") ? "Туннель работает · только проверка" : "Сбой туннеля · нет подписок");
                        } else {
                            if (state.endsWith("down") && !profiles.isEmpty()) recover(r);
                            if (SystemClock.elapsedRealtime()>=nextRound) {
                                report("Обновляю подписки…");
                                load(true,r);
                                select(r);
                                nextRound=SystemClock.elapsedRealtime()+(profiles.isEmpty() ? 60000L :
                                        settings.optInt("minutes",15)*60000L);
                            } else if (state.endsWith("up")) report(summary(state));
                        }
                        Thread.sleep(10000);
                    }
                } catch (Router.Trust e) {
                    throw new Unsafe();
                } catch (Unsafe | InterruptedException e) { throw e; }
                catch (Exception offline) {
                    report("Нет связи с Flint 2 · повтор через 15 с");
                    Thread.sleep(15000);
                }
            }
        } catch (InterruptedException stoppedNormally) {
            Thread.currentThread().interrupt();
        } catch (Exception error) {
            if (!stopped) {
                report("Проверьте ключ SSH, настройки и состояние роутера");
                vault.enabled(false);
                stopSelf();
            }
        } finally { worker=null; }
    }
    private String summary(String state) {
        if (state.equals("full")) return "Полный VPN включён · автовыбор на паузе";
        if (state.equals("off")) return "Выборочная маршрутизация выключена";
        if (state.endsWith("down")) return "Туннель не отвечает";
        if (profiles.isEmpty()) return "Нет серверов · проверьте подписки";
        return (state.startsWith("xray")?"Xray":"Hysteria 2")+"  ·  Серверы: "+profiles.size()+
                (stale>0?"  ·  ошибок подписок: "+stale:"")+(voiceFailed?"  ·  сбой Voice":"");
    }

    private void load(boolean refresh,Router r) throws Exception {
        JSONObject cache=vault.get("subscriptions"), updated=new JSONObject();
        Map<String,Profile> fresh=new LinkedHashMap<>();
        stale=0;
        for (String line:settings.optString("sources").split("\n")) {
            checkStop();
            String source=line.trim();
            if (source.isEmpty()) continue;
            String id=Profile.hash(source);
            String data=source;
            if (source.startsWith("https://")) {
                data=cache.optString(id,"");
                if (refresh) {
                    try {
                        String result=Profile.download(source);
                        if (Profile.parseAll(result).isEmpty()) throw new java.io.IOException();
                        data=result;
                    } catch (Exception failed) { stale++; }
                    tick(r);
                }
                updated.put(id,data);
            }
            for (Profile p:Profile.parseAll(data)) fresh.put(p.key,p);
        }
        if (refresh) vault.put("subscriptions",updated);
        List<Profile> old=new ArrayList<>(profiles);
        profiles.clear();
        for (Profile p:old) if (fresh.containsKey(p.key)) profiles.add(fresh.remove(p.key));
        profiles.addAll(fresh.values());
    }

    private void tick(Router r) throws Exception {
        checkStop();
        if (SystemClock.elapsedRealtime()-checked<10000) return;
        String state=health(this,r);
        checked=SystemClock.elapsedRealtime();
        vault.prefs.edit().putLong("check",System.currentTimeMillis()).apply();
        if (state.endsWith("down")) recover(r);
    }
    private static String config(Router r,String engine) throws Exception {
        return r.read(engine.equals("hysteria")?"cat /etc/hysteria/config.yaml":"cat /etc/xray_manual/config.json");
    }
    private long probe(Router r,Profile p,int slot) throws Exception {
        checkStop();
        int port=36000+slot*2000+random.nextInt(2000);
        Router.Result res=r.run(script(this,"probe-"+p.engine).replace("@PORT@",String.valueOf(port)),
                p.client(port,true),12);
        if (res.code!=0) return Long.MAX_VALUE;
        try {
            double ms=Double.parseDouble(res.text.trim())*1000;
            return ms>0 && ms<10000 ? Math.round(ms) : Long.MAX_VALUE;
        } catch (NumberFormatException failed) { return Long.MAX_VALUE; }
    }
    private void recover(Router r) throws Exception {
        report("Сбой туннеля · ищу резерв…");
        int tried=0;
        long now=SystemClock.elapsedRealtime();
        String engine=r.read("cat /opt/proxy-rules/current_engine").trim();
        if (!engine.matches("xray|hysteria")) return;
        String active=config(r,engine);
        List<Profile> order=new ArrayList<>(profiles);
        order.sort(Comparator.comparing(p->p.engine.equals(engine) && p.matches(active)));
        for (Profile p:order) {
            checkStop();
            if (cooldown.getOrDefault(p.key,0L)>now) continue;
            long delay=probe(r,p,3);
            if (delay!=Long.MAX_VALUE) {
                String state=health(this,r);
                if (!state.endsWith("down")) return;
                p.ms=delay;
                if (apply(r,p,state,true)) {
                    for (Profile old:profiles) if (old!=p && old.engine.equals(engine) && old.matches(active))
                        cooldown.put(old.key,SystemClock.elapsedRealtime()+300000);
                    hold=SystemClock.elapsedRealtime()+120000;
                    report("Резерв подключён");
                    return;
                }
            }
            cooldown.put(p.key,now+60000);
            if (++tried==5) break;
        }
        report("Нет доступного резерва · проверю снова");
    }

    private void select(Router r) throws Exception {
        if (profiles.isEmpty()) { report("Нет серверов · проверьте подписки"); return; }
        ExecutorService probes=Executors.newFixedThreadPool(3);
        try {
            for (int i=0;i<profiles.size();i+=3) {
                tick(r);
                report("Замер  "+(i+1)+" / "+profiles.size());
                List<Future<Long>> batch=new ArrayList<>();
                for (int j=i;j<Math.min(i+3,profiles.size());j++) {
                    final Profile p=profiles.get(j);
                    final int slot=j-i;
                    batch.add(probes.submit(()->probe(r,p,slot)));
                }
                for (int j=0;j<batch.size();j++) profiles.get(i+j).ms=batch.get(j).get();
            }
        } finally { probes.shutdownNow(); }
        profiles.sort(Comparator.comparingLong(p->p.ms));
        String state=health(this,r);
        if (state.endsWith("down")) { recover(r); return; }
        if (!state.endsWith("up") || SystemClock.elapsedRealtime()<hold) return;
        String engine=state.split(" ")[0];
        String original=config(r,engine);
        long current=Long.MAX_VALUE;
        currentServer="";
        for (Profile p:profiles) if (p.engine.equals(engine) && p.matches(original)) {
            current=p.ms;
            showServer(p);
        }
        int attempts=0;
        for (Profile p:profiles) {
            if (p.ms==Long.MAX_VALUE || p.ms>=current*0.85 || attempts>=3) break;
            if (cooldown.getOrDefault(p.key,0L)>SystemClock.elapsedRealtime()) continue;
            if (apply(r,p,state,false)) break;
            attempts++;
        }
        report(summary(health(this,r)));
    }

    private void showServer(Profile p) {
        String text=p.label+(p.ms==Long.MAX_VALUE?"":"  ·  "+p.ms+" мс");
        currentServer=text;
    }

    private volatile boolean applying;
    private boolean apply(Router r,Profile p,String state,boolean emergency) throws Exception {
        applying=true;
        try { return transact(r,p,state,emergency); }
        finally { applying=false; }
    }

    private boolean transact(Router r,Profile p,String state,boolean emergency) throws Exception {
        checkStop();
        String engine=state.split(" ")[0];
        String original=config(r,p.engine);
        if (!emergency && p.engine.equals(engine) && p.matches(original)) return true;
        boolean bootstrap=r.run("test -s /opt/proxy-rules/fpm-bootstrap","",5).code==0;
        String data=p.uri==null?p.client(10808,bootstrap):p.yaml(original);
        String cmd=script(this,"activate-"+p.engine).replace("@SIZE@",String.valueOf(data.getBytes(UTF_8).length))
                .replace("@SHA@",Profile.hash(original)).replace("@ENGINE@",engine);
        checkStop();
        Router.Result result=r.run(cmd,data,55);
        if (result.code!=0) {
            if (result.text.contains("ROLLBACK_FAILED") || result.text.contains("PROFILE_STALE")) throw new Unsafe();
            return false;
        }
        if (settings.optBoolean("voice") && !stopped) {
            voiceFailed=r.run(script(this,"voice"),p.voice(),35).code!=0;
        }
        vault.prefs.edit().putLong("switch",System.currentTimeMillis()).apply();
        showServer(p);
        return true;
    }
}
