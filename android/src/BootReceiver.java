package io.github.hitoriaoyama.flint;

import android.content.*;

public final class BootReceiver extends BroadcastReceiver {
    @Override public void onReceive(Context context,Intent intent) {
        String action=intent.getAction();
        if (!Intent.ACTION_BOOT_COMPLETED.equals(action) && !Intent.ACTION_MY_PACKAGE_REPLACED.equals(action)) return;
        Vault state=new Vault(context);
        if (state.enabled() && state.prefs.getBoolean("boot",false)) {
            try { context.startForegroundService(new Intent(context,MonitorService.class)); }
            catch (IllegalStateException | SecurityException blocked) {
                state.prefs.edit().putString("status","Android запретил автозапуск. Откройте приложение.").apply();
            }
        }
    }
}
