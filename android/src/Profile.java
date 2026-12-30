package io.github.hitoriaoyama.flint;

import org.json.*;
import java.util.*;
import java.net.*;
import java.io.*;
import java.security.MessageDigest;
import static java.nio.charset.StandardCharsets.UTF_8;

final class Profile {
    final String engine, uri, key, label;
    final JSONObject outbound;
    long ms;
    Profile(String uri, JSONObject outbound, String name) throws Exception {
        this.uri = uri;
        this.outbound = outbound;
        engine = uri == null ? "xray" : "hysteria";
        key = hash(uri == null ? outbound.toString() : uri);
        String clean=name.replaceAll("\\p{Cntrl}", "");
        label = clean.isEmpty() || clean.contains("://") ? engine + " · " + key.substring(0,6)
                : clean.substring(0, Math.min(42, clean.length()));
    }

    static String hash(String data) throws Exception {
        StringBuilder text = new StringBuilder();
        for (byte b : MessageDigest.getInstance("SHA-256").digest(data.getBytes(UTF_8)))
            text.append(String.format(Locale.ROOT, "%02x", b & 255));
        return text.toString();
    }

    static JSONObject obj(Object... fields) throws JSONException {
        JSONObject o = new JSONObject();
        for (int i=0; i<fields.length; i+=2) o.put((String)fields[i],fields[i+1]);
        return o;
    }
    static JSONArray array(Object value) { return new JSONArray().put(value); }
    static String decode(String s) throws Exception { return URLDecoder.decode(s.replace("+","%2B"), "UTF-8"); }
    static String base64(String s) {
        return new String(Base64.getDecoder().decode(s.replaceAll("\\s","").replace('-','+').replace('_','/')), UTF_8);
    }

    static Profile parse(String raw) throws Exception {
        String[] parts = raw.split("#",2);
        String name = parts.length == 2 ? decode(parts[1]) : "";
        String link = parts[0].replaceFirst("^hy2://","hysteria2://");
        if (link.startsWith("hysteria2://") && link.contains("@"))
            return new Profile(link, null, name);
        if (link.startsWith("ss://") && !link.contains("@"))
            link = "ss://" + base64(link.substring(5).split("\\?")[0]);
        URI u = new URI(link);
        if (u.getHost()==null || u.getPort()<1 || u.getPort()>65535 || u.getUserInfo()==null) throw new IOException();
        Map<String,String> p = new HashMap<>();
        if (u.getRawQuery()!=null) for (String item : u.getRawQuery().split("&")) {
            String[] pair=item.split("=",2);
            if (pair.length==2) p.put(pair[0].toLowerCase(Locale.ROOT),decode(pair[1]));
        }
        if ("ss".equals(u.getScheme()) && !p.containsKey("plugin")) {
            String auth = u.getUserInfo();
            String[] partsSS = (auth.contains(":") ? auth : base64(auth)).split(":",2);
            JSONObject server = obj("address",u.getHost(),"port",u.getPort(),"method",partsSS[0],"password",partsSS[1]);
            return new Profile(null, obj("protocol","shadowsocks","settings",obj("servers",array(server)),
                    "streamSettings",obj("network","tcp","security","none"),"tag","proxy"), name);
        }
        if (!"vless".equals(u.getScheme())) throw new IOException();
        JSONObject user = obj("id",u.getUserInfo(),"encryption",p.getOrDefault("encryption","none"));
        if (p.containsKey("flow")) user.put("flow",p.get("flow"));
        JSONObject server = obj("address",u.getHost(),"port",u.getPort(),"users",array(user));
        String type=p.getOrDefault("type","tcp"), sec=p.getOrDefault("security","none");
        String host=p.getOrDefault("host",""), path=p.getOrDefault("path","/");
        JSONObject stream = obj("network",type,"security",sec);
        if ("reality".equals(sec)) {
            JSONObject r=obj("show",false,"fingerprint",p.getOrDefault("fp","firefox"));
            r.put("serverName",p.get("sni")).put("publicKey",p.get("pbk"))
             .put("shortId",p.get("sid")).put("spiderX",p.get("spx"));
            stream.put("realitySettings",r);
        } else if ("tls".equals(sec)) {
            JSONObject tls=obj("allowInsecure",false);
            tls.put("serverName",p.get("sni")).put("fingerprint",p.get("fp"));
            if (p.containsKey("alpn")) tls.put("alpn",new JSONArray(Arrays.asList(p.get("alpn").split(","))));
            stream.put("tlsSettings",tls);
        } else if (!"none".equals(sec)) throw new IOException();
        if ("ws".equals(type)) stream.put("wsSettings",obj("path",path,"headers",host.isEmpty()?obj():obj("Host",host)));
        else if ("xhttp".equals(type)) stream.put("xhttpSettings",obj("host",host,"path",path,"mode",p.getOrDefault("mode","auto")));
        else if ("grpc".equals(type)) stream.put("grpcSettings",obj("serviceName",p.getOrDefault("servicename","")));
        else if (!"tcp".equals(type) && !"raw".equals(type)) throw new IOException();
        return new Profile(null,obj("protocol","vless","settings",obj("vnext",array(server)),
                "streamSettings",stream,"tag","proxy"),name);
    }

