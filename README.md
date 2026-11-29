# Flint Proxy Manager

A small Windows companion app for the Flint 2 router. It imports Happ links and standard subscriptions for VLESS, VMess, Trojan, Shadowsocks, SOCKS, and Hysteria 2, plus Xray JSON outbounds. It can update the router's Discord voice proxy, switch its general proxy between Xray-compatible protocols and Hysteria 2, and manage domains sent through the current general proxy.

Happ remains the profile source; this is a companion app, not a plugin inside Happ. In Happ, swipe right on the server entry, tap the purple arrow, then choose **Copy to Clipboard** or **JSON**. Paste a supported individual link, subscription URL, or Xray JSON object/array. Happ documents link formats in its [protocol guide](https://www.happ.su/main/dev-docs/examples-of-links-and-parameters) and sharing steps in its [configuration sharing guide](https://www.happ.su/main/faq/share-configuration). Encrypted `happ://crypto...` subscriptions are not decoded; standard unencrypted subscriptions are supported. Shadowsocks plugin parameters and unsupported VMess transports are rejected with an error.

## Setup

1. Install Python 3.10 or newer for Windows with Tkinter.
2. Double-click `setup.bat` once to install the SSH library.
3. Double-click `run.bat`.
4. Enter the router address, username, and password. Optionally select **Запомнить пароль**; after a successful login it is saved using Windows DPAPI for the current Windows account and filled in next time. Unchecking the box deletes the saved copy. The first SSH connection displays the router host-key fingerprint for you to trust.

The app expects the router's existing Flint 2 setup: Xray at `/usr/bin/xray`, the `xray-discord` service, and proxy scripts under `/opt/proxy-rules`.

The **Статистика** tab reads CPU usage, memory, load averages, uptime, `/overlay` storage, receive/transmit rates for WAN and `br-lan`, and service status including zapret when installed. Auto-refresh runs every five seconds while connected. These are read-only checks and counters.

The **Консоль** tab runs shell commands on the router over the current SSH connection as the connected user. Commands run one at a time and are not persistent interactive sessions, so terminal editors such as `vi` are not available there. Use **Файлы роутера** to browse directories, open UTF-8 text files up to 2 MB, edit them, and save changes over SSH. Saving replaces the file with a temporary copy in the same directory and preserves its permission bits. Binary files, larger files, and paths the SSH user cannot access cannot be edited. The router needs the standard `base64`, `wc`, `ls`, and `readlink` commands.

## What it changes

- **Discord profile:** updates `/etc/xray_discord/config.json` and restarts `xray-discord` after Xray validates the generated config. Discord Voice selection is VLESS-only; the server must support XUDP/UDP forwarding.
- **General Xray profile:** validates the generated Xray configuration, then switches the general proxy to the selected VLESS, VMess, Trojan, Shadowsocks, SOCKS, or HTTP outbound. This affects domains routed through `ai_proxy` and any other traffic already using the general engine.
- **General Hysteria 2 profile:** replaces server/auth/TLS values in `/etc/hysteria/config.yaml`, preserving the router's SOCKS and TProxy listeners. It saves a backup, restarts the existing service, checks that its process started, then switches the general proxy to Hysteria. If startup fails, it restores the previous config and restarts the service.
- **Proxy status:** the statistics tab reports the active engine and whether Xray, Hysteria 2, redsocks, and Discord listeners are responding. **Перезапустить активный прокси** restarts the selected Xray or Hysteria service and refreshes status.
- **Protocol toggle:** **Применить выбранный профиль** selects the chosen Xray-compatible or Hysteria 2 server. **Включить текущую Hysteria** returns to the Hysteria profile currently stored on the router.
- **Domain list:** updates only `ai_proxy` domain entries in `/etc/dnsmasq.conf`, then validates and restarts dnsmasq. Domains resolve into the existing `ai_proxy` ipset and use the current general proxy engine. Use **Добавить домены YouTube** to include the main video, API, and image domains, then apply the list. Changing YouTube hosts under `*.googlevideo.com` and `*.youtube.com` are normalized to their stable parent domains.

## Ping and best server

After importing servers and connecting to the router, click **Проверить задержку и выбрать лучший**. Xray-compatible profiles are measured with a temporary Xray SOCKS listener and three HTTPS handshakes to `1.1.1.1`; Hysteria 2 profiles use Hysteria's native ping command. The app displays the median and selects the lowest successful result. Temporary clients/configs are removed after each measurement; the active proxy configuration is not changed. The probes use different handshakes, so ranking is an estimate rather than a general internet speed test.

Subscription URLs and cached server profiles are saved on the PC in `%APPDATA%\FlintProxyManager\subscriptions.dpapi`, encrypted with Windows DPAPI for the current Windows account. A saved router password is stored separately in `%APPDATA%\FlintProxyManager\router-password.dpapi`, also encrypted with DPAPI. Selected proxy credentials are stored in the router config with root-only permissions (`0600`).

Add subscriptions in the **Подписки** tab. Keep several at once, update selected subscriptions or all of them, then select subscriptions and click **Показать серверы выбранных**. Cached server lists remain available offline until refreshed. Removing a subscription also removes its local cached profiles.

Xray profiles are validated by the router's Xray binary before replacing the active config; if the service fails to restart, the app restores its backup. Hysteria 2 keeps the existing router-side listeners and restores the prior config if startup fails.


## Восстановление маршрутизации Flint 2

После входа по SSH откройте **Настройка маршрутизации**. Проверка показывает недостающие компоненты или сообщение «Всё необходимое есть». На настроенном роутере кнопка **Сохранить комплект на ПК** сохраняет прокси-клиенты, службы, правила и текущие конфигурации в зашифрованный файл Windows в `%APPDATA%\FlintProxyManager`. Обновляйте комплект после изменения серверов и доменов.

После сброса завершите первоначальную настройку роутера, задайте пароль администратора, подключитесь по SSH и нажмите **Установить недостающее**. Комплект предназначен для того же GL-MT6000, версии прошивки и пользователя Windows. Интернет для загрузки пакетов не требуется. Установка использует штатные компоненты прошивки, восстанавливает службы и перезапускает DNS. Настройки Wi-Fi и WAN задаются отдельно. Если после сброса изменился ключ SSH, сначала сверьте новый отпечаток через доверенное подключение и обновите запись этого роутера в known_hosts.

### Перед сменой прошивки Flint 2

1. Подключитесь к работающему Flint 2 в приложении. В разделе «Резервные копии…» нажмите «Сохранить на ПК…». Дождитесь сообщения с путём к файлу `.flintbackup`.
2. Отдельно сохраните официальный установочный образ **именно текущей версии GL.iNet для GL-MT6000**. Резервная копия содержит штатный архив настроек `sysupgrade`, файлы и ссылки запуска маршрутизации Flint Proxy Manager и перечень установленных пакетов. Это не образ всей памяти: загрузчик, сама прошивка, произвольные файлы, содержимое USB и сторонние приложения целиком не сохраняются. Подписки Windows остаются на ПК. Копия зашифрована средствами Windows и рассчитана на тот же ПК и профиль пользователя.
3. Для отката сначала верните исходную прошивку по инструкции GL.iNet, без переноса настроек экспериментальной прошивки. Подключитесь к роутеру по кабелю, настройте доступ администратора и войдите в приложение. Если после перепрошивки изменился ключ SSH, сверьте новый ключ на своём устройстве перед обновлением записи в `known_hosts`.
4. Выберите «Резервные копии…» → «Восстановить из файла…». Программа сверит модель, прошивку и MAC, затем восстановит настройки и файлы. При ошибке записи восстановление может быть частичным. После сообщения об успехе перезагрузите роутер, войдите по прежнему адресу и паролю и проверьте DNS и прокси. Если в журнале указаны отсутствующие пакеты или отличающиеся версии, их нужно установить отдельно.
