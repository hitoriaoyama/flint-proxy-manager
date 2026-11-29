# Flint Proxy Manager

A small Windows companion app for the Flint 2 router. It imports Happ links and standard subscriptions for VLESS, VMess, Trojan, Shadowsocks, SOCKS, and Hysteria 2, plus Xray JSON outbounds. It can update the router's Discord voice proxy, switch its general proxy between Xray-compatible protocols and Hysteria 2, and manage domains sent through the current general proxy.

Happ remains the profile source; this is a companion app, not a plugin inside Happ. In Happ, swipe right on the server entry, tap the purple arrow, then choose **Copy to Clipboard** or **JSON**. Paste a supported individual link, subscription URL, or Xray JSON object/array. Happ documents link formats in its [protocol guide](https://www.happ.su/main/dev-docs/examples-of-links-and-parameters) and sharing steps in its [configuration sharing guide](https://www.happ.su/main/faq/share-configuration). Encrypted `happ://crypto...` subscriptions are not decoded; standard unencrypted subscriptions are supported. Shadowsocks plugin parameters and unsupported VMess transports are rejected with an error.

## Setup

The interface supports Russian, English, and Simplified Chinese. To change languages, open the last tab (**Settings**), choose a language, and click **Save**. Exit the app from the Windows notification area and launch it again. This guide uses the English interface labels.

1. Install Python 3.10 or newer for Windows with Tkinter.
2. Double-click `setup.bat` once to install the SSH library.
3. Double-click `run.bat`.
4. Enter the router address, username, and password. Optionally select **Remember password**. After a successful login, the password is saved using Windows DPAPI for the current Windows account and filled in next time. Unchecking the box deletes the saved copy. The first SSH connection displays the router host-key fingerprint for you to trust.

The app expects the router's existing Flint 2 setup: Xray at `/usr/bin/xray`, the `xray-discord` service, and proxy scripts under `/opt/proxy-rules`.

The **Statistics** tab reads CPU usage, memory, load averages, uptime, `/overlay` storage, receive/transmit rates for WAN and `br-lan`, and service status including zapret when installed. Auto-refresh runs every five seconds while connected. These are read-only checks and counters.

The **Console** tab runs shell commands on the router over the current SSH connection as the connected user. Commands run one at a time and are not persistent interactive sessions, so terminal editors such as `vi` are not available there. Use **Router Files** to browse directories, open UTF-8 text files up to 2 MB, edit them, and save changes over SSH. Saving replaces the file with a temporary copy in the same directory and preserves its permission bits. Binary files, larger files, and paths the SSH user cannot access cannot be edited. The router needs the standard `base64`, `wc`, `ls`, and `readlink` commands.

## What it changes

- **Discord profile:** updates `/etc/xray_discord/config.json` and restarts `xray-discord` after Xray validates the generated config. Discord Voice selection is VLESS-only; the server must support XUDP/UDP forwarding.
- **General Xray profile:** validates the generated Xray configuration, then switches the general proxy to the selected VLESS, VMess, Trojan, Shadowsocks, SOCKS, or HTTP outbound. This affects domains routed through `ai_proxy` and any other traffic already using the general engine.
- **General Hysteria 2 profile:** replaces server/auth/TLS values in `/etc/hysteria/config.yaml`, preserving the router's SOCKS and TProxy listeners. It saves a backup, restarts the existing service, checks that its process started, then switches the general proxy to Hysteria. If startup fails, it restores the previous config and restarts the service.
- **Proxy status:** the statistics tab reports the active engine and whether Xray, Hysteria 2, redsocks, and Discord listeners are responding. **Restart active proxy** restarts the selected Xray or Hysteria service and refreshes status.
- **Protocol toggle:** **Apply selected profile** selects the chosen Xray-compatible or Hysteria 2 server. **Switch to the current Hysteria profile** returns to the Hysteria profile currently stored on the router.
- **Domain list:** updates only `ai_proxy` domain entries in `/etc/dnsmasq.conf`, then validates and restarts dnsmasq. Domains resolve into the existing `ai_proxy` ipset and use the current general proxy engine. Use **Add YouTube domains** to include the main video, API, and image domains, then apply the list. Changing YouTube hosts under `*.googlevideo.com` and `*.youtube.com` are normalized to their stable parent domains.

## Ping and best server

After importing servers and connecting to the router, click **Test latency and select the best server**. Xray-compatible profiles are measured with a temporary Xray SOCKS listener and three HTTPS handshakes to `1.1.1.1`; Hysteria 2 profiles use Hysteria's native ping command. The app displays the median and selects the lowest successful result. Temporary clients/configs are removed after each measurement; the active proxy configuration is not changed. The probes use different handshakes, so ranking is an estimate rather than a general internet speed test.

Subscription URLs and cached server profiles are saved on the PC in `%APPDATA%\FlintProxyManager\subscriptions.dpapi`, encrypted with Windows DPAPI for the current Windows account. A saved router password is stored separately in `%APPDATA%\FlintProxyManager\router-password.dpapi`, also encrypted with DPAPI. Selected proxy credentials are stored in the router config with root-only permissions (`0600`).

Add subscriptions in the **Subscriptions** tab. Keep several at once, update selected subscriptions or all of them, then select subscriptions and click **Show servers from selected subscriptions**. Cached server lists remain available offline until refreshed. Removing a subscription also removes its local cached profiles.

Xray profiles are validated by the router's Xray binary before replacing the active config; if the service fails to restart, the app restores its backup. Hysteria 2 keeps the existing router-side listeners and restores the prior config if startup fails.

## Restore routing on Flint 2

After connecting over SSH, open **Routing Setup**. The app lists any missing components or reports that everything required is already installed. On a configured router, click **Save recovery kit to PC** to save the proxy clients, services, rules, and current configuration in an encrypted file under `%APPDATA%\FlintProxyManager`. Save a new kit after changing servers or domains.

After a factory reset, complete the router's initial setup, set an administrator password, connect over SSH, and click **Install missing components**. The kit is tied to the same GL-MT6000, firmware version, and Windows account. The app uses the firmware's built-in components, restores services, and restarts DNS without downloading packages. Configure Wi-Fi and WAN separately. If the router's SSH host key changed after the reset, verify the new fingerprint through a trusted connection before updating its entry in `known_hosts`.

### Back up Flint 2 before changing firmware

1. Connect to your working Flint 2 in the app. Open **Backups…**, click **Save to PC…**, and wait for the app to show the path to the `.flintbackup` file.
2. Save the official GL.iNet installation image for the **exact firmware version currently running on your GL-MT6000**. The backup contains the router's standard `sysupgrade` settings archive, Flint Proxy Manager's routing files and service startup links, and a list of installed packages. The firmware, bootloader, USB contents, arbitrary files, and complete copies of third-party apps are outside the scope of the backup. Subscription data stays on the PC. Windows encrypts the backup for the same PC and user account.
3. To roll back, reinstall the original firmware using GL.iNet's instructions and skip carrying over settings from the experimental firmware. Connect to the router by Ethernet, set up administrator access, and connect in the app. If the router's SSH host key changed after flashing, verify the new fingerprint on your router before updating its entry in `known_hosts`.
4. Open **Backups…** and click **Restore from file…**. The app checks the router model, firmware, and MAC address before restoring settings and files. A write failure can leave the restore incomplete. After the app reports success, reboot the router, reconnect using the original address and password, and check DNS and proxy operation. If the log lists missing packages or version differences, install the required package versions separately.
