package io.github.hitoriaoyama.flint;

import android.content.*;
import android.security.keystore.*;
import javax.crypto.*;
import javax.crypto.spec.GCMParameterSpec;
import java.security.KeyStore;
import java.util.Base64;
import org.json.JSONObject;
import static java.nio.charset.StandardCharsets.UTF_8;

final class Vault {
    private static final String ALIAS="flint.local.v1";
    final SharedPreferences prefs;
    Vault(Context context) { prefs=context.getSharedPreferences("settings",Context.MODE_PRIVATE); }

    private static synchronized SecretKey key() throws Exception {
        KeyStore ks=KeyStore.getInstance("AndroidKeyStore");
        ks.load(null);
        if (ks.containsAlias(ALIAS)) return (SecretKey)ks.getKey(ALIAS,null);
        KeyGenerator g=KeyGenerator.getInstance("AES","AndroidKeyStore");
        g.init(new KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256).build());
        return g.generateKey();
    }
    void put(String id,JSONObject obj) throws Exception {
        Cipher c=Cipher.getInstance("AES/GCM/NoPadding");
        c.init(Cipher.ENCRYPT_MODE,key());
        c.updateAAD(id.getBytes(UTF_8));
        String value=Base64.getEncoder().encodeToString(c.getIV())+"."+
                Base64.getEncoder().encodeToString(c.doFinal(obj.toString().getBytes(UTF_8)));
        if (!prefs.edit().putString(id,value).commit()) throw new java.io.IOException();
    }
    JSONObject get(String id) throws Exception {
        String data=prefs.getString(id,null);
        if (data==null) return new JSONObject();
        String[] parts=data.split("\\.");
        Cipher c=Cipher.getInstance("AES/GCM/NoPadding");
        c.init(Cipher.DECRYPT_MODE,key(),new GCMParameterSpec(128,Base64.getDecoder().decode(parts[0])));
        c.updateAAD(id.getBytes(UTF_8));
        return new JSONObject(new String(c.doFinal(Base64.getDecoder().decode(parts[1])),UTF_8));
    }
    boolean enabled() { return prefs.getBoolean("enabled",false); }
    void enabled(boolean value) { prefs.edit().putBoolean("enabled",value).commit(); }
}