    static List<Profile> parseAll(String data) {
        List<Profile> result=new ArrayList<>();
        if (!data.contains("://")) {
            try { data=base64(data); } catch (IllegalArgumentException ex) { return result; }
        }
        for (String line : data.split("\\r?\\n")) {
            try { result.add(parse(line.trim())); } catch (Exception ignored) {}
            if (result.size()>=500) break;
        }
        return result;
    }

    static String read(InputStream input) throws IOException {
        try (InputStream in=input; ByteArrayOutputStream out=new ByteArrayOutputStream()) {
            byte[] buf=new byte[8192];
            int n;
            while ((n=in.read(buf))!=-1) {
                if (out.size()+n>2000000) throw new IOException();
                out.write(buf,0,n);
            }
            return new String(out.toByteArray(),UTF_8);
        }
    }

    static String download(String url) throws Exception {
        if (!url.startsWith("https://")) throw new IOException();
        HttpURLConnection conn=(HttpURLConnection)new URL(url).openConnection();
        conn.setConnectTimeout(6000);
        conn.setReadTimeout(10000);
        conn.setRequestProperty("User-Agent","Flint-Proxy-Manager/1.0");
        try {
            if (conn.getResponseCode()!=200 || !"https".equals(conn.getURL().getProtocol())) throw new IOException();
            return read(conn.getInputStream());
        } finally { conn.disconnect(); }
    }

    String client(int port, boolean bootstrapped) throws Exception {
        if (uri!=null) return obj("server",uri,"socks5",obj("listen","127.0.0.1:"+port)).toString();
        boolean live=port==10808;
        JSONObject in=obj("listen",live && !bootstrapped ? "0.0.0.0":"127.0.0.1","port",port,
                "protocol","socks","settings",obj("auth","noauth","udp",live));
        JSONArray outputs=array(outbound);
        if (live) outputs.put(obj("protocol","freedom","settings",obj(),"tag","direct"));
        return obj("log",obj("loglevel","warning"),"inbounds",array(in),"outbounds",outputs).toString();
    }

    String voice() throws Exception {
        JSONObject out=uri==null ? new JSONObject(outbound.toString()) : obj("protocol","socks",
                "settings",obj("servers",array(obj("address","127.0.0.1","port",10810))));
        if ("vless".equals(out.optString("protocol")))
            out.put("mux",obj("enabled",true,"xudpConcurrency",16,"xudpProxyUDP443","allow"));
        out.put("tag","discord-voice");
        JSONObject in=obj("listen","127.0.0.1","port",10054,"protocol","dokodemo-door",
                "settings",obj("network","udp","followRedirect",true),
                "streamSettings",obj("sockopt",obj("tproxy","tproxy")),"tag","discord-udp-in");
        return obj("log",obj("loglevel","warning"),"inbounds",array(in),"outbounds",array(out),
                "routing",obj("rules",array(obj("type","field","inboundTag",array("discord-udp-in"),
                        "outboundTag","discord-voice")))).toString();
    }

    String yaml(String source) throws Exception {
        StringBuilder out=new StringBuilder();
        boolean skip=false, seen=false;
        for (String line:source.split("\n")) {
            if (!line.isEmpty() && !Character.isWhitespace(line.charAt(0))) {
                String k=line.split(":",2)[0].trim();
                skip=k.equals("auth")||k.equals("tls")||k.equals("obfs");
                if (k.equals("server")) {
                    if (seen) throw new IOException();
                    line="server: "+JSONObject.quote(uri).replace("\\/","/");
                    seen=true;
                }
            }
            if (!skip) out.append(line).append('\n');
        }
        if (!seen) throw new IOException();
        return out.toString();
    }

    boolean matches(String config) {
        try {
            if (uri==null) return new JSONObject(config).getJSONArray("outbounds").getJSONObject(0)
                    .toString().equals(outbound.toString());
            for (String line : config.split("\n")) if (line.startsWith("server:")) {
                String value = new JSONArray("["+line.substring(7)+"]").getString(0);
                return value.split("#",2)[0].equals(uri);
            }
        } catch (Exception ignored) {}
        return false;
    }
}
