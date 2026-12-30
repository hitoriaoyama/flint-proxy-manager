package io.github.hitoriaoyama.flint;

import com.jcraft.jsch.*;
import java.io.*;
import java.security.MessageDigest;
import java.util.Base64;
import java.util.concurrent.TimeUnit;
import static java.nio.charset.StandardCharsets.UTF_8;

final class Router implements AutoCloseable {
    static final class Trust extends IOException {
        final String fingerprint;
        Trust(String value) { fingerprint = value; }
    }

    private static final class Pins implements HostKeyRepository {
        String observed;
        final String expected;
        Pins(String expected) { this.expected = expected; }
        public int check(String host, byte[] key) {
            try {
                observed = "SHA256:" + Base64.getEncoder().withoutPadding().encodeToString(
                        MessageDigest.getInstance("SHA-256").digest(key));
                return observed.equals(expected) ? OK : CHANGED;
            } catch (Exception e) { return CHANGED; }
        }
        public HostKey[] getHostKey() { return new HostKey[0]; }
        public HostKey[] getHostKey(String h, String t) { return getHostKey(); }
        public String getKnownHostsRepositoryID() { return "Flint"; }
        public void add(HostKey h, UserInfo u) {}
        public void remove(String h, String t) {}
        public void remove(String h, String t, byte[] k) {}
    }

    final Session session;
    Router(String host, String password, String pinned) throws Exception {
        Pins pins = new Pins(pinned);
        session = new JSch().getSession("root", host, 22);
        session.setHostKeyRepository(pins);
        session.setConfig("StrictHostKeyChecking", "yes");
        session.setConfig("server_host_key", "ecdsa-sha2-nistp256,rsa-sha2-512,rsa-sha2-256");
        session.setConfig("kex", "ecdh-sha2-nistp256,diffie-hellman-group14-sha256");
        session.setConfig("cipher.c2s", "aes128-ctr,aes256-ctr");
        session.setConfig("cipher.s2c", "aes128-ctr,aes256-ctr");
        session.setConfig("PreferredAuthentications", "password");
        session.setPassword(password);
        try {
            session.connect(8000);
            session.setServerAliveInterval(15000);
            session.setServerAliveCountMax(2);
        } catch (Exception e) {
            session.disconnect();
            if (pins.observed != null && !pins.observed.equals(pinned)) throw new Trust(pins.observed);
            throw e;
        }
    }

    static final class Result {
        final int code;
        final String text;
        Result(int code, String text) { this.code = code; this.text = text; }
        String checked() throws IOException {
            if (code != 0) throw new IOException("Router command failed");
            return text;
        }
    }

    Result run(String command, String data, int seconds) throws Exception {
        ChannelExec channel = (ChannelExec) session.openChannel("exec");
        try {
            channel.setCommand(command);
            channel.setInputStream(new ByteArrayInputStream(data.getBytes(UTF_8)));
            channel.setErrStream(new OutputStream() {
                public void write(int b) {}
                public void write(byte[] b, int offset, int len) {}
            });
            InputStream stream = channel.getInputStream();
            channel.connect(6000);
            long deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(seconds);
            ByteArrayOutputStream output = new ByteArrayOutputStream();
            byte[] buf = new byte[4096];
            while (true) {
                if (Thread.currentThread().isInterrupted()) throw new InterruptedException();
                if (System.nanoTime() > deadline || output.size() > 262144) throw new IOException("SSH timeout");
                if (stream.available() > 0) {
                    int n = stream.read(buf);
                    if (n > 0) output.write(buf, 0, n);
                } else if (channel.isClosed()) break;
                else Thread.sleep(25);
            }
            if (channel.getExitStatus() < 0) throw new IOException("SSH interrupted");
            return new Result(channel.getExitStatus(), new String(output.toByteArray(), UTF_8));
        } finally { channel.disconnect(); }
    }

    String read(String command) throws Exception { return run(command, "", 12).checked(); }
    public void close() { session.disconnect(); }
}
