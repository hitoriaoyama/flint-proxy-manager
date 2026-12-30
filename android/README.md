# Flint Proxy Manager for Android 0.1.0

This Android 8+ companion manages an existing Flint 2 selective proxy installation over SSH. It has a Russian interface. Set up routing with the desktop app first. Run Auto Select on only one controller at a time.

## Run

1. Install the signed APK and connect to the router's LAN. Enter its IP address and root password. SSH uses port 22.
2. Check the SSH fingerprint before accepting it. Android prefers the router's ECDSA host key, which can differ from the Ed25519 key used by the desktop app. A changed key blocks reconnection. Verify the router independently before clearing saved settings.
3. Paste one HTTPS subscription or profile per line. Supported formats include plain or Base64 lists of VLESS, Hysteria 2 and Shadowsocks links without plugins. Empty input enables read-only monitoring. Desktop passwords and subscriptions are never embedded in the APK.
4. Choose the measurement interval and the Discord Voice and startup switches. Tap **Запустить в фоне**. Allow notifications for a visible status and stop button. The app encrypts saved settings and subscription cache using an Android Keystore key.
5. The running service resumes after an app update or device reboot and first unlock when startup is enabled. Explicitly stopping Auto Select disables automatic restarts until you start it again. Android force-stop, battery restrictions, Doze and vendor startup controls can prevent or delay background activity. Ensure that the app can reach the home network.

## Behavior

- The foreground service monitors the active SOCKS listener with two HTTPS destinations. The nominal check interval is ten seconds. SSH reconnects after a 15-second delay. Network calls and device sleep can extend both intervals.
- Scheduled rounds refresh subscriptions with a last-known cache fallback. The app compares one HTTPS transfer per profile, up to three in parallel. When the current server is identified, a scheduled replacement must improve the time by more than 15%. Emergency recovery tests cached alternatives without waiting for a full round. Discord Voice follows a successful switch when enabled.
- Full VPN and inactive routing pause selection. This build does not provide desktop setup, backup, file editing, pinned apps or a VPN client for the phone.

## Build on Windows

Install JDK 17, Python 3.11+ with Tk and the desktop dependencies, Android SDK Platform 35 and Build Tools 35.0.0. Set ANDROID_HOME and run `powershell -NoProfile -File android/build.ps1` from the repository root. The script downloads and verifies JSch, exports router commands from the desktop code and signs the APK in dist/android. The signing key and its Windows user-protected password stay in %LOCALAPPDATA%/FlintProxyManager/android-signing. Keep them private and backed up to sign compatible updates. This is a local test build.

## Smoke checks

On an isolated emulator, use a test SSH endpoint with a stable host key and mock responses for the health check and profile probes. Confirm the fingerprint prompt precedes password authentication. Start monitoring, press Home, and check that probes continue. Reboot without launching the activity and check `adb shell dumpsys activity services io.github.hitoriaoyama.flint` for BOOT_COMPLETED and isForeground. Reinstall with `adb install -r` and check for PACKAGE_REPLACED. Verify that manual stop cancels the service and that an update does not restart a stopped service.
