# Flint Proxy Manager

A small Windows companion app for the Flint 2 router. It imports Happ links and standard subscriptions for VLESS, VMess, Trojan, Shadowsocks, SOCKS, and Hysteria 2, plus Xray JSON outbounds. It can update the router's Discord voice proxy, switch its general proxy between Xray-compatible protocols and Hysteria 2, and manage domains sent through the current general proxy.

Happ remains the profile source; this is a companion app, not a plugin inside Happ. In Happ, swipe right on the server entry, tap the purple arrow, then choose **Copy to Clipboard** or **JSON**. Paste a supported individual link, subscription URL, or Xray JSON object/array. Happ documents link formats in its [protocol guide](https://www.happ.su/main/dev-docs/examples-of-links-and-parameters) and sharing steps in its [configuration sharing guide](https://www.happ.su/main/faq/share-configuration). Encrypted `happ://crypto...` subscriptions are not decoded; standard unencrypted subscriptions are supported. Shadowsocks plugin parameters and unsupported VMess transports are rejected with an error.

## Android preview

[Download the Android 0.1.0 APK and checksum](https://github.com/hitoriaoyama/flint-proxy-manager/releases/tag/android-v0.1.0) for Android 8 or later. This preview manages Auto Select on a Flint 2 with selective routing already configured. It has a Russian interface. Run Auto Select on one device at a time. See the [Android setup guide](android/README.md) for SSH pairing, subscriptions and background startup.

## Windows installer

Download the Windows x64 build from [GitHub Releases](https://github.com/hitoriaoyama/flint-proxy-manager/releases/latest). Choose the file with `Setup` in its name to install for the current user and add a Start menu shortcut. The other `.exe` runs without installation. Both include Python and the app dependencies. Close any running copy from the notification area before updating.

## Run from source

The interface supports Russian, English, Simplified Chinese, and Japanese. To change languages, open **Settings** in the sidebar, choose a language, and click **Save**. Exit the app from the Windows notification area and launch it again. This guide uses the English interface labels.

1. Install Python 3.10 or newer for Windows with Tkinter.
2. Double-click `setup.bat` once to install the SSH library.
3. Double-click `run.bat`.
4. Enter the router address, username, and password. Optionally select **Remember password**. After a successful login, the password is saved using Windows DPAPI for the current Windows account and filled in next time. Unchecking the box deletes the saved copy. The first SSH connection displays the router host-key fingerprint for you to trust.

After connecting to a factory-reset Flint 2, open **Routing setup** and click **Set up router**. The app can also use an existing compatible routing setup.

The **Statistics** tab reads CPU usage, memory, load averages, uptime, `/overlay` storage, receive/transmit rates for WAN and `br-lan`, and service status including zapret when installed. Auto-refresh runs every five seconds while this page is open and the window is visible. These are read-only checks and counters.

The **Console** tab runs shell commands on the router over the current SSH connection as the connected user. Commands run one at a time and are not persistent interactive sessions, so terminal editors such as `vi` are not available there. Use **Router Files** to browse directories, open UTF-8 text files up to 2 MB, edit them, and save changes over SSH. Saving replaces the file with a temporary copy in the same directory and preserves its permission bits. Binary files, larger files, and paths the SSH user cannot access cannot be edited. The router needs the standard `base64`, `wc`, `ls`, and `readlink` commands.

### Build the Windows installer

With PyInstaller installed in the same Python environment as the app dependencies, run `.\installer\build.ps1`. The script uses the Windows .NET Framework C# compiler and writes the installer and its SHA-256 checksum to `dist/release`.

## Chinese edition (CN) and a missing VPN menu

GL.iNet says its [CN firmware omits VPN functionality](https://forum.gl-inet.com/t/how-to-migrate-vpn-client-wireguard-openvpn-backend-modules-to-the-new-format-without-a-full-device-reset/71120). On stock GL-MT6000 routers, the **Connection** page shows the region used by GL.iNet firmware, the factory region if it differs, and the configured Wi-Fi country. GL.iNet uses the firmware override when present and falls back to the factory region. The **Change region CN → US…** button appears when both the firmware and hardware regions are CN. The button saves an encrypted factory partition backup on your PC, checks that the partition still matches the backup, then writes two bytes and reboots after confirmation. Language and hardware region are separate settings.

On a stock Flint 2, you can check the hardware region over SSH:

```sh
cat /proc/gl-hw-info/country_code
```

GL.iNet [does not provide an official CN-to-Global conversion](https://forum.gl-inet.com/t/flint-2-gl-mt6000-cn-to-global/48523/2). The following [community workaround](https://github.com/wifiway123/gl-country/blob/main/README.md) writes directly to the factory region field on the **GL-MT6000 with its original partition layout**. Only consider it if the VPN menu is missing, the check above prints `CN`, and the two bytes at offset 136 below read exactly `CN`. A firmware build that omits the VPN components may still require a compatible firmware or the missing components.

1. Before writing, back up `/dev/mmcblk0p2` and copy the image off the router. The app's settings backup does not include this partition. Run this from an authenticated SSH shell on the router, then copy `/tmp/flint-factory.bin` to a private location on your PC.

   ```sh
   (umask 077; dd if=/dev/mmcblk0p2 of=/tmp/flint-factory.bin bs=64K)
   dd if=/dev/mmcblk0p2 bs=1 skip=136 count=2 2>/dev/null; printf '\n'
   ```

2. After saving the backup, run the guarded write over SSH. It sends exactly two bytes. An ordinary `echo "US"` adds a newline and would overwrite an extra byte.

   ```sh
   [ "$(cat /tmp/sysinfo/board_name)" = glinet,gl-mt6000 ] &&
   [ -f /etc/glversion ] &&
   [ "$(cat /proc/gl-hw-info/country_code)" = CN ] &&
   [ "$(dd if=/dev/mmcblk0p2 bs=1 skip=136 count=2 2>/dev/null)" = CN ] &&
   printf '%s' US | dd of=/dev/mmcblk0p2 bs=1 seek=136 count=2 conv=notrunc &&
   sync &&
   [ "$(dd if=/dev/mmcblk0p2 bs=1 skip=136 count=2 2>/dev/null)" = US ] &&
   reboot
   ```

   If a check fails or the bytes differ, stop. Use the app button or the manual steps above from a local connection. Use Wi-Fi settings allowed in your location.

## Connection overview

The **Connection** page shows the routing mode, the active proxy or tunnel type, and router DNS configuration. The app refreshes this status while the page is open and visible. Connection and router actions are available from the same page. Other tools are in the sidebar, and **Show output** opens the live output panel. Click **Check internet and DNS** to check this PC's public IPv4 and IPv6 with Cloudflare and request a DNS answer from the router. These results apply to the test destinations. DNS reachability alone does not verify how the router forwarded the query.

## What it changes

- **Discord profile:** updates `/etc/xray_discord/config.json` and restarts `xray-discord` after Xray validates the generated config. Discord Voice selection is VLESS-only; the server must support XUDP/UDP forwarding.
- **Switch Discord Voice with the main server:** both automatic selection modes update Discord Voice alongside the selected server. Hysteria 2 uses the router's Hysteria SOCKS listener for UDP. HTTP-only profiles are excluded while this option is enabled. A server must support UDP forwarding for voice calls.
- **General Xray profile:** validates the generated Xray configuration, then switches the general proxy to the selected VLESS, VMess, Trojan, Shadowsocks, SOCKS, or HTTP outbound. This affects domains routed through `ai_proxy` and any other traffic already using the general engine.
- **General Hysteria 2 profile:** replaces server/auth/TLS values in `/etc/hysteria/config.yaml`, preserving the router's SOCKS and TProxy listeners. It saves a backup, restarts the existing service, and verifies HTTPS through the new profile before switching the general proxy. On failure it restores the previous profile.
- **Proxy status:** the statistics tab shows the Xray, Hysteria 2, redsocks, and Discord listeners and checks HTTPS through the active engine. **Restart active proxy** verifies HTTPS before reapplying routing. If an older router switch script changes the active port or Discord chain and then fails, the app restores those settings.
- **Protocol toggle:** **Apply selected profile** selects the chosen Xray-compatible or Hysteria 2 server. **Switch to the current Hysteria profile** returns to the Hysteria profile currently stored on the router.
- **Domain list:** updates only `ai_proxy` domain entries in `/etc/dnsmasq.conf`, then validates and restarts dnsmasq. Domains resolve into the existing `ai_proxy` ipset and use the current general proxy engine. Use **Add YouTube domains** to include the main video, API, and image domains, then apply the list. Use **Add .jp zone** to add the entire Japanese domain suffix, including .co.jp. Changing YouTube hosts under `*.googlevideo.com` and `*.youtube.com` are normalized to their stable parent domains.

The **Sites** page includes domain presets for ChatGPT, Gemini, Claude, X, Discord, WhatsApp, Threads, and GitHub. The Threads preset includes threads.com, threads.net, and shared Instagram media domains. The GitHub preset covers the website, HTTPS Git, release downloads, Pages, and GitHub Packages. Use the service buttons or **Add all presets**, then click **Apply list to router**. The presets merge with your existing domain list. Discord Voice has its own routing configuration.

## Ping and best server

After importing servers and connecting to the router, click **Test latency and select the best server**. Xray-compatible profiles are measured with a temporary Xray SOCKS listener and three HTTPS handshakes to `1.1.1.1`; Hysteria 2 profiles use Hysteria's native ping command. The app displays the median and selects the lowest successful result. Temporary clients/configs are removed after each measurement; the active proxy configuration is not changed. The probes use different handshakes, so ranking is an estimate rather than a general internet speed test.

Subscription URLs and cached server profiles are saved on the PC in `%APPDATA%\FlintProxyManager\subscriptions.dpapi`, encrypted with Windows DPAPI for the current Windows account. A saved router password is stored separately in `%APPDATA%\FlintProxyManager\router-password.dpapi`, also encrypted with DPAPI. Selected proxy credentials are stored in the router config with root-only permissions (`0600`).

In **Subscriptions**, copy one subscription URL, click **Paste from clipboard** and then **Add**. Both **Subscriptions** and **Servers** support Ctrl+V, Shift+Insert and right-click paste. Pasting alone does not save or fetch a subscription.

Keep several subscriptions at once, update selected subscriptions or all of them, then select subscriptions and click **Show servers from selected subscriptions**. Cached server lists remain available offline until refreshed. Removing a subscription also removes its local cached profiles.

Xray profiles are validated by the router's Xray binary before replacing the active config. Hysteria 2 keeps the existing router-side listeners. The app restores the previous profile if startup or the routing switch fails.

## Restore routing on Flint 2

After connecting over SSH, open **Routing Setup**. The app lists any missing components or reports that everything required is already installed. On a configured router, click **Save recovery kit to PC** to save the proxy clients, services, rules, and current configuration in an encrypted file under `%APPDATA%\FlintProxyManager`. Save a new kit after changing servers or domains.

On a stock Flint 2 running GL.iNet 4.9.x, connect over SSH as root and click **Set up router**. The app installs verified ARM64 clients, installs missing redsocks and ipset packages, and prepares DNS, selective routing, and service startup. The firmware must provide dnsmasq with ipset, TUN, and WireGuard support. The app disables hardware acceleration and briefly restarts DNS during setup. Choose an available server in the setup window to activate routing and test the proxy. You can also choose a server later under **Servers**. The setup window reports component readiness, server selection, and the DNS and HTTPS probe results separately.

If setup fails, the router attempts to restore the previous settings and remove proxy client files added in that operation. Packages installed through the firmware package manager are retained so setup can be retried. The setup window names any retained packages and shows where saved files are kept if rollback is incomplete.

**Download Xray and Hysteria 2 to PC** caches verified client and package files. With these files cached, the PC can perform setup over SSH while the router has no external internet connection. Run **Set up router** again to check an existing installation or repair missing components installed by the app. Existing VPN profiles and domain rules are retained. **Restore from recovery kit** adds missing saved domains to the current list and can recover a missing active VPN profile. The router restores missing files as a group and rolls back that group if a file cannot be written. Service activation follows as a separate step, so you can retry it with the recovered files in place. The setup window shows the kit's date and how many domains it can restore.

After a factory reset, set an administrator password, connect over SSH, and click **Set up router**. If you have a compatible kit, click **Restore from recovery kit** to recover saved domains. To restore missing service files and saved proxy profiles from a kit, use **Restore from recovery kit** before running the new setup. The kit is tied to the same GL-MT6000, firmware version, and Windows account. Configure Wi-Fi and WAN separately. If the router's SSH host key changed after the reset, verify the new fingerprint through a trusted connection before updating its entry in `known_hosts`.

### Back up Flint 2 before changing firmware

1. Connect to your working Flint 2 in the app. Open **Backups…**, click **Save to PC…**, and wait for the app to show the path to the `.flintbackup` file.
2. Save the official GL.iNet installation image for the **exact firmware version currently running on your GL-MT6000**. The backup contains the router's standard `sysupgrade` settings archive, Flint Proxy Manager's routing files and service startup links, and a list of installed packages. The firmware, bootloader, USB contents, arbitrary files, and complete copies of third-party apps are outside the scope of the backup. Subscription data stays on the PC. Windows encrypts the backup for the same PC and user account.
3. To roll back, reinstall the original firmware using GL.iNet's instructions and skip carrying over settings from the experimental firmware. Connect to the router by Ethernet, set up administrator access, and connect in the app. If the router's SSH host key changed after flashing, verify the new fingerprint on your router before updating its entry in `known_hosts`.
4. Open **Backups…** and click **Restore from file…**. The app verifies the router and archive, then saves the files it is about to replace. If a write fails, the router attempts to restore its earlier files and reports the result. If rollback cannot finish, the app shows the directory with the router's saved copies. After a successful restore, reboot and reconnect using the address and password from the backup. If the log lists missing packages or version differences, install the required package versions separately.

## Auto Select by connection quality

With **Remember password** enabled for the connection, both Auto Select modes use the password from Windows' encrypted storage to reconnect after an SSH interruption. Select **Keep the PC awake during Auto Select** to prevent idle sleep while either mode runs. The screen can turn off normally. If the PC enters sleep manually or through a lid action, Auto Select can resume after the PC wakes.

Both Auto Select modes refresh all saved subscriptions before each scheduled round, including the first. If a subscription cannot be refreshed, the app uses its last cached list. Up to three latency probes run in parallel. Download tests still run one at a time.

While Auto Select runs, the app checks HTTPS through the active router SOCKS listener about every 10 seconds, including during subscription updates and measurements. If both Cloudflare and Google fail, the app immediately checks cached alternatives, preferring recent winners. It tests up to six per batch, two at a time. A replacement must pass an isolated HTTPS check and the original tunnel must still be down. If none works, it retries after 15 seconds. SSH interruptions use the separate router reconnect logic.

After an emergency switch, scheduled changes pause for two minutes and the failed profile is deprioritized for five minutes. Another outage can still trigger failover during this time. The event log records the switch. **Switch Discord Voice with the main server** also applies to emergency switches. Monitoring requires the Windows app to be running and awake. It covers the general selective proxy, not Full VPN, pinned servers or UDP availability.

To start Auto Select whenever you sign in to Windows, connect with **Remember password** enabled, add a subscription, and choose your mode and interval. In **Settings → Windows startup**, enable **Launch the app and Auto Select when I sign in to Windows** and click **Save startup settings**. The app opens in the notification area, uses the saved SSH password, and retries if the router is temporarily unavailable. It waits if Full VPN is active. Save the startup settings again after changing the router address or Auto Select options.

In **Auto Select**, choose **By connection quality** and set the interval between rounds. After refreshing subscriptions, the app probes server latency and measures downloads through up to five profiles on Flint 2, including the current profile when known. A rotating candidate gives other reachable servers a chance to be measured. Each transfer downloads 2 MB over HTTPS from Cloudflare.

The app ranks servers by median download speed and connection delay, with a penalty for failed transfers in the last five measured samples per server. It keeps a working current server unless the challenger has a score at least 15% higher. The same candidate must win two consecutive rounds for a scheduled quality switch. If no download succeeds, the app keeps the current server. The event log records why the general proxy switched. These measurements cover the route from the router through the proxy to the test site.

## Diagnose a slow pinned server

Under **Auto Select**, pin a server and click **Test pinned server speed**. The app downloads up to 8 MB twice from Cloudflare using the same pinned proxy. The PC measurement includes SSH forwarding. The Flint 2 measurement starts on the router and skips forwarding. The app reports download speed and time to first byte separately.

If both download rates are low, try a different pinned server or compare another destination. If the router is consistently much faster than the PC, check the connection to Flint 2 and repeat over Ethernet if possible. These are single downloads to one destination. Results can vary between runs. The separate latency check in **Servers** does not download a large file.

## Open Windows programs through the pinned server

Under **Auto Select**, pin a server, then choose **Open program (.exe)…**. Select the program and save a Proxifier profile. In [Proxifier for Windows](https://www.proxifier.com/docs/win-v4/), load it with **File → Load Profile**. This switches your active Proxifier profile, so keep your usual profile to switch back later. Exit the selected program if already running. Confirm the profile is loaded in Flint Proxy Manager and click **Launch program**.

The generated rule matches the chosen executable for TCP. Other executables are left on the default direct rule. For a launcher that starts a different executable, choose the actual program or add a separate Proxifier rule. UDP is outside the scope of the pinned proxy. If Windows requires administrator privileges to launch the program, the app offers to request elevation via UAC. Check that Proxifier handles the elevated process before relying on the rule for an installer.

## Route a virtual machine through a fixed server

1. Select the server in **Servers**, then open **Auto Select → Export VM tunnel…**. Choose the guest OS and save the JSON. You can export without connecting to Flint 2. For Hysteria 2 with a hostname, enter its actual IPv4 or IPv6 address so the client can reach it without routing its own connection into the tunnel.
2. Copy the file to the guest and keep it private. It contains server credentials. Keep a working network adapter in the guest. NAT is sufficient if it can reach the selected server.
3. For an Xray profile, install an [Xray release](https://github.com/XTLS/Xray-core/releases) with the documented [TUN inbound settings](https://xtls.github.io/en/config/inbounds/tun.html) in the guest. Run xray run -c flint-guest-xray.json as administrator or root. The Linux configuration requires systemd-resolved 240 or newer and /dev/net/tun. Windows needs Wintun.
4. For Hysteria 2, install the [Hysteria client](https://v2.hysteria.network/docs/getting-started/Client/) in the guest, set a public DNS server such as 1.1.1.1 there, and run hysteria client -c flint-guest-hysteria.json as administrator or root. Windows needs the client with TUN and Wintun support.

The guest connects directly to the exported server and keeps that profile when Flint 2 switches servers. TUN handles system-wide Internet TCP and UDP while the client is running. UDP depends on the selected server and protocol. Local network routes may remain direct. ICMP echo is not a reachability test for this setup. Stopping the guest client restores ordinary routing.

## Full VPN for devices behind Flint 2

1. Connect the app to Flint 2 over its local network and open **Full VPN…**.
   - To send selected destinations directly, enter domains or suffixes such as `.ru` in **Direct access outside Full VPN** before starting the tunnel. Separate entries with spaces or commas. To edit the list during an active session, restore previous routing and start again.
   - Choose **From WireGuard file…** to import a single-peer WireGuard profile with an IPv4 interface address and `0.0.0.0/0` in AllowedIPs.
   - Choose **Select a server automatically** to refresh saved subscriptions and measure compatible profiles from Flint 2. A failed refresh uses the cached profiles. The app ranks servers by latency and can try up to three candidates if a TUN client cannot start or pass the router's HTTPS check. Each retry requires verified cleanup of the previous attempt. Automatic selection runs when you start Full VPN. Confirmation and rollback use the same controls as manual activation.
   - Choose **Use selected server** to start a separate Xray TUN client on the router with the profile selected in **Servers**. For a Hysteria 2 profile, Xray uses a separate Hysteria 2 client on the router over a loopback SOCKS port. VLESS, VMess, Trojan and Shadowsocks profiles use Xray directly. This requires a working TUN device and the corresponding clients installed on the router. WireGuard support does not require either proxy client.
2. The router probes the tunnel before changing client routing. The app checks internet access from this PC and offers to keep the new mode. If confirmation does not reach the router within 90 seconds, it restores previous routing.
3. Choose **Restore previous routing** to turn the mode off. A router reboot also restores ordinary routing. Closing the app after confirmation leaves the mode on.

This manager supports stock GL-MT6000 firmware 4.9.x with network acceleration off. Stop other outgoing VPNs on the router first. The mode covers routed internet traffic from the stock LAN, guest and IoT networks. Ordinary IPv4 DNS queries go through the tunnel, and routed internet IPv6 is blocked. Hysteria 2 and Xray TUN handle TCP and UDP where supported by the selected server. WireGuard also handles other IPv4 protocols. The router keeps the IPv4 return routes for existing incoming WireGuard connections using their interface and routes, subject to the existing firewall. WireGuard interfaces advertising default or split-default routes block activation. DHCP and access to the router still apply. Internet traffic generated by router services, remote WireGuard clients, and devices using a different gateway is outside this mode. Existing routing and DNS configuration files stay in place.


Domain exceptions use IPv4 addresses learned from DNS queries handled by Flint 2. Renew cached DNS answers and connections when checking a new exception. A browser using Secure DNS can keep a domain in the tunnel. If several domains share an IP address, they can share the direct route. IPv6 remains blocked and DNS forwarding still uses the tunnel.

The full VPN window checks the PC's IPv4, IPv6, and router DNS before and after the switch. It shows the router's rollback countdown and offers confirmation after the PC matches the tunnel's IPv4, the router answers DNS, and the control IPv6 address does not respond. These are checks from one PC to specific destinations. After rollback, the app checks that its temporary routes and firewall rules are gone and compares the connection with its observations before enabling VPN. Open **Full VPN → Check** after returning to the app to view an automatic rollback.

The **Event log** keeps the latest 300 events per Windows user in `%APPDATA%\FlintProxyManager\events.json`. It records proxy switches, their reason, and full VPN and rollback outcomes. It stores event types and timestamps, without raw router output or credentials.
