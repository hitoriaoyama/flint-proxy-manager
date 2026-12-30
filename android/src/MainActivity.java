package io.github.hitoriaoyama.flint;

import android.app.*;
import android.content.*;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.os.*;
import android.text.*;
import android.view.*;
import android.widget.*;
import org.json.JSONObject;
import java.text.DateFormat;
import java.util.Date;
import java.util.concurrent.*;

public final class MainActivity extends Activity {
    private static final int NAVY=0xff11283e, BLUE=0xff126457, MUTED=0xff526879, PAPER=0xfff1f5f7;
    private Vault vault;
    private EditText host,pass,sources,minutes;
    private TextView status,stamp,notice;
    private Button start,verify,forget;
    private Switch voice,boot;
    private boolean busy;
    private final ExecutorService io=Executors.newSingleThreadExecutor();
    private final Handler ui=new Handler(Looper.getMainLooper());
    private String previous="";
    private final Runnable update=new Runnable() {
        public void run() { refresh(); ui.postDelayed(this,1200); }
    };

    private int dp(int n) { return Math.round(n*getResources().getDisplayMetrics().density); }
    private GradientDrawable shape(int color,int radius) {
        GradientDrawable d=new GradientDrawable(); d.setColor(color); d.setCornerRadius(dp(radius)); return d;
    }
    private <T extends View> T add(LinearLayout box,T v,int top,int height) {
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,height<0?-2:dp(height));
        lp.topMargin=dp(top); box.addView(v,lp); return v;
    }
    private LinearLayout group(LinearLayout box,int color) {
        LinearLayout v=new LinearLayout(this);
        v.setOrientation(LinearLayout.VERTICAL);
        v.setPadding(dp(18),dp(15),dp(18),dp(17));
        v.setBackground(shape(color,20));
        return add(box,v,12,-1);
    }
    private TextView text(LinearLayout box,String value,int size,int color,boolean bold,int top) {
        TextView t=new TextView(this); t.setText(value); t.setTextSize(size); t.setTextColor(color);
        if (bold) t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setLineSpacing(dp(2),1); return add(box,t,top,-1);
    }
    private EditText field(LinearLayout box,String label,String hint,int type,int height) {
        text(box,label,13,MUTED,true,12);
        EditText e=new EditText(this);
        e.setInputType(type); e.setHint(hint); e.setTextSize(16); e.setTextColor(NAVY); e.setHintTextColor(MUTED);
        e.setPadding(dp(12),dp(9),dp(8),dp(9)); e.setBackground(shape(PAPER,10));
        e.setSaveEnabled(false); e.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
        if (height>54) e.setGravity(Gravity.TOP|Gravity.START);
        else e.setSingleLine(true);
        if ((type & InputType.TYPE_MASK_VARIATION)==InputType.TYPE_TEXT_VARIATION_PASSWORD)
            e.setTransformationMethod(android.text.method.PasswordTransformationMethod.getInstance());
        return add(box,e,5,height);
    }
    private Switch toggle(LinearLayout box,String label) {
        Switch s=new Switch(this); s.setText(label); s.setTextColor(NAVY); s.setTextSize(15);
        s.setSwitchPadding(dp(12)); s.setMinHeight(dp(48)); return add(box,s,4,-1);
    }
    private Button button(LinearLayout box,String label,boolean primary,View.OnClickListener action) {
        Button b=new Button(this); b.setAllCaps(false); b.setText(label); b.setTextSize(16);
        b.setTextColor(primary?Color.WHITE:BLUE); b.setBackground(shape(primary?BLUE:0xffe1f4ef,13));
        b.setOnClickListener(action); return add(box,b,12,50);
    }

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        vault=new Vault(this);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        getWindow().setStatusBarColor(PAPER);
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR);
        ScrollView page=new ScrollView(this); page.setBackgroundColor(PAPER);
        page.setOnApplyWindowInsetsListener((v,insets)->{
            v.setPadding(insets.getSystemWindowInsetLeft(),insets.getSystemWindowInsetTop(),
                         insets.getSystemWindowInsetRight(),insets.getSystemWindowInsetBottom());
            return insets;
        });
        LinearLayout box=new LinearLayout(this); box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(16),dp(22),dp(16),dp(24)); page.addView(box);
        text(box,"FLINT  2     /     PROXY MANAGER",12,BLUE,true,8);
        text(box,"Автовыбор",29,NAVY,true,4);
        LinearLayout card=group(box,NAVY);
        text(card,"СОСТОЯНИЕ ТУННЕЛЯ",12,0xff78e0c6,true,0);
        status=text(card,"",19,Color.WHITE,true,7);
        stamp=text(card,"",13,0xffb8cedf,false,5);
        start=button(box,"Запустить в фоне",true,v->{
            if (vault.enabled()) {
                vault.prefs.edit().putBoolean("enabled",false).remove("status").commit();
                stopService(new Intent(this,MonitorService.class));
                notice.setText("Автовыбор и автозапуск остановлены.");
                refresh();
            } else {
                if (Build.VERSION.SDK_INT>=33 && checkSelfPermission("android.permission.POST_NOTIFICATIONS")!=0)
                    requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"},7);
                else connect(true,null);
            }
        });
        notice=text(box,"Сначала проверьте подключение к Flint 2.",14,BLUE,false,10);
        LinearLayout access=group(box,Color.WHITE);
        text(access,"Роутер",19,NAVY,true,0);
        host=field(access,"Адрес SSH · root, порт 22","192.168.8.1",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_URI,48);
        pass=field(access,"Пароль root","Пароль роутера",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD,48);
        verify=button(access,"Проверить подключение",false,v->connect(false,null));
        LinearLayout options=group(box,Color.WHITE);
        text(options,"Серверы",19,NAVY,true,0);
        sources=field(options,"Подписки HTTPS или отдельные профили","По одной ссылке на строку",
                InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_MULTI_LINE|InputType.TYPE_TEXT_VARIATION_PASSWORD,88);
        text(options,"VLESS, Hysteria 2 и Shadowsocks. Если поле пустое, приложение только проверяет туннель.",14,MUTED,false,8);
        minutes=field(options,"Интервал замеров · от 1 до 1440 минут","15",InputType.TYPE_CLASS_NUMBER,48);
        voice=toggle(options,"Переключать Discord Voice");
        boot=toggle(options,"Автозапуск после перезагрузки");
        text(options,"Проверка туннеля каждые 10 с, пока Android разрешает доступ к сети. Автозапуск действует до ручной остановки.",14,MUTED,false,8);
        text(box,"Запуск сохраняет настройки на устройстве. Используйте автовыбор только на одном устройстве, чтобы избежать одновременных переключений.",14,MUTED,false,14);
        forget=button(box,"Удалить сохранённые данные",false,v->new AlertDialog.Builder(this)
                .setMessage("Удалить пароль, ключ роутера и подписки с этого устройства?")
                .setPositiveButton("Удалить",(dialog,id)->{ vault.prefs.edit().clear().commit(); recreate(); })
                .setNegativeButton("Отмена",null).show());
        setContentView(page);
        try {
            JSONObject cfg=vault.get("config");
            host.setText(cfg.optString("host","192.168.8.1"));
            pass.setText(cfg.optString("password",""));
            sources.setText(cfg.optString("sources",""));
            minutes.setText(""+cfg.optInt("minutes",15));
            voice.setChecked(cfg.optBoolean("voice",true));
            boot.setChecked(vault.prefs.getBoolean("boot",true));
            if (cfg.has("pin")) notice.setText("Ключ роутера сохранён на устройстве.");
        } catch (Exception e) { notice.setText("Не удалось открыть хранилище. Удалите сохранённые данные и подключитесь заново."); }
        host.clearFocus(); box.setFocusableInTouchMode(true); box.requestFocus();
        if (vault.enabled()) {
            try { startForegroundService(new Intent(this,MonitorService.class)); }
            catch (RuntimeException blocked) { notice.setText("Не удалось возобновить службу."); }
        }
        refresh();
    }
    @Override public void onRequestPermissionsResult(int code,String[] permissions,int[] results) {
        super.onRequestPermissionsResult(code,permissions,results);
        if (code==7 && !busy && !vault.enabled()) connect(true,null);
    }
    private void refresh() {
        boolean active=vault.enabled();
        for (View v:new View[]{host,pass,sources,minutes,voice,boot,verify,forget}) v.setEnabled(!active && !busy);
        start.setEnabled(!busy);
        start.setText(active?"Остановить автовыбор":"Запустить в фоне");
        String message=vault.prefs.getString("status","");
        status.setText(active?(message.isEmpty()?"Запускаю…":message):"Автовыбор выключен");
        if (!active && !previous.equals(message) && !message.isEmpty()) notice.setText(message);
        previous=message;
        long checked=vault.prefs.getLong("check",0);
        String time=checked==0?"Проверок пока нет":"Последняя проверка  ·  "+DateFormat.getTimeInstance().format(new Date(checked));
        long changed=vault.prefs.getLong("switch",0);
        if (changed>0) time+="\nСмена сервера  ·  "+DateFormat.getDateTimeInstance(DateFormat.SHORT,DateFormat.SHORT).format(new Date(changed));
        if (active && !MonitorService.currentServer.isEmpty())
            time+="\n"+MonitorService.currentServer;
        stamp.setText(time);
    }
    private void connect(boolean run,String trusted) {
        final String ip=host.getText().toString().trim(), password=pass.getText().toString();
        final String lines=sources.getText().toString().trim();
        final int delay;
        try {
            delay=Integer.parseInt(minutes.getText().toString());
            if (!android.util.Patterns.IP_ADDRESS.matcher(ip).matches() || password.isEmpty() || delay<1 || delay>1440)
                throw new IllegalArgumentException();
            if (run && !lines.isEmpty()) for (String line:lines.split("\n")) {
                if (!line.trim().isEmpty() && !line.trim().startsWith("https://")) Profile.parse(line.trim());
            }
        } catch (Exception e) { notice.setText("Проверьте IP, пароль, интервал и формат ссылок."); return; }
        final boolean follow=voice.isChecked(), auto=boot.isChecked();
        busy=true; refresh(); notice.setText("Проверяю ключ SSH и состояние туннеля…");
        io.execute(()->{
            try {
                JSONObject saved=vault.get("config");
                String known=ip.equals(saved.optString("host"))?saved.optString("pin",""):"";
                String pin=trusted==null?known:trusted;
                try (Router r=new Router(ip,password,pin)) {
                    String route=MonitorService.health(this,r);
                    if (run) vault.put("config",Profile.obj("host",ip,"password",password,"pin",pin,
                            "sources",lines,"minutes",delay,"voice",follow));
                    ui.post(()->{
                        if (isDestroyed()) return;
                        busy=false;
                        if (run) {
                            vault.prefs.edit().putBoolean("boot",auto).putString("status","Подключаюсь…")
                                    .remove("check").commit();
                            vault.enabled(true);
                            try {
                                startForegroundService(new Intent(this,MonitorService.class));
                                notice.setText(auto?"Автозапуск включён. Для изменения настроек остановите службу.":"Служба запущена без автозапуска.");
                            } catch (RuntimeException blocked) {
                                vault.enabled(false);
                                notice.setText("Android запретил запуск службы.");
                            }
                        } else {
                            verifiedHost=ip; verifiedKey=pin;
                            notice.setText("SSH подключён. "+(route.endsWith("up")?"Туннель работает.":route.equals("full")?
                                    "Включён полный VPN.":"Туннель не отвечает или выключен."));
                        }
                        refresh();
                    });
                }
            } catch (Router.Trust e) {
                ui.post(()->{
                    if (isDestroyed()) return;
                    busy=false; refresh();
                    if (trusted!=null || (!verifiedHost.isEmpty() && ip.equals(verifiedHost) && !verifiedKey.equals(e.fingerprint))) {
                        notice.setText("Ключ SSH изменился. Проверьте роутер."); return;
                    }
                    try {
                        JSONObject saved=vault.get("config");
                        if (ip.equals(saved.optString("host")) && saved.has("pin")) {
                            notice.setText("Ключ SSH изменился. Подключение заблокировано."); return;
                        }
                    } catch (Exception blocked) { return; }
                    if (ip.equals(verifiedHost) && e.fingerprint.equals(verifiedKey)) { connect(run,verifiedKey); return; }
                    notice.setText("Требуется подтверждение ключа SSH.");
                    new AlertDialog.Builder(this).setTitle("Ключ SSH · "+ip)
                        .setMessage("Сверьте отпечаток ключа вашего Flint 2 перед отправкой пароля.\n\n"+e.fingerprint)
                        .setPositiveButton("Доверять",(d,i)->connect(run,e.fingerprint)).setNegativeButton("Отмена",null).show();
                });
            } catch (Exception e) {
                ui.post(()->{ if (!isDestroyed()) {busy=false; refresh(); notice.setText("Проверьте Wi-Fi, пароль root и настройку маршрутизации Flint 2.");} });
            }
        });
    }
    private String verifiedHost="", verifiedKey="";
    @Override protected void onResume() { super.onResume(); update.run(); }
    @Override protected void onPause() { ui.removeCallbacks(update); super.onPause(); }
    @Override protected void onDestroy() { io.shutdownNow(); super.onDestroy(); }
}
