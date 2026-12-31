"""English and Simplified Chinese translations keyed by the Russian source text."""

MESSAGES = {
    "Проверка туннеля каждые {0} с. При сбое резерв подбирается сразу.": (
        "Tunnel checked every {0} s. A failure triggers an immediate backup search.",
        "每 {0} 秒检查一次隧道。发生故障时立即查找备用服务器。",
    ),
    "Туннель не отвечает. Проверяю резервные серверы…": (
        "Tunnel unresponsive. Checking backup servers…", "隧道无响应。正在检查备用服务器…",
    ),
    "Резерв пока недоступен. Повтор через {0} с.": (
        "No backup available yet. Retrying in {0} s.", "暂无可用的备用服务器。{0} 秒后重试。",
    ),
    "Текущий туннель снова работает.": ("The current tunnel is working again.", "当前隧道已恢复。"),
    "Переключено на резервный сервер {0}.": ("Switched to backup server {0}.", "已切换到备用服务器 {0}。"),
    "Автовыбор переключил прокси на резервный сервер после сбоя туннеля.": (
        "Auto Select switched to a backup server after a tunnel failure.", "隧道故障后，自动选择已切换到备用服务器。",
    ),
    "Зашифрованное локальное хранилище подписок доступно только в Windows.": (
        "The encrypted subscription store is available only on Windows.",
        "加密订阅存储仅在 Windows 上可用。",
    ),
    "Локальный файл подписок имеет неизвестный формат.": (
        "The subscription file format is unknown.",
        "无法识别订阅文件格式。",
    ),
    "Локальное хранилище подписок повреждено.": (
        "The subscription store is damaged.",
        "订阅存储已损坏。",
    ),
    "Файл сохранённого пароля имеет неизвестный формат.": (
        "The saved password file format is unknown.",
        "无法识别已保存的密码文件格式。",
    ),
    "Поле пароля пустое.": (
        "Enter a password.",
        "请输入密码。",
    ),
    "Не удалось загрузить SSH-компонент приложения: {0}": (
        "Could not load the SSH component: {0}",
        "无法加载 SSH 组件：{0}",
    ),
    "Не установлен Paramiko. Выполни: py -3 -m pip install -r requirements.txt": (
        "Paramiko is missing. Run: py -3 -m pip install -r requirements.txt",
        "缺少 Paramiko。请运行：py -3 -m pip install -r requirements.txt",
    ),
    "Роутер не принял логин или пароль.": (
        "The router rejected the username or password.",
        "路由器拒绝了用户名或密码。",
    ),
    "Не удалось прочитать SSH known_hosts: {0}": (
        "Could not read SSH known_hosts: {0}",
        "无法读取 SSH known_hosts：{0}",
    ),
    "SSH-ключ роутера изменился. Подключение остановлено; проверь ключ роутера вручную.": (
        "The router's SSH key changed. Verify the key before connecting again.",
        "路由器的 SSH 密钥已更改。请验证密钥后重新连接。",
    ),
    "Проверка SSH-ключа": (
        "Verify SSH key",
        "验证 SSH 密钥",
    ),
    "Для этого роутера ещё нет сохранённого SSH-ключа.\n\nАдрес: {0}\nАлгоритм: {1}\nSHA-256: {2}\n\nЕсли это твой Flint 2 и адрес верный, сохранить этот ключ?": (
        "No SSH key is saved for this router.\n\nAddress: {0}\nAlgorithm: {1}\nSHA-256: {2}\n\nSave this key if this is your Flint 2 and the address is correct?",
        "此路由器还没有保存的 SSH 密钥。\n\n地址：{0}\n算法：{1}\nSHA-256：{2}\n\n如果这是你的 Flint 2 且地址正确，是否保存此密钥？",
    ),
    "Подключение отменено: SSH-ключ не подтверждён.": (
        "Connection canceled because the SSH key was not confirmed.",
        "未确认 SSH 密钥，连接已取消。",
    ),
    "SSH-соединение закрыто. Подключись к роутеру заново.": (
        "The SSH connection is closed. Reconnect to the router.",
        "SSH 连接已关闭。请重新连接路由器。",
    ),
    "Роутер не ответил вовремя.": (
        "The router did not respond in time.",
        "路由器响应超时。",
    ),
    "Недопустимое имя временного файла.": (
        "Invalid temporary file name.",
        "临时文件名无效。",
    ),
    "Не удалось передать файл на роутер.": (
        "Could not transfer the file to the router.",
        "无法将文件传输到路由器。",
    ),
    "Роутер не сохранил временный файл.": (
        "The router did not save the temporary file.",
        "路由器未保存临时文件。",
    ),
    "Недопустимый путь.": (
        "Invalid path.",
        "路径无效。",
    ),
    "Не удалось прочитать {0}": (
        "Could not read {0}",
        "无法读取 {0}",
    ),
    "Не удалось прочитать каталог {0}": (
        "Could not read directory {0}",
        "无法读取目录 {0}",
    ),
    "Не удалось определить полный путь к {0}": (
        "Could not resolve the full path to {0}",
        "无法解析 {0} 的完整路径",
    ),
    "Не удалось получить сведения о файле {0}": (
        "Could not read file information for {0}",
        "无法读取 {0} 的文件信息",
    ),
    "Роутер не вернул размер и права файла.": (
        "The router did not return the file size or permissions.",
        "路由器未返回文件大小或权限。",
    ),
    "Не удалось разобрать сведения о файле от роутера.": (
        "Could not parse the file information from the router.",
        "无法解析路由器返回的文件信息。",
    ),
    "Файл слишком большой для текстового редактора ({0} байт). Лимит — {1} байт.": (
        "The file is too large for the editor ({0} bytes). The limit is {1} bytes.",
        "文件太大（{0} 字节），编辑器的上限为 {1} 字节。",
    ),
    "Файл превышает лимит текстового редактора.": (
        "The file exceeds the editor's size limit.",
        "文件超过编辑器的大小限制。",
    ),
    "Файл не является UTF-8 текстом или повреждён.": (
        "The file is damaged or is not UTF-8 text.",
        "文件已损坏或不是 UTF-8 文本。",
    ),
    "Текст превышает лимит 2 МБ.": (
        "The text exceeds the 2 MB limit.",
        "文本超过 2 MB 的上限。",
    ),
    "Укажи путь к существующему файлу.": (
        "Enter the path to an existing file.",
        "请输入现有文件的路径。",
    ),
    "Не удалось сохранить {0}": (
        "Could not save {0}",
        "无法保存 {0}",
    ),
    "Hysteria не вернула результат проверки.": (
        "Hysteria returned no test result.",
        "Hysteria 未返回测试结果。",
    ),
    "Hysteria не вернула три успешных замера: ": (
        "Hysteria did not return three successful measurements: ",
        "Hysteria 未返回三次成功的测量结果：",
    ),
    "Неизвестный тип прокси для замера.": (
        "Unknown proxy type for latency testing.",
        "未知的延迟测试代理类型。",
    ),
    "Не удалось провести замер через прокси.": (
        "Could not measure latency through the proxy.",
        "无法通过代理测量延迟。",
    ),
    "Не удалось разобрать результат замера.": (
        "Could not parse the latency result.",
        "无法解析延迟测量结果。",
    ),
    "Туннель не вернул три успешных замера.": (
        "The tunnel did not return three successful measurements.",
        "隧道未返回三次成功的测量结果。",
    ),
    "{0}-профиль": (
        "{0} profile",
        "{0} 配置",
    ),
    "В JSON не найден поддерживаемый outbound: VLESS, VMess, Trojan, Shadowsocks, SOCKS или HTTP.": (
        "No supported outbound in the JSON: VLESS, VMess, Trojan, Shadowsocks, SOCKS, or HTTP.",
        "JSON 中没有受支持的出站协议：VLESS、VMess、Trojan、Shadowsocks、SOCKS 或 HTTP。",
    ),
    "Не удалось декодировать ссылку из Base64.": (
        "Could not decode the Base64 link.",
        "无法解码 Base64 链接。",
    ),
    "Ссылка VMess содержит некорректный JSON.": (
        "The VMess link contains invalid JSON.",
        "VMess 链接包含无效的 JSON。",
    ),
    "В ссылке VMess нет адреса сервера.": (
        "The VMess link has no server address.",
        "VMess 链接缺少服务器地址。",
    ),
    "В ссылке VMess некорректный порт или alterId.": (
        "The VMess link has an invalid port or alterId.",
        "VMess 链接中的端口或 alterId 无效。",
    ),
    "В ссылке VMess отсутствует UUID или порт некорректен.": (
        "The VMess link has no UUID or has an invalid port.",
        "VMess 链接缺少 UUID 或端口无效。",
    ),
    "VMess transport security «{0}» этой версией не поддерживается.": (
        "This version does not support VMess transport security “{0}”.",
        "此版本不支持 VMess 传输安全类型“{0}”。",
    ),
    "В ссылке Trojan отсутствует сервер или порт.": (
        "The Trojan link is missing a server or port.",
        "Trojan 链接缺少服务器或端口。",
    ),
    "В ссылке Trojan отсутствует пароль.": (
        "The Trojan link is missing a password.",
        "Trojan 链接缺少密码。",
    ),
    "Shadowsocks plugin-ссылки пока не поддерживаются.": (
        "Shadowsocks links with plugins are not supported yet.",
        "暂不支持包含插件的 Shadowsocks 链接。",
    ),
    "В ссылке Shadowsocks некорректно указан сервер или порт.": (
        "The Shadowsocks link has an invalid server or port.",
        "Shadowsocks 链接中的服务器或端口无效。",
    ),
    "В ссылке Shadowsocks отсутствует метод шифрования или пароль.": (
        "The Shadowsocks link is missing an encryption method or password.",
        "Shadowsocks 链接缺少加密方式或密码。",
    ),
    "В SOCKS-ссылке некорректно указан сервер или порт.": (
        "The SOCKS link has an invalid server or port.",
        "SOCKS 链接中的服务器或端口无效。",
    ),
    "Формат ссылки не поддерживается.": (
        "Unsupported link format.",
        "不支持此链接格式。",
    ),
    "Нужна корректная ссылка vless:// с адресом и портом.": (
        "Enter a valid vless:// link with an address and port.",
        "请输入包含地址和端口的有效 vless:// 链接。",
    ),
    "В ссылке VLESS отсутствует UUID.": (
        "The VLESS link has no UUID.",
        "VLESS 链接缺少 UUID。",
    ),
    "Нужна ссылка Hysteria 2 вида hy2:// или hysteria2://.": (
        "Enter a Hysteria 2 link starting with hy2:// or hysteria2://.",
        "请输入以 hy2:// 或 hysteria2:// 开头的 Hysteria 2 链接。",
    ),
    "В ссылке Hysteria 2 некорректно указан порт.": (
        "The Hysteria 2 link has an invalid port.",
        "Hysteria 2 链接中的端口无效。",
    ),
    "Вставь ссылку/подписку Happ или Xray JSON.": (
        "Paste a Happ link or subscription, or Xray JSON.",
        "请粘贴 Happ 链接、订阅或 Xray JSON。",
    ),
    "Зашифрованную happ://crypto подписку эта версия не открывает. Скопируй из Happ отдельный профиль или обычную HTTPS-подписку.": (
        "Encrypted happ://crypto subscriptions are unsupported. Copy an individual profile or standard HTTPS subscription from Happ.",
        "不支持加密的 happ://crypto 订阅。请从 Happ 复制单个配置或普通 HTTPS 订阅。",
    ),
    "Сервер подписки вернул HTTP {0} ({1}). Это ошибка ответа провайдера; импортёр не получил данные для разбора.": (
        "The subscription server returned HTTP {0} ({1}). The provider did not return data the app could import.",
        "订阅服务器返回 HTTP {0}（{1}）。提供商未返回可导入的数据。",
    ),
    "Подписка не содержит поддерживаемых Happ-профилей или Xray JSON.": (
        "The subscription contains no supported Happ profiles or Xray JSON.",
        "订阅中没有受支持的 Happ 配置或 Xray JSON。",
    ),
    "Не распознана ссылка VLESS/VMess/Trojan/SS/SOCKS/Hysteria 2 или Xray JSON.": (
        "Unrecognized VLESS, VMess, Trojan, SS, SOCKS, Hysteria 2 link, or Xray JSON.",
        "无法识别 VLESS、VMess、Trojan、SS、SOCKS、Hysteria 2 链接或 Xray JSON。",
    ),
    "Выбери профиль Hysteria 2.": (
        "Select a Hysteria 2 profile.",
        "请选择 Hysteria 2 配置。",
    ),
    "В конфиге Hysteria на роутере не найдено поле server.": (
        "The Hysteria config on the router has no server field.",
        "路由器上的 Hysteria 配置缺少 server 字段。",
    ),
    "Не удалось преобразовать домен в IDNA.": (
        "Could not convert the domain to IDNA.",
        "无法将域名转换为 IDNA。",
    ),
    "Введи домен, например discord.com или example.org.": (
        "Enter a domain such as discord.com or example.org.",
        "请输入域名，例如 discord.com 或 example.org。",
    ),
    "Домен содержит недопустимые символы.": (
        "The domain contains invalid characters.",
        "域名包含无效字符。",
    ),
    "Добавляй доменное имя, а не IP-адрес.": (
        "Enter a domain name instead of an IP address.",
        "请输入域名，不要输入 IP 地址。",
    ),
    "Не подключено": (
        "Disconnected",
        "未连接",
    ),
    "Основной прокси: неизвестно": (
        "Main proxy: unknown",
        "主代理：未知",
    ),
    "Подписок пока нет": (
        "No subscriptions yet",
        "尚无订阅",
    ),
    "Подключись к роутеру, чтобы начать сбор статистики": (
        "Connect to the router to view statistics",
        "连接路由器以查看统计信息",
    ),
    "Статус прокси неизвестен": (
        "Proxy status unknown",
        "代理状态未知",
    ),
    "Не удалось открыть зашифрованные подписки: {0}": (
        "Could not open encrypted subscriptions: {0}",
        "无法打开加密订阅：{0}",
    ),
    "Не удалось открыть сохранённый пароль: {0}": (
        "Could not open the saved password: {0}",
        "无法打开已保存的密码：{0}",
    ),
    "Значок в области уведомлений недоступен: {0}": (
        "The notification area icon is unavailable: {0}",
        "通知区域图标不可用：{0}",
    ),
    "Подключение к Flint 2": (
        "Connect to Flint 2",
        "连接 Flint 2",
    ),
    "Адрес": (
        "Address",
        "地址",
    ),
    "Пользователь": (
        "Username",
        "用户名",
    ),
    "Пароль": (
        "Password",
        "密码",
    ),
    "Подключить": (
        "Connect",
        "连接",
    ),
    "Порт 19883 на роутере уже занят.": (
        "Port 19883 is already in use on the router.", "路由器上的端口 19883 已被占用。",
    ),
    "Отдельный прокси не успел подключиться к выбранному серверу.": (
        "The pinned proxy timed out connecting to the selected server.", "固定代理连接所选服务器超时。",
    ),
    "Отдельный прокси завершился при запуске. Проверь профиль сервера.": (
        "The pinned proxy exited on startup. Check the server profile.", "固定代理启动时退出。请检查服务器配置。",
    ),
    "Установить Xray и Hysteria 2": (
        "Install Xray and Hysteria 2", "安装 Xray 和 Hysteria 2",
    ),
    "Установить недостающие Xray и Hysteria 2 на роутер?": (
        "Install the missing Xray and Hysteria 2 clients on the router?", "在路由器上安装缺少的 Xray 和 Hysteria 2 客户端？",
    ),
    "Xray и Hysteria 2 установлены. Чтобы запустить маршрутизацию, нужны настройки служб.": (
        "Xray and Hysteria 2 are installed. Set up the services to start routing.", "已安装 Xray 和 Hysteria 2。请配置服务以启动路由。",
    ),
    "Для первичной установки нужен root на Flint 2 с GL.iNet 4.9.x.": (
        "Initial installation requires root on a Flint 2 running GL.iNet 4.9.x.", "初始安装要求在运行 GL.iNet 4.9.x 的 Flint 2 上使用 root。",
    ),
    "Роутер не смог установить {0}.": (
        "The router could not install {0}.", "路由器无法安装 {0}。",
    ),
    "Скачать Xray и Hysteria 2 на ПК": (
        "Download Xray and Hysteria 2 to PC", "将 Xray 和 Hysteria 2 下载到电脑",
    ),
    "Проверенные файлы Xray и Hysteria 2 сохранены на ПК.": (
        "Verified Xray and Hysteria 2 files were saved to this PC.", "已验证的 Xray 和 Hysteria 2 文件已保存到此电脑。",
    ),
    "Контрольная сумма файла {0} не совпала.": (
        "The checksum for {0} did not match.", "{0} 的校验和不匹配。",
    ),
    "Файл {0} не предназначен для архитектуры Flint 2.": (
        "The {0} file does not match the Flint 2 architecture.", "{0} 文件不支持 Flint 2 的架构。",
    ),
    "Комплект для этого роутера и прошивки сохранён: {0}.": (
        "Recovery kit for this router and firmware saved on {0}.", "此路由器及固件的恢复包已于 {0} 保存。",
    ),
    "Список на роутере изменился во время записи. Нажми «Применить» ещё раз.": (
        "The list on the router changed during the update. Click Apply again.", "更新期间路由器上的列表发生变化，请再次点击“应用”。",
    ),
    "DNS не запустился с новым списком. Прежняя конфигурация восстановлена.": (
        "DNS failed to start with the new list. The previous configuration was restored.", "DNS 无法使用新列表启动，已恢复原配置。",
    ),
    "Прежняя конфигурация DNS возвращена. Проверь запуск службы dnsmasq.": (
        "The previous DNS configuration was restored. Check whether dnsmasq starts.", "已恢复原 DNS 配置，请检查 dnsmasq 是否启动。",
    ),
    "Доменные правила из комплекта добавлены.": (
        "Domain rules were added from the recovery kit.", "已从恢复包添加域名规则。",
    ),
    "Список серверов изменился. Запусти замер заново.": (
        "The server list changed. Start the measurement again.", "服务器列表已更改，请重新开始测速。",
    ),
    "Не удалось применить профиль {0}. Автовыбор продолжится.": (
        "Could not apply profile {0}. Auto Select will continue.", "无法应用配置 {0}，自动选择将继续。",
    ),
    "Серверы ответили, но переключение не удалось. Повторю в следующем цикле.": (
        "Servers responded, but switching failed. Retrying in the next round.", "服务器已响应，但切换失败，将在下一轮重试。",
    ),
    "Настроить роутер": ("Set up router", "配置路由器"),
    "Восстановить из комплекта": ("Restore from recovery kit", "从恢复包还原"),
    "Компоненты маршрутизации установлены.": ("Routing components are installed.", "路由组件已安装。"),
    "VPN-сервер выбран ({0}).": ("A VPN server is selected ({0}).", "已选择 VPN 服务器（{0}）。"),
    "Нужно добавить VPN-сервер.": ("Add a VPN server.", "请添加 VPN 服务器。"),
    "DNS отвечает": ("DNS responds", "DNS 有响应"),
    "Список доменов на роутере уже актуален.": (
        "The router’s domain list is already up to date.", "路由器的域名列表已是最新。"),
    "служба DNS": ("DNS service", "DNS 服务"),
    "аппаратное ускорение отключено": ("hardware acceleration disabled", "已关闭硬件加速"),
    "Отсутствует конфигурация активного VPN. Восстанови её из комплекта.": (
        "The active VPN configuration is missing. Restore it from the recovery kit.", "当前 VPN 配置缺失。请从恢复包还原。"),
    "Недостающие компоненты маршрутизации восстановлены.": (
        "Missing routing components were restored.", "缺失的路由组件已恢复。"),
    "Не удалось вернуть прежние правила межсетевого экрана. Копия осталась на роутере.": (
        "Could not restore the previous firewall rules. The backup remains on the router.",
        "无法恢复之前的防火墙规则。备份仍保存在路由器上。"),
    "Для экспорта выбери Windows или Linux.": ("Choose Windows or Linux for export.", "请选择 Windows 或 Linux 作为导出目标。"),
    "Не удалось подтвердить восстановление предыдущего VPN-профиля.": (
        "Could not confirm that the previous VPN profile was restored.", "无法确认先前的 VPN 配置已恢复。"),
    "VPN-профиль изменился на роутере. Повтори переключение.": (
        "The VPN profile changed on the router. Retry the switch.", "路由器上的 VPN 配置已更改。请重试切换。"),
    "Не удалось вернуть предыдущий маршрут. Резервная копия осталась на роутере.": (
        "Could not restore the previous route. The backup remains on the router.", "无法还原原有路由。备份仍保存在路由器上。"),
    "Переключение прокси не удалось. Предыдущий маршрут восстановлен.": (
        "The proxy switch failed. The previous route was restored.", "代理切换失败。已还原原有路由。"),
    "Не удалось обновить правила маршрутизации.": (
        "Could not update the routing rules.", "无法更新路由规则。"),
    "Не удалось вернуть предыдущий скрипт маршрутизации. Копия осталась на роутере.": (
        "Could not restore the previous routing script. The backup remains on the router.",
        "无法还原之前的路由脚本。备份仍保存在路由器上。"),
    "Не удалось вернуть предыдущий профиль Discord Voice. Копия осталась на роутере.": (
        "Could not restore the previous Discord Voice profile. The backup remains on the router.",
        "无法还原之前的 Discord 语音配置。备份仍保存在路由器上。"),
    "Профиль Discord Voice восстановлен. Проверь правила маршрутизации.": (
        "Discord Voice profile restored. Check the routing rules.", "Discord 语音配置已还原。请检查路由规则。"),
    "Правило Discord Voice установлено.": ("The Discord Voice rule is installed.", "Discord 语音路由规则已安装。"),
    "Hysteria 2 не ответила за время замера.": ("The Hysteria 2 latency probe timed out.", "Hysteria 2 延迟测试超时。"),
    "Xray не ответил за время замера.": ("The Xray latency probe timed out.", "Xray 延迟测试超时。"),
    "Discord Voice настроен на выбранный сервер.": (
        "Discord Voice is configured for the selected server.", "Discord 语音已配置为使用选定服务器。"),
    "Не удалось применить профиль Hysteria 2. Проверь состояние прокси.": (
        "Could not apply the Hysteria 2 profile. Check the proxy status.", "无法应用 Hysteria 2 配置。请检查代理状态。"),
    "На роутере занят локальный SOCKS-порт полного VPN.": (
        "The router's local SOCKS port for Full VPN is in use.", "路由器上全局 VPN 的本地 SOCKS 端口已被占用。"),
    "Полный VPN включён.": ("Full VPN is on.", "全局 VPN 已开启。"),
    "HTTPS через прокси работает": ("HTTPS works through the proxy", "代理 HTTPS 测试成功"),
    "HTTPS через прокси не подтверждён": ("HTTPS through the proxy is unverified", "代理 HTTPS 尚未验证"),
    "Сервер {0} не прошёл контрольный HTTPS-запрос. Прежняя маршрутизация сохранена.": (
        "The {0} server failed the HTTPS check. The previous routing is still in place.",
        "{0} 服务器未通过 HTTPS 检查。原有路由保持不变。"),
    "Маршрутизация проверена. {0}": ("Routing verified. {0}", "路由验证通过。{0}"),
    "Маршрутизация пока не подтверждена. {0}": ("Routing is unverified. {0}", "路由尚未验证。{0}"),
    "Не удалось прочитать комплект восстановления от {0}.": (
        "Could not read the recovery kit saved on {0}.", "无法读取 {0} 保存的恢复包。"),
    "Архив содержит повторяющиеся записи или слишком много файлов.": (
        "The archive contains duplicate entries or too many files.", "备份包含重复条目或文件过多。"),
    "Архив содержит недопустимую запись: {0}.": (
        "The archive contains an invalid entry: {0}.", "备份包含无效条目：{0}。"),
    "Архив не содержит обязательный файл: {0}.": (
        "The archive is missing a required file: {0}.", "备份缺少必需的文件：{0}。"),
    "Распакованная копия превышает предел 160 МБ.": (
        "The extracted backup exceeds 160 MB.", "解压后的备份超过 160 MB。"),
    "В копии отсутствует библиотека libevent для redsocks.": (
        "The backup is missing the libevent library for redsocks.", "备份缺少 redsocks 所需的 libevent 库。"),
    "Можно вернуть домены из комплекта ({0}).": (
        "The recovery kit has {0} domains to restore.", "可从恢复包还原 {0} 个域名。"),
    "Домены и зоны через пробел или запятую, например .ru. Исключения действуют для IPv4-адресов, "
    "которые Flint 2 получил через DNS. DNS-over-HTTPS и ранее сохранённые в кеше адреса могут обойти сопоставление.": (
        "Separate domains and suffixes such as .ru with spaces or commas. Exceptions use IPv4 addresses learned by Flint 2 via DNS. "
        "DNS over HTTPS and previously cached addresses can bypass matching.",
        "请用空格或逗号分隔域名与后缀（如 .ru）。例外规则使用 Flint 2 通过 DNS 获得的 IPv4 地址。DNS over HTTPS 和已缓存的地址可能绕过匹配。"),
    "На роутере уже выполняется настройка. Дождись её завершения.": (
        "Router setup is already running. Wait for it to finish.", "路由器正在配置，请等待完成。"),
    "Сервер для первичной настройки": ("Server for initial setup", "初始配置使用的服务器"),
    "Выбрать позже": ("Choose later", "稍后选择"),
    "Настроить службы и правила Flint 2? DNS будет кратковременно перезапущен, аппаратное ускорение будет отключено.": (
        "Set up Flint 2 services and rules? DNS will restart briefly and hardware acceleration will be disabled.",
        "配置 Flint 2 的服务和规则？DNS 将短暂重启，硬件加速将关闭。",
    ),
    "Компоненты и правила установлены. Нужно добавить VPN-сервер.": (
        "Components and rules are ready. Add a VPN server.", "组件和规则已就绪。请添加 VPN 服务器。",
    ),
    "Компоненты и правила установлены. Выбранный сервер не прошёл проверку.": (
        "Components and rules are ready. The selected server failed its check.", "组件和规则已就绪。所选服务器未通过检查。",
    ),
    "Компоненты установлены. Контрольный запрос прошёл через выбранный прокси.": (
        "Components installed. The test request succeeded through the selected proxy.", "组件已安装。测试请求已通过所选代理。",
    ),
    "Маршрутизация уже настроена. Текущий VPN-сервер сохранён.": (
        "Routing is already configured. The current VPN server is in place.", "路由已配置，当前 VPN 服务器已保留。",
    ),
    "Discord Voice требует отдельной проверки.": ("Check Discord Voice separately.", "请单独检查 Discord 语音。"),
    "Не удалось применить правила Discord Voice.": ("Could not apply Discord Voice rules.", "无法应用 Discord 语音规则。"),
    "Flint 2 не ответил на контрольный DNS-запрос.": ("Flint 2 did not answer the DNS test.", "Flint 2 未响应 DNS 测试。"),
    "Перед настройкой маршрутизации отключи полный VPN.": ("Turn off Full VPN before setting up routing.", "配置路由前请关闭全局 VPN。"),
    "Для настройки требуется заводской dnsmasq с поддержкой ipset.": (
        "Setup requires the stock dnsmasq with ipset support.", "配置需要支持 ipset 的原厂 dnsmasq。",
    ),
    "Обнаружена прежняя настройка маршрутизации. Для неё используй восстановление из комплекта.": (
        "An earlier routing setup was found. Use its recovery kit.", "发现旧版路由配置，请使用对应的恢复包。",
    ),
    "На роутере есть неприменённые настройки. Примени их перед установкой.": (
        "Apply the router's pending settings before installation.", "请先应用路由器未提交的设置。",
    ),
    "Один из портов прокси на роутере уже занят.": ("A proxy port on the router is already in use.", "路由器上的一个代理端口已被占用。"),
    "Роутер не смог проверить файлы настройки.": ("The router could not verify the setup files.", "路由器无法验证配置文件。"),
    "Не удалось установить штатные пакеты redsocks и ipset.": (
        "Could not install the stock redsocks and ipset packages.", "无法安装原厂 redsocks 和 ipset 软件包。",
    ),
    "Не удалось проверить конфигурации Xray и Discord Voice.": (
        "Could not validate the Xray and Discord Voice configurations.", "无法验证 Xray 和 Discord 语音配置。",
    ),
    "Не удалось отключить ускорение, несовместимое с правилами маршрутизации.": (
        "Could not disable acceleration that conflicts with routing rules.", "无法关闭与路由规则冲突的加速功能。",
    ),
    "Роутер не смог применить правила маршрутизации.": ("The router could not apply the routing rules.", "路由器无法应用路由规则。"),
    "Не удалось применить настройки DNS.": ("Could not apply the DNS configuration.", "无法应用 DNS 配置。"),
    "Роутер не прошёл предварительную проверку.": ("The router failed the setup preflight check.", "路由器未通过配置预检。"),
    "Не удалось завершить настройку маршрутизации.": ("Could not complete routing setup.", "无法完成路由配置。"),
    "Настройка маршрутизации": (
        "Routing Setup",
        "路由设置",
    ),
    "Запомнить пароль": (
        "Remember password",
        "记住密码",
    ),
    "Резервные копии…": (
        "Backups…",
        "备份…",
    ),
    "Серверы": (
        "Servers",
        "服务器",
    ),
    "Вставь ссылку/подписку Happ (VLESS, VMess, Trojan, Shadowsocks, SOCKS, Hysteria 2) или Xray JSON:": (
        "Paste a Happ link or subscription (VLESS, VMess, Trojan, Shadowsocks, SOCKS, Hysteria 2), or Xray JSON:",
        "粘贴 Happ 链接或订阅（VLESS、VMess、Trojan、Shadowsocks、SOCKS、Hysteria 2）或 Xray JSON：",
    ),
    "Загрузить профили / подписку": (
        "Import profiles / subscription",
        "导入配置或订阅",
    ),
    "Проверить задержку и выбрать лучший": (
        "Test and pick fastest",
        "测试并选择最快服务器",
    ),
    "Профиль:": (
        "Profile:",
        "配置：",
    ),
    "Пинг ещё не измерялся": (
        "Latency not measured yet",
        "尚未测量延迟",
    ),
    "Куда применить выбранный профиль": (
        "Apply the selected profile",
        "应用选中的配置",
    ),
    "Threads": ("Threads", "Threads"),
    "Автозапуск Windows": ("Windows startup", "Windows 自启动"),
    "Запускать приложение и автовыбор при входе в Windows": (
        "Launch the app and Auto Select when I sign in to Windows", "登录 Windows 时启动应用和自动选择"),
    "Используются текущий адрес роутера и параметры вкладки «Автовыбор». Нужны подписка и сохранённый пароль.": (
        "Uses the current router address and Auto Select settings. Requires a subscription and a saved password.",
        "使用当前路由器地址和自动选择设置。需要订阅和已保存的密码。"),
    "Сохранить автозапуск": ("Save startup settings", "保存自启动设置"),
    "Автозапуск включён.": ("Startup enabled.", "已启用自启动。"),
    "Автозапуск отключён.": ("Startup disabled.", "已关闭自启动。"),
    "Не удалось прочитать параметры автозапуска: {0}": (
        "Could not read startup settings: {0}", "无法读取自启动设置：{0}"),
    "Для автозапуска подключись к роутеру с включённым «Запомнить пароль».": (
        "Connect to the router with Remember password enabled to use startup.",
        "若要使用自启动，请勾选「记住密码」并连接路由器。"),
    "Укажи адрес и логин роутера.": ("Enter the router address and username.", "请输入路由器地址和用户名。"),
    "Автовыбор при входе в Windows не запущен. Проверь параметры автозапуска, подписку и сохранённый пароль.": (
        "Auto Select did not start at sign-in. Check the startup settings, subscription, and saved password.",
        "登录时未启动自动选择。请检查自启动设置、订阅和已保存的密码。"),
    "Автозапуск ждёт подключения к роутеру…": (
        "Waiting for the router at startup…", "自启动正在等待路由器连接…"),
    "Автозапуск ждёт отключения полного VPN…": (
        "Startup is waiting for Full VPN to turn off…", "自启动正在等待全局 VPN 关闭…"),
    "Только Discord Voice": (
        "Discord Voice only",
        "仅 Discord 语音",
    ),
    "Применить выбранный профиль": (
        "Apply selected profile",
        "应用选中的配置",
    ),
    "Включить текущую Hysteria": (
        "Switch to current Hysteria",
        "切换到当前 Hysteria",
    ),
    "Импортируй поддерживаемый Happ-профиль, Xray JSON или выбери сервер из подписок. Кнопка Discord Voice принимает только VLESS; остальные профили можно применить как основной прокси.": (
        "Import a supported Happ profile or Xray JSON, or select a server from subscriptions. Discord Voice requires VLESS. Other profiles can be used as the main proxy.",
        "导入受支持的 Happ 配置或 Xray JSON，或从订阅中选择服务器。Discord 语音需要 VLESS，其他配置可用作主代理。",
    ),
    "Переключать Discord Voice вместе с основным сервером": (
        "Switch Discord Voice with the main server",
        "让 Discord 语音跟随主服务器切换",
    ),
    "Discord Voice не переключился. Повторю в следующем цикле.": (
        "Discord Voice could not switch. Retrying in the next cycle.",
        "Discord 语音切换失败，将在下一轮重试。",
    ),
    "Автовыбор": (
        "Auto Select",
        "自动选择",
    ),
    "Интервал после окончания замера, минут": (
        "Minutes between latency checks",
        "延迟检测间隔（分钟）",
    ),
    "Запустить автовыбор": (
        "Start auto select",
        "开始自动选择",
    ),
    "Серверы берутся из всех сохранённых подписок.": (
        "Servers come from all saved subscriptions.",
        "服务器来自所有已保存的订阅。",
    ),
    "Перед каждым замером обновляются все сохранённые подписки.": (
        "All saved subscriptions are refreshed before each measurement round.",
        "每轮测速前都会更新所有已保存的订阅。",
    ),
    "Обновляю все подписки перед замером…": (
        "Refreshing all subscriptions before testing servers…",
        "正在测速前更新所有订阅…",
    ),
    "Не удалось запустить обновление подписок. Использую сохранённые серверы.": (
        "Could not start the subscription refresh. Using cached servers.",
        "无法启动订阅更新，将使用已缓存的服务器。",
    ),
    "Свернуть в фон": (
        "Minimize to tray",
        "最小化到托盘",
    ),
    "Постоянный сервер для приложений": (
        "Pinned server for apps",
        "应用专用固定服务器",
    ),
    "Закрепить выбранный во вкладке «Серверы»": (
        "Pin selected server from Servers",
        "固定“服务器”标签页中选中的服务器",
    ),
    "Для приложений с поддержкой SOCKS5.": (
        "For apps that support SOCKS5.",
        "适用于支持 SOCKS5 的应用。",
    ),
    "Открыть Chrome или Edge через постоянный сервер": (
        "Open Chrome or Edge via pinned server",
        "通过固定服务器打开 Chrome 或 Edge",
    ),
    "Отключить постоянный сервер": (
        "Disconnect pinned server",
        "断开固定服务器",
    ),
    "Готовые наборы доменов": (
        "Domain presets",
        "预设域名组",
    ),
    "Добавить все наборы": (
        "Add all presets",
        "添加全部预设",
    ),
    "Все домены набора уже есть в списке.": (
        "All domains in the preset are already covered.",
        "此预设中的所有域名均已包含在列表中。",
    ),
    "Добавлено доменов: {0}. Нажми «Применить список к роутеру».": (
        "Added domains: {0}. Click Apply list to router.",
        "已添加 {0} 个域名。请点击“将列表应用到路由器”。",
    ),
    "Сайты": (
        "Domains",
        "域名",
    ),
    "Домены из этого списка идут через текущий основной прокси (ai_proxy). Можно вставить домен или полный URL. Поддомены googlevideo.com автоматически объединяются в googlevideo.com для YouTube-видео.": (
        "Domains in this list go through the main proxy (ai_proxy). Paste a domain or full URL. Subdomains of googlevideo.com are grouped under googlevideo.com for YouTube video.",
        "此列表中的域名通过主代理（ai_proxy）访问。可粘贴域名或完整 URL。YouTube 视频的 googlevideo.com 子域名会合并到 googlevideo.com。",
    ),
    "Вставить из буфера": (
        "Paste from clipboard",
        "从剪贴板粘贴",
    ),
    "Вставляй по одной ссылке подписки.": (
        "Paste one subscription URL at a time.",
        "请每次粘贴一个订阅链接。",
    ),
    "Добавить": (
        "Add",
        "添加",
    ),
    "Удалить выбранные": (
        "Remove selected",
        "删除选中项",
    ),
    "Добавить домены YouTube": (
        "Add YouTube domains",
        "添加 YouTube 域名",
    ),
    "Проверить видеосервер": (
        "Check video host",
        "检测视频服务器",
    ),
    "Применить список к роутеру": (
        "Apply list to router",
        "将列表应用到路由器",
    ),
    "После добавления устройства должны использовать Flint 2 как DNS; иногда нужно переподключить сайт, чтобы он запросил DNS заново.": (
        "Devices must use Flint 2 for DNS. Reconnect to a site if the device needs to look it up again.",
        "设备必须使用 Flint 2 作为 DNS。如果设备需要重新解析域名，请重新连接该网站。",
    ),
    "Статистика": (
        "Statistics",
        "统计",
    ),
    "Прокси на роутере": (
        "Router proxy",
        "路由器代理",
    ),
    "Проверить статус": (
        "Check status",
        "检查状态",
    ),
    "Перезапустить активный прокси": (
        "Restart active proxy",
        "重启当前代理",
    ),
    "Обновить сейчас": (
        "Refresh now",
        "立即刷新",
    ),
    "Обновлять автоматически каждые 5 секунд": (
        "Refresh every 5 seconds",
        "每 5 秒自动刷新",
    ),
    "Память": (
        "Memory",
        "内存",
    ),
    "Средняя нагрузка (1 / 5 / 15 мин)": (
        "Load averages (1 / 5 / 15 min)",
        "平均负载（1 / 5 / 15 分钟）",
    ),
    "Время работы": (
        "Uptime",
        "运行时间",
    ),
    "Хранилище /overlay": (
        "/overlay storage",
        "/overlay 存储",
    ),
    "Скорость интерфейсов": (
        "Interface throughput",
        "接口速率",
    ),
    "Интерфейс": (
        "Interface",
        "接口",
    ),
    "Получение": (
        "Receive",
        "接收",
    ),
    "Передача": (
        "Transmit",
        "发送",
    ),
    "Скорость рассчитывается по счётчикам интерфейсов; WAN определяется по маршруту до интернета, LAN — br-lan.": (
        "Rates use interface counters. WAN follows the Internet route and LAN uses br-lan.",
        "速率根据接口计数器计算。WAN 由互联网路由确定，LAN 使用 br-lan。",
    ),
    "Подписки": (
        "Subscriptions",
        "订阅",
    ),
    "Добавляй ссылки подписок Happ или других провайдеров. Список и кэш серверов хранятся локально в зашифрованном виде.": (
        "Add subscription URLs from Happ or other providers. The list and cached servers are encrypted on this PC.",
        "可添加 Happ 或其他提供商的订阅链接。订阅列表和服务器缓存加密存储在本机。",
    ),
    "Название": (
        "Name",
        "名称",
    ),
    "URL подписки": (
        "Subscription URL",
        "订阅 URL",
    ),
    "Обновить выбранные": (
        "Update selected",
        "更新选中项",
    ),
    "Обновить все": (
        "Update all",
        "全部更新",
    ),
    "Показать серверы выбранных": (
        "Show selected servers",
        "显示所选订阅的服务器",
    ),
    "Удалить": (
        "Remove",
        "删除",
    ),
    "Консоль": (
        "Console",
        "控制台",
    ),
    "Команды выполняются на роутере от имени подключённого пользователя SSH. Каждая команда запускается отдельно; интерактивные программы вроде vi не поддерживаются.": (
        "Commands run on the router as the connected SSH user. Each command runs separately. Interactive programs such as vi are unsupported.",
        "命令以当前 SSH 用户身份在路由器上运行。每条命令单独执行，不支持 vi 等交互式程序。",
    ),
    "Выполнить": (
        "Run",
        "运行",
    ),
    "Файлы роутера": (
        "Router Files",
        "路由器文件",
    ),
    "Просмотр каталогов и редактирование UTF-8 текстовых файлов. Для сохранения нужны права SSH-пользователя.": (
        "Browse folders and edit UTF-8 text files. Saving requires write access for the SSH user.",
        "浏览目录并编辑 UTF-8 文本文件。保存需要 SSH 用户拥有写入权限。",
    ),
    "← Назад": (
        "← Back",
        "← 返回",
    ),
    "Вперёд →": (
        "Forward →",
        "前进 →",
    ),
    "Открыть каталог": (
        "Open folder",
        "打开目录",
    ),
    "Вверх": (
        "Up",
        "上一级",
    ),
    "Обновить": (
        "Refresh",
        "刷新",
    ),
    "Имя": (
        "Name",
        "名称",
    ),
    "Тип": (
        "Type",
        "类型",
    ),
    "Размер": (
        "Size",
        "大小",
    ),
    "Текстовый редактор": (
        "Text editor",
        "文本编辑器",
    ),
    "Дважды щёлкни по текстовому файлу, чтобы открыть его": (
        "Double-click a text file to open it",
        "双击打开文本文件",
    ),
    "Сохранить файл": (
        "Save file",
        "保存文件",
    ),
    "Результат": (
        "Log",
        "日志",
    ),
    "Сначала подключись к Flint 2.": (
        "Connect to Flint 2 first.",
        "请先连接 Flint 2。",
    ),
    "Ошибка: {0}\n": (
        "Error: {0}\n",
        "错误：{0}\n",
    ),
    "[код завершения: {0}]\n": (
        "[exit code: {0}]\n",
        "[退出状态：{0}]\n",
    ),
    "Загружаю {0}…": (
        "Loading {0}…",
        "正在加载 {0}…",
    ),
    "Не удалось открыть каталог: {0}": (
        "Could not open the folder: {0}",
        "无法打开目录：{0}",
    ),
    "Папка": (
        "Folder",
        "目录",
    ),
    "Файл": (
        "File",
        "文件",
    ),
    "Ссылка": (
        "Link",
        "链接",
    ),
    "  {0} байт": (
        "  {0} bytes",
        "  {0} 字节",
    ),
    "{0} — объектов: {1}": (
        "{0} — {1} items",
        "{0} — {1} 项",
    ),
    "Открывать можно только обычные файлы и каталоги.": (
        "Only regular files and folders can be opened.",
        "只能打开普通文件和目录。",
    ),
    "Открываю {0}…": (
        "Opening {0}…",
        "正在打开 {0}…",
    ),
    "Не удалось открыть файл: {0}": (
        "Could not open file: {0}",
        "无法打开文件：{0}",
    ),
    "Открыт: {0}  {1}": (
        "Open: {0}  {1}",
        "已打开：{0}  {1}",
    ),
    "Сначала открой текстовый файл из списка.": (
        "Open a text file from the list first.",
        "请先从列表中打开文本文件。",
    ),
    "Сохраняю {0}…": (
        "Saving {0}…",
        "正在保存 {0}…",
    ),
    "Сохранено: {0}": (
        "Saved: {0}",
        "已保存：{0}",
    ),
    "Не удалось сохранить: {0}": (
        "Could not save: {0}",
        "无法保存：{0}",
    ),
    "Проверяю процессы и порты…": (
        "Checking processes and ports…",
        "正在检查进程和端口…",
    ),
    "Не удалось определить состояние сервисов.": (
        "Could not determine service status.",
        "无法确定服务状态。",
    ),
    "Основной: {0} ({1}); Xray: {2}; Hysteria: {3}; redsocks: {4}; Discord: {5}; zapret: {6}": (
        "Main: {0} ({1}); Xray: {2}; Hysteria: {3}; redsocks: {4}; Discord: {5}; zapret: {6}",
        "主代理：{0}（{1}）；Xray：{2}；Hysteria：{3}；redsocks：{4}；Discord：{5}；zapret：{6}",
    ),
    "работает": (
        "running",
        "运行中",
    ),
    "не отвечает на порту": (
        "port not responding",
        "端口无响应",
    ),
    "Ошибка проверки: {0}": (
        "Status check failed: {0}",
        "状态检查失败：{0}",
    ),
    "Статус недоступен": (
        "Status unavailable",
        "状态不可用",
    ),
    "Неизвестный активный прокси-движок: {0}": (
        "Unknown active proxy engine: {0}",
        "未知的当前代理引擎：{0}",
    ),
    "пусто": (
        "empty",
        "空",
    ),
    "Не удалось подготовить перезапуск: {0}": (
        "Could not prepare restart: {0}",
        "无法准备重启：{0}",
    ),
    "Перезапускаю {0}…": (
        "Restarting {0}…",
        "正在重启 {0}…",
    ),
    "Не удалось перезапустить {0}.": (
        "Could not restart {0}.",
        "无法重启 {0}。",
    ),
    "Перезапуск {0} не удался: {1}": (
        "Restart failed for {0}: {1}",
        "{0} 重启失败：{1}",
    ),
    "{0} перезапущен. Проверяю состояние…": (
        "{0} restarted. Checking status…",
        "{0} 已重启，正在检查状态…",
    ),
    "Останови автовыбор и дождись завершения текущей команды.": (
        "Stop auto select and let the current command finish.",
        "请停止自动选择并等待当前命令执行完毕。",
    ),
    "Резервные копии": (
        "Backups",
        "备份",
    ),
    "Резервные копии Flint 2": (
        "Flint 2 backups",
        "Flint 2 备份",
    ),
    "Сохраняются настройки роутера и файлы маршрутизации. Перед экспериментом отдельно скачай образ текущей прошивки. Для восстановления нужны тот же роутер, та же версия прошивки и эта учётная запись Windows на этом ПК.": (
        "Backups include router settings and routing files. Download the current firmware image separately before experimenting. Restoring requires the same router, firmware version, PC, and Windows account.",
        "备份包含路由器设置和路由文件。更换固件前请另行下载当前固件镜像。恢复需要同一台路由器、相同固件版本、同一台电脑和 Windows 帐户。",
    ),
    "Резервная копия Flint 2": (
        "Flint 2 backup",
        "Flint 2 备份文件",
    ),
    "Восстановить копию?": (
        "Restore backup?",
        "要恢复备份吗？",
    ),
    "{0}\n\nТекущие настройки сети, Wi-Fi, пароли и файлы прокси будут заменены. Продолжить?": (
        "{0}\n\nThis will replace the current network and Wi-Fi settings, passwords, and proxy files. Continue?",
        "{0}\n\n当前的网络设置、Wi-Fi 设置、密码和代理文件将被替换。是否继续？",
    ),
    "Восстанавливаю файлы…": (
        "Restoring files…",
        "正在恢复文件…",
    ),
    "Сохраняю резервную копию на ПК…": (
        "Saving backup to PC…",
        "正在将备份保存到电脑…",
    ),
    "… Полный список в журнале.": (
        "… See the log for the full list.",
        "… 完整列表请查看日志。",
    ),
    "Не удалось завершить операцию: ": (
        "Could not complete the operation: ",
        "操作未完成：",
    ),
    "Сохранить на ПК…": (
        "Save to PC…",
        "保存到电脑…",
    ),
    "Восстановить из файла…": (
        "Restore from file…",
        "从文件恢复…",
    ),
    "Сначала останови автовыбор или дождись окончания замера.": (
        "Stop auto select or wait for the measurement to finish.",
        "请停止自动选择或等待延迟测量完成。",
    ),
    "Маршрутизация Flint 2": (
        "Flint 2 routing",
        "Flint 2 路由",
    ),
    "Восстановить маршрутизацию?": (
        "Restore routing?",
        "要恢复路由吗？",
    ),
    "Восстановить недостающие файлы и домены из комплекта этого ПК? Может потребоваться запуск служб или перезапуск DNS.": (
        "Restore missing files and domains from this PC's recovery kit? Services may need to start or DNS may need to restart.",
        "要从此电脑的恢复套件还原缺失的文件和域名吗？可能需要启动服务或重启 DNS。",
    ),
    "Идёт проверка…": (
        "Checking…",
        "正在检查…",
    ),
    "Идёт операция. Дождись завершения…": (
        "Working. Wait for the operation to finish…",
        "正在处理，请等待操作完成…",
    ),
    "Требуется настроить: ": (
        "Setup required: ",
        "需要配置：",
    ),
    "Проверить": (
        "Check",
        "检查",
    ),
    "Сохранить комплект на ПК": (
        "Save recovery kit to PC",
        "将恢复包保存到电脑",
    ),
    "Установить недостающее": (
        "Install missing components",
        "安装缺少的组件",
    ),
    "Основной прокси: {0}": (
        "Main proxy: {0}",
        "主代理：{0}",
    ),
    "Идёт замер": (
        "Latency test running",
        "正在测试延迟",
    ),
    "Дождись завершения проверки серверов, затем переподключайся.": (
        "Wait for the server check to finish before reconnecting.",
        "请等待服务器检测完成后重新连接。",
    ),
    "Подключаюсь…": (
        "Connecting…",
        "正在连接…",
    ),
    "Пароль сохранён в зашифрованном хранилище Windows.": (
        "Password saved in encrypted Windows storage.",
        "密码已保存到 Windows 加密存储。",
    ),
    "Не удалось сохранить пароль: {0}": (
        "Could not save the password: {0}",
        "无法保存密码：{0}",
    ),
    "Пароль не сохранён": (
        "Password not saved",
        "密码未保存",
    ),
    "Подключение работает, но сохранить пароль не удалось:\n{0}": (
        "The connection is working, but the password could not be saved:\n{0}",
        "连接成功，但无法保存密码：\n{0}",
    ),
    "не определён": (
        "undetermined",
        "未确定",
    ),
    "Подключено к {0}": (
        "Connected to {0}",
        "已连接到 {0}",
    ),
    "Подключение установлено; домены загружены с роутера.": (
        "Connected. Domains loaded from the router.",
        "连接成功。已从路由器加载域名。",
    ),
    "SSH подключён. Открой «Настройка маршрутизации» для установки компонентов.": (
        "SSH connected. Open Routing Setup to install components.",
        "SSH 已连接。打开“路由设置”以安装组件。",
    ),
    "Ошибка подключения": (
        "Connection error",
        "连接错误",
    ),
    "Введи пароль": (
        "Enter password",
        "输入密码",
    ),
    "Пароль сохранится после успешного подключения к роутеру.": (
        "The password will be saved after a successful connection.",
        "连接成功后将保存密码。",
    ),
    "Пароль будет сохранён после успешного подключения": (
        "The password will be saved after a successful connection.",
        "连接成功后将保存密码。",
    ),
    "Сохранённый пароль удалён.": (
        "Saved password removed.",
        "已删除保存的密码。",
    ),
    "Не удалось удалить сохранённый пароль: {0}": (
        "Could not remove the saved password: {0}",
        "无法删除保存的密码：{0}",
    ),
    "Не удалось удалить пароль": (
        "Could not remove password",
        "无法删除密码",
    ),
    "Считываю метрики…": (
        "Reading metrics…",
        "正在读取统计数据…",
    ),
    "Роутер не вернул статистику.": (
        "The router returned no statistics.",
        "路由器未返回统计数据。",
    ),
    "Б": (
        "B",
        "B",
    ),
    "КиБ": (
        "KiB",
        "KiB",
    ),
    "МиБ": (
        "MiB",
        "MiB",
    ),
    "ГиБ": (
        "GiB",
        "GiB",
    ),
    "ТиБ": (
        "TiB",
        "TiB",
    ),
    "{0} ТиБ": (
        "{0} TiB",
        "{0} TiB",
    ),
    "Ошибка чтения: {0}": (
        "Read error: {0}",
        "读取错误：{0}",
    ),
    "— (ожидаю следующий замер)": (
        "— (waiting for the next sample)",
        "—（等待下一次采样）",
    ),
    "{0} / {1} ({2}%); свободно {3}": (
        "{0} / {1} ({2}%); {3} free",
        "{0} / {1}（{2}%）；剩余 {3}",
    ),
    "{0} д {1} ч {2} мин": (
        "{0} d {1} h {2} min",
        "{0} 天 {1} 小时 {2} 分钟",
    ),
    "{0} ч {1} мин": (
        "{0} h {1} min",
        "{0} 小时 {1} 分钟",
    ),
    "занято {0} / {1} ({2}); свободно {3}": (
        "{0} / {1} used ({2}); {3} free",
        "已用 {0} / {1}（{2}）；剩余 {3}",
    ),
    "{0} Мбит/с": (
        "{0} Mbps",
        "{0} Mbps",
    ),
    "Последнее обновление: {0}; частота: 5 с": (
        "Last updated: {0} (every 5 seconds)",
        "最近更新：{0}（每 5 秒）",
    ),
    "Дождись завершения проверки серверов перед загрузкой другой подписки.": (
        "Wait for the server check to finish before loading another subscription.",
        "请等待服务器检测完成后再加载其他订阅。",
    ),
    "Загружено профилей: {0}": (
        "Profiles loaded: {0}",
        "已加载 {0} 个配置",
    ),
    "Профиль не загружен": (
        "Profile not loaded",
        "配置未加载",
    ),
    "ещё не обновлялась": (
        "never updated",
        "尚未更新",
    ),
    " · ошибка обновления": (
        " · update failed",
        " · 更新失败",
    ),
    "{0} · {1} серверов · {2}{3}": (
        "{0} · {1} servers · {2}{3}",
        "{0} · {1} 台服务器 · {2}{3}",
    ),
    "Сохранено подписок: {0}": (
        "Subscriptions saved: {0}",
        "已保存 {0} 个订阅",
    ),
    "Хранилище недоступно": (
        "Storage unavailable",
        "存储不可用",
    ),
    "Не удалось открыть прежние подписки. Чтобы случайно не затереть их, сначала восстанови или удали файл хранилища вручную.": (
        "Could not open existing subscriptions. Restore or delete the storage file manually before adding new ones to avoid overwriting it.",
        "无法打开现有订阅。为避免覆盖，请先手动恢复或删除存储文件。",
    ),
    "Идёт обновление": (
        "Update in progress",
        "正在更新",
    ),
    "Подожди, пока завершится текущее обновление подписок.": (
        "Wait for the current subscription update to finish.",
        "请等待当前订阅更新完成。",
    ),
    "Проверь ссылку": (
        "Check the link",
        "检查链接",
    ),
    "Вставь полную ссылку подписки, начинающуюся с https:// или http://.": (
        "Paste the full subscription URL starting with https:// or http://.",
        "请粘贴以 https:// 或 http:// 开头的完整订阅 URL。",
    ),
    "Слишком длинная ссылка": (
        "URL too long",
        "链接过长",
    ),
    "Ссылка подписки превышает 4096 символов.": (
        "The subscription URL exceeds 4,096 characters.",
        "订阅链接超过 4096 个字符。",
    ),
    "Уже добавлена": (
        "Already added",
        "已添加",
    ),
    "Такая ссылка уже есть в списке. Выбери её и нажми «Обновить выбранные».": (
        "This URL is already in the list. Select it and click Update selected.",
        "此链接已在列表中。选中它，然后点击“更新选中项”。",
    ),
    "Не удалось сохранить": (
        "Could not save",
        "无法保存",
    ),
    "Выбери подписку": (
        "Select a subscription",
        "选择订阅",
    ),
    "Отметь одну или несколько подписок в списке.": (
        "Select one or more subscriptions from the list.",
        "请从列表中选择一个或多个订阅。",
    ),
    "Нет подписок": (
        "No subscriptions",
        "没有订阅",
    ),
    "Сначала добавь ссылку подписки.": (
        "Add a subscription URL first.",
        "请先添加订阅链接。",
    ),
    "Обновляю {0} подписок…": (
        "Updating {0} subscriptions…",
        "正在更新 {0} 个订阅…",
    ),
    "Обновляю {0}/{1}: {2}…": (
        "Updating {0}/{1}: {2}…",
        "正在更新 {0}/{1}：{2}…",
    ),
    "[адрес подписки]": (
        "[subscription URL]",
        "[订阅 URL]",
    ),
    "Не удалось сохранить обновлённый кэш подписок: {0}": (
        "Could not save the updated subscription cache: {0}",
        "无法保存更新后的订阅缓存：{0}",
    ),
    "Кэш сохранён локально.": (
        "Cache saved locally.",
        "缓存已保存到本机。",
    ),
    "Кэш не удалось сохранить на диск.": (
        "Could not write the cache to disk.",
        "无法将缓存写入磁盘。",
    ),
    "Обновлено: {0}; ошибок: {1}. {2}": (
        "Updated: {0}; failed: {1}. {2}",
        "成功：{0}；失败：{1}。{2}",
    ),
    "Обновление подписок завершено: успешно {0}, с ошибкой {1}.": (
        "Subscription update complete: {0} succeeded, {1} failed.",
        "订阅更新完成：成功 {0} 个，失败 {1} 个。",
    ),
    "Выбери подписки": (
        "Select subscriptions",
        "选择订阅",
    ),
    "Отметь одну или несколько подписок, чтобы показать их серверы.": (
        "Select one or more subscriptions to show their servers.",
        "请选择一个或多个订阅以显示服务器。",
    ),
    "В выбранных подписках нет кэшированных серверов. Обнови их.": (
        "There are no cached servers for the selected subscriptions. Update them first.",
        "所选订阅没有缓存的服务器。请先更新订阅。",
    ),
    "Профили загружены из локального кэша подписок": (
        "Profiles loaded from the local subscription cache",
        "已从本地订阅缓存加载配置",
    ),
    "Показано серверов из подписок: {0}": (
        "Showing {0} subscription servers",
        "正在显示 {0} 台订阅服务器",
    ),
    "Дождись завершения обновления перед удалением подписки.": (
        "Wait for the update to finish before removing subscriptions.",
        "请等待更新完成后删除订阅。",
    ),
    "Отметь подписки, которые нужно удалить.": (
        "Select the subscriptions to remove.",
        "请选择要删除的订阅。",
    ),
    "Удалено подписок: {0}": (
        "Subscriptions removed: {0}",
        "已删除 {0} 个订阅",
    ),
    " — {0} мс туннель": (
        " — {0} ms through tunnel",
        " — 隧道延迟 {0} 毫秒",
    ),
    "Останавливаю после текущей операции…": (
        "Stopping after the current operation…",
        "当前操作结束后停止…",
    ),
    "Интервал должен быть от 1 до 1440 минут.": (
        "The interval must be between 1 and 1,440 minutes.",
        "间隔必须为 1 到 1440 分钟。",
    ),
    "Дождись окончания ручного замера.": (
        "Wait for the manual check to finish.",
        "请等待手动检测完成。",
    ),
    "Сначала обнови хотя бы одну подписку.": (
        "Update at least one subscription first.",
        "请先更新至少一个订阅。",
    ),
    "Остановить автовыбор": (
        "Stop auto select",
        "停止自动选择",
    ),
    "Замер {0}/{1}": (
        "Measurement {0}/{1}",
        "正在测量 {0}/{1}",
    ),
    "Нет доступных серверов.": (
        "No reachable servers.",
        "没有可用的服务器。",
    ),
    "{0} — {1} мс.": (
        "{0} — {1} ms.",
        "{0} — {1} 毫秒。",
    ),
    "{0} Следующий замер через {1} мин.": (
        "{0} Next check in {1} min.",
        "{0} 将在 {1} 分钟后再次检测。",
    ),
    "Автовыбор остановлен: {0}": (
        "Auto select stopped: {0}",
        "自动选择已停止：{0}",
    ),
    "Не переводить ПК в сон во время автовыбора": (
        "Keep the PC awake during Auto Select",
        "自动选择运行时阻止电脑进入睡眠",
    ),
    "Windows не удалось удержать от сна. Автовыбор запущен.": (
        "Windows could not be kept awake. Auto Select is running.",
        "无法阻止 Windows 进入睡眠。自动选择已启动。",
    ),
    "Подключись к Flint 2 снова с включённым «Запомнить пароль».": (
        "Reconnect to Flint 2 with Remember password enabled.",
        "请启用“记住密码”并重新连接 Flint 2。",
    ),
    "Роутер не ответил на проверку SSH.": (
        "The router did not respond to the SSH check.",
        "路由器未响应 SSH 检查。",
    ),
    "Связь с Flint 2 потеряна. Переподключаюсь…": (
        "Connection to Flint 2 lost. Reconnecting…",
        "与 Flint 2 的连接已断开。正在重新连接…",
    ),
    "Связь с Flint 2 восстановлена. Автовыбор продолжается.": (
        "Connection to Flint 2 restored. Auto Select is resuming.",
        "已恢复与 Flint 2 的连接。继续自动选择。",
    ),
    "Автовыбор остановлен.": (
        "Auto select stopped.",
        "自动选择已停止。",
    ),
    "Сначала отключи прежний постоянный сервер.": (
        "Disconnect the current pinned server first.",
        "请先断开当前固定服务器。",
    ),
    "{0} · SOCKS5 для выбранных приложений: 127.0.0.1:19882": (
        "{0} · SOCKS5 for selected apps: 127.0.0.1:19882",
        "{0} · 所选应用的 SOCKS5：127.0.0.1:19882",
    ),
    "Постоянный сервер": (
        "Pinned server",
        "固定服务器",
    ),
    "Постоянный сервер отключён.": (
        "Pinned server disconnected.",
        "固定服务器已断开。",
    ),
    "Сначала закрепи сервер.": (
        "Pin a server first.",
        "请先固定一台服务器。",
    ),
    "Выбери chrome.exe или msedge.exe": (
        "Select chrome.exe or msedge.exe",
        "选择 chrome.exe 或 msedge.exe",
    ),
    "Браузер": (
        "Browser",
        "浏览器",
    ),
    "Выбор браузера": (
        "Select browser",
        "选择浏览器",
    ),
    "Этот запуск поддерживает Chrome и Edge.": (
        "This launcher supports Chrome and Edge.",
        "此功能支持 Chrome 和 Edge。",
    ),
    "Запуск браузера": (
        "Launch browser",
        "启动浏览器",
    ),
    "Нет серверов": (
        "No servers",
        "没有服务器",
    ),
    "Сначала загрузи профили или подписку.": (
        "Import profiles or a subscription first.",
        "请先导入配置或订阅。",
    ),
    "Нужен роутер": (
        "Router connection required",
        "需要连接路由器",
    ),
    "Проверяю {0} серверов через Flint 2 до 1.1.1.1…": (
        "Checking {0} servers through Flint 2 against 1.1.1.1…",
        "正在通过 Flint 2 使用 1.1.1.1 检测 {0} 台服务器…",
    ),
    "Проверяю {0}/{1}: {2}…": (
        "Checking {0}/{1}: {2}…",
        "正在检测 {0}/{1}：{2}…",
    ),
    "Лучший доступный: {0} — {1} мс через туннель. Он выбран.": (
        "Selected the fastest reachable server: {0} ({1} ms through the tunnel).",
        "已选择最快的可用服务器：{0}（隧道延迟 {1} 毫秒）。",
    ),
    "Задержка: {0} ответили, {1} недоступны. Выбран профиль с минимальной задержкой туннеля.": (
        "Latency check: {0} responded, {1} unreachable. Selected the profile with the lowest tunnel latency.",
        "延迟检测：{0} 台已响应，{1} 台不可用。已选择隧道延迟最低的配置。",
    ),
    "Задержка измерена для {0} серверов; выбран минимум: {1} ({2} мс через туннель).": (
        "Measured {0} servers. Selected {1} ({2} ms through the tunnel).",
        "已检测 {0} 台服务器，选中 {1}（隧道延迟 {2} 毫秒）。",
    ),
    "Нет доступных серверов — проверь интернет или параметры профилей.": (
        "No reachable servers. Check your Internet connection or profile settings.",
        "没有可用的服务器。请检查互联网连接或配置设置。",
    ),
    "ошибка без подробностей": (
        "error without details",
        "无详细信息的错误",
    ),
    "Проверка задержки не прошла ни для одного профиля. Причины: ": (
        "Latency checks failed for all profiles. Reasons: ",
        "所有配置的延迟检测均失败。原因：",
    ),
    "Замер не удался. Подробная причина записана внизу окна.": (
        "Latency test failed. See the log at the bottom of the window.",
        "延迟检测失败。请查看窗口底部的日志。",
    ),
    "Сначала загрузи профиль и выбери сервер.": (
        "Load a profile and select a server first.",
        "请先加载配置并选择服务器。",
    ),
    "Для отдельного Discord Voice сейчас можно выбрать только VLESS.": (
        "Discord Voice requires a VLESS profile.",
        "Discord 语音需要 VLESS 配置。",
    ),
    "Роутер не применил профиль Discord.": (
        "The router did not apply the Discord profile.",
        "路由器未应用 Discord 配置。",
    ),
    "Discord Voice обновлён: {0}": (
        "Discord Voice updated: {0}",
        "Discord 语音已更新：{0}",
    ),
    "Готово": (
        "Done",
        "完成",
    ),
    "Профиль Discord Voice применён. Остальной трафик не затронут.": (
        "Discord Voice profile applied. Other traffic is unaffected.",
        "已应用 Discord 语音配置。其他流量不受影响。",
    ),
    "Не удалось применить профиль": (
        "Could not apply the profile",
        "无法应用配置",
    ),
    "Сначала останови автовыбор.": (
        "Stop auto select first.",
        "请先停止自动选择。",
    ),
    "Основной прокси: ": (
        "Main proxy: ",
        "主代理：",
    ),
    "Основной прокси переключён на {0}: {1}": (
        "Main proxy switched to {0}: {1}",
        "主代理已切换到 {0}：{1}",
    ),
    "Основной прокси переведён на профиль {0}.": (
        "The main proxy now uses profile {0}.",
        "主代理现在使用配置 {0}。",
    ),
    "Роутер не переключил основной прокси на Xray.": (
        "The router did not switch the main proxy to Xray.",
        "路由器未将主代理切换到 Xray。",
    ),
    "Hysteria не запустилась; прежняя конфигурация восстановлена.": (
        "Hysteria failed to start. The previous configuration was restored.",
        "Hysteria 启动失败。已恢复之前的配置。",
    ),
    "Не удалось вернуть Hysteria.": (
        "Could not switch back to Hysteria.",
        "无法切回 Hysteria。",
    ),
    "Основной прокси: hysteria": (
        "Main proxy: hysteria",
        "主代理：hysteria",
    ),
    "Основной прокси возвращён на Hysteria.": (
        "The main proxy switched back to Hysteria.",
        "主代理已切回 Hysteria。",
    ),
    "Ошибка": (
        "Error",
        "错误",
    ),
    "В буфере обмена нет текста.": (
        "There is no text on the clipboard.",
        "剪贴板中没有文本。",
    ),
    "Введи или вставь домен.": (
        "Enter or paste a domain.",
        "请输入或粘贴域名。",
    ),
    "Проверь «{0}». {1}": (
        "Check “{0}”. {1}",
        "请检查“{0}”。{1}",
    ),
    "Добавлено доменов: {0}.": (
        "Domains added: {0}.",
        "已添加 {0} 个域名。",
    ),
    "Домен {0} уже добавлен.": (
        "Domain {0} is already in the list.",
        "域名 {0} 已在列表中。",
    ),
    "Уже добавлены: ": (
        "Already added: ",
        "已添加：",
    ),
    "Проверка видеосервера": (
        "Video host check",
        "视频服务器检测",
    ),
    "Вставь имя видеосервера YouTube, ссылку или строку ошибки из Chrome:": (
        "Paste a YouTube video hostname, URL, or Chrome error line:",
        "粘贴 YouTube 视频服务器的主机名、URL 或 Chrome 错误行：",
    ),
    "Нужно полное имя сервера под googlevideo.com или youtube.com.": (
        "Enter a full hostname under googlevideo.com or youtube.com.",
        "请输入 googlevideo.com 或 youtube.com 下的完整主机名。",
    ),
    "Проверяю {0}…": (
        "Checking {0}…",
        "正在检测 {0}…",
    ),
    "DNS на ПК: {0}": (
        "PC DNS: {0}",
        "本机 DNS：{0}",
    ),
    "есть в ai_proxy": (
        "present in ai_proxy",
        "已在 ai_proxy 中",
    ),
    "не удалось проверить ai_proxy": (
        "could not check ai_proxy",
        "无法检查 ai_proxy",
    ),
    "IPv4 на ПК {0}: {1}": (
        "PC IPv4 {0}: {1}",
        "本机 IPv4 {0}：{1}",
    ),
    "Проверка ai_proxy: {0}": (
        "ai_proxy check: {0}",
        "ai_proxy 检查：{0}",
    ),
    "HTTPS с ПК: HTTP {0}": (
        "HTTPS from PC: HTTP {0}",
        "本机 HTTPS：HTTP {0}",
    ),
    "HTTPS с ПК: {0}": (
        "HTTPS from PC: {0}",
        "本机 HTTPS：{0}",
    ),
    "Неизвестный основной прокси: {0}": (
        "Unknown main proxy: {0}",
        "未知的主代理：{0}",
    ),
    "Через {0}: ": (
        "Through {0}: ",
        "通过 {0}：",
    ),
    "ошибка подключения": (
        "connection error",
        "连接错误",
    ),
    "Добавлены домены YouTube. Нажми «Применить список к роутеру», чтобы обновить маршрут.": (
        "YouTube domains added. Click Apply list to router to update routing.",
        "已添加 YouTube 域名。点击“将列表应用到路由器”更新路由。",
    ),
    "Роутер не применил список доменов.": (
        "The router did not apply the domain list.",
        "路由器未应用域名列表。",
    ),
    "Список проксируемых сайтов обновлён: {0} доменов.": (
        "Proxied domain list updated: {0} domains.",
        "代理域名列表已更新：{0} 个域名。",
    ),
    "Список применён: {0} доменов. DNS на роутере перезапущен.": (
        "Applied {0} domains. The router's DNS service restarted.",
        "已应用 {0} 个域名。路由器的 DNS 服务已重启。",
    ),
    "Не удалось обновить домены": (
        "Could not update domains",
        "无法更新域名",
    ),
    "Не удалось прочитать архив целиком (предел 160 МБ).": (
        "Could not read the whole archive (160 MB limit).",
        "无法读取完整归档文件（上限 160 MB）。",
    ),
    "Небезопасный путь в архиве.": (
        "Unsafe path in archive.",
        "归档文件包含不安全的路径。",
    ),
    "На роутере уже выполняется восстановление резервной копии.": (
        "A backup restore is already running on the router.", "路由器正在还原备份。"),
    "Перед восстановлением резервной копии отключи полный VPN.": (
        "Turn off Full VPN before restoring a backup.", "还原备份前请关闭全局 VPN。"),
    "Тип файла или каталога на роутере конфликтует с копией. Восстановление не началось.": (
        "A file or directory on the router conflicts with the backup. No files were restored.",
        "路由器上的文件或目录类型与备份冲突。本次未还原文件。"),
    "Не удалось подготовить файлы и сохранить текущие настройки роутера.": (
        "Could not stage the backup and save the current router files.", "无法准备备份并保存当前路由器文件。"),
    "Восстановление прервалось. Прежние файлы возвращены.": (
        "The restore was interrupted. The previous files were restored.", "还原中断。已恢复原有文件。"),
    "Файлы маршрутизации изменились. Проверь состояние и повтори восстановление.": (
        "The routing files changed. Check the router and retry the restore.", "路由文件已更改。请检查路由器状态并重试还原。"),
    "Файл {0} уже есть на роутере, но не прошёл проверку. Восстановление его не заменило.": (
        "File {0} already exists on the router and failed validation. It was left in place.", "路由器上的文件 {0} 未通过验证，已保留原文件。"),
    "Не удалось определить версию маршрутизации на роутере.": (
        "Could not identify the router's routing setup version.", "无法识别路由器上的路由配置版本。"),
    "Версия скриптов в комплекте не совпадает с установленной маршрутизацией.": (
        "The kit's scripts are incompatible with the installed routing setup.", "恢复套件中的脚本与已安装的路由配置不兼容。"),
    "Настройка firewall конфликтует с восстановлением. Проверь секцию flint_routing и неприменённые изменения.": (
        "Firewall settings conflict with the restore. Check the flint_routing section and pending changes.",
        "防火墙设置与还原操作冲突。请检查 flint_routing 配置节以及未应用的更改。"),
    "Файлы из комплекта восстановлены. Настройка служб не завершена: {0}": (
        "Files restored from the kit. Service setup did not finish: {0}", "已从套件还原文件。服务设置尚未完成：{0}"),
    "Не удалось вернуть часть прежних файлов. Копия осталась на роутере в {0}.": (
        "Some previous files could not be restored. Their backup remains on the router at {0}.",
        "部分原有文件无法恢复。其备份仍保存在路由器的 {0}。"),
    "Не удалось записать файлы резервной копии.": (
        "Could not write the backup files.", "无法写入备份文件。"),
    "Прежние настройки возвращены. Можно повторить установку.": (
        "Previous settings were restored. You can retry setup.", "已恢复之前的设置，可以重试安装。"),
    "Откат завершился не полностью. Копии сохранены на роутере в {0}.": (
        "Rollback was incomplete. Saved copies are on the router at {0}.", "回滚未完全完成。副本保存在路由器的 {0}。"),
    "Установленные пакеты оставлены для повторной настройки: {0}.": (
        "Installed packages were kept for retrying setup: {0}.", "以下已安装的软件包已保留，可用于重试设置：{0}。"),
    "Копия содержит неполный или слишком большой набор файлов.": (
        "The backup contains an incomplete or oversized set of files.", "备份中的文件不完整或过大。"),
    "Не удалось получить результат восстановления. Рабочий каталог роутера находится по пути {0}.": (
        "Could not confirm the restore outcome. Router working directory: {0}.", "无法确认还原结果。路由器工作目录：{0}。"),
    "В архиве отсутствуют настройки сети.": (
        "The archive does not contain network settings.",
        "归档文件缺少网络设置。",
    ),
    "Копия превышает предел 160 МБ.": (
        "The backup exceeds the 160 MB limit.",
        "备份超过 160 MB 的上限。",
    ),
    "Копия сохранена: ": (
        "Backup saved: ",
        "备份已保存：",
    ),
    "Слишком большой файл копии.": (
        "The backup file is too large.",
        "备份文件过大。",
    ),
    "Выбери копию .flintbackup, созданную этим приложением.": (
        "Select a .flintbackup file created by this app.",
        "请选择由本应用创建的 .flintbackup 文件。",
    ),
    "Нужен тот же Flint 2 с исходной прошивкой: ": (
        "Use the same Flint 2 with its original firmware: ",
        "请使用同一台 Flint 2 和原固件：",
    ),
    "Недостаточно места в ": (
        "Not enough space in ",
        "空间不足：",
    ),
    "Файлы восстановлены. Перезагрузи роутер и подключись по адресу и паролю из копии.": (
        "Files restored. Reboot the router and reconnect using the address and password from the backup.",
        "文件已恢复。请重启路由器，并使用备份中的地址和密码重新连接。",
    ),
    "\nПроверь отдельно пакеты (отсутствуют или другая версия): ": (
        "\nCheck these packages separately (missing or different version): ",
        "\n请单独检查以下软件包（缺失或版本不同）：",
    ),
    "Всё необходимое есть.": (
        "Everything required is installed.",
        "所需组件均已安装。",
    ),
    "Команда на роутере завершилась с кодом {0}.": (
        "The router command exited with code {0}.",
        "路由器命令退出，状态码为 {0}。",
    ),
    "Восстановление поддерживается на GL-MT6000 со штатной прошивкой GL.iNet.": (
        "Recovery supports the GL-MT6000 running stock GL.iNet firmware.",
        "恢复功能支持运行 GL.iNet 原厂固件的 GL-MT6000。",
    ),
    "автозапуск ": (
        "Autostart for ",
        "自动启动：",
    ),
    "dnsmasq с поддержкой ipset": (
        "dnsmasq with ipset support",
        "支持 ipset 的 dnsmasq",
    ),
    "набор адресов ai_proxy": (
        "ai_proxy address set",
        "ai_proxy 地址集合",
    ),
    "правило маршрутизации LAN": (
        "LAN routing rule",
        "LAN 路由规则",
    ),
    "маршрут Discord": (
        "Discord route",
        "Discord 路由",
    ),
    "подключение правил к firewall": (
        "firewall rule integration",
        "防火墙规则集成",
    ),
    "контроль redsocks": (
        "redsocks watchdog",
        "redsocks 看门狗",
    ),
    "порт основного прокси": (
        "main proxy port",
        "主代理端口",
    ),
    "порт redsocks": (
        "redsocks port",
        "redsocks 端口",
    ),
    "Неполный комплект восстановления.": (
        "Incomplete recovery kit.",
        "恢复包不完整。",
    ),
    "Комплект можно сохранить с работающего роутера. Требуется: ": (
        "Save the kit from a working router. Required: ",
        "请从工作正常的路由器保存恢复包。需要：",
    ),
    "Не удалось прочитать файлы маршрутизации.": (
        "Could not read the routing files.",
        "无法读取路由文件。",
    ),
    "Комплект восстановления сохранён на этом ПК.": (
        "Recovery kit saved on this PC.",
        "恢复包已保存到此电脑。",
    ),
    "На этом ПК нет комплекта для этого Flint 2 и версии прошивки.": (
        "There is no recovery kit on this PC for this Flint 2 and firmware version.",
        "此电脑中没有适用于该 Flint 2 和固件版本的恢复包。",
    ),
    "Недостаточно свободной памяти в /overlay.": (
        "Not enough free space in /overlay.",
        "/overlay 可用空间不足。",
    ),
    "После установки требуется проверить: ": (
        "Check after setup: ",
        "安装后请检查：",
    ),
    "Маршрутизация восстановлена. ": (
        "Routing restored. ",
        "路由已恢复。",
    ),
    "Не удалось запустить отдельный прокси на роутере. Проверь профиль и порт 19883.": (
        "Could not start a separate proxy on the router. Check the profile and port 19883.",
        "无法在路由器上启动独立代理。请检查配置和 19883 端口。",
    ),
    "Windows не удалось добавить значок в область уведомлений.": (
        "Windows could not add the notification area icon.",
        "Windows 无法添加通知区域图标。",
    ),
    "Открыть Flint Proxy Manager": (
        "Open Flint Proxy Manager",
        "打开 Flint Proxy Manager",
    ),
    "Выход": (
        "Exit",
        "退出",
    ),
    "Настройки": (
        "Settings",
        "设置",
    ),
    "Язык интерфейса": (
        "Interface language",
        "界面语言",
    ),
    "Сохранить": (
        "Save",
        "保存",
    ),
    "Язык изменится при следующем запуске программы.": (
        "The language will change next time you start the app.",
        "语言将在下次启动应用时更改。",
    ),
    "Выбор языка сохранён. Выйди из приложения через меню в трее и запусти его снова.": (
        "Language saved. Exit the app from the tray menu and open it again.",
        "语言已保存。请通过托盘菜单退出应用，然后重新打开。",
    ),
    "Не удалось сохранить язык: {0}": (
        "Could not save the language: {0}",
        "无法保存语言：{0}",
    ),
    "Требуются root и dnsmasq с ipset": (
        "Root and dnsmasq with ipset support are required.",
        "需要 root 权限和支持 ipset 的 dnsmasq。",
    ),
    "Экспорт туннеля для виртуальной машины…": ("Export VM tunnel…", "导出虚拟机隧道…"),
    "Туннель для виртуальной машины": ("Virtual machine tunnel", "虚拟机隧道"),
    "Выбранный сервер: {0}": ("Selected server: {0}", "所选服务器：{0}"),
    "Конфиг содержит пароль сервера. Храни его внутри своей виртуальной машины.": (
        "This config contains server credentials. Keep it private inside your VM.",
        "此配置包含服务器凭据。请将其保存在自己的虚拟机中。",
    ),
    "Гостевая система": ("Guest OS", "客户机系统"),
    "IP сервера Hysteria 2 (если указан домен)": ("Hysteria 2 server IP (required for a hostname)", "Hysteria 2 服务器 IP（使用域名时必填）"),
    "Укажи реальный IPv4 или IPv6 адрес именно этого сервера Hysteria 2.": (
        "Enter the actual IPv4 or IPv6 address of this Hysteria 2 server.",
        "请输入此 Hysteria 2 服务器的实际 IPv4 或 IPv6 地址。",
    ),
    "HTTP-прокси не поддерживает UDP. Выбери другой сервер для виртуальной машины.": (
        "HTTP proxies do not support UDP. Choose another server for the VM.",
        "HTTP 代理不支持 UDP。请为虚拟机选择其他服务器。",
    ),
    "Скопируй файл в виртуальную машину и запусти там от администратора или root: {0}": (
        "Copy the file into the VM and run this as administrator or root: {0}",
        "将文件复制到虚拟机，并以管理员或 root 身份运行：{0}",
    ),
    "Для Hysteria 2 укажи в гостевой системе публичный DNS, например 1.1.1.1.": (
        "For Hysteria 2, set a public DNS server such as 1.1.1.1 in the guest.",
        "使用 Hysteria 2 时，请在客户机中设置公共 DNS，例如 1.1.1.1。",
    ),
    "Проверить скорость постоянного сервера": ("Test pinned server speed", "测试固定服务器速度"),
    "Связь с постоянным сервером потеряна. Закрепи сервер снова.": (
        "The pinned server disconnected. Pin the server again.",
        "固定服务器连接已断开。请重新固定服务器。",
    ),
    "Скачиваю тестовые данные по очереди с ПК и Flint 2…": (
        "Downloading test data from the PC and then from Flint 2…",
        "正在从电脑和 Flint 2 依次下载测试数据…",
    ),
    "С ПК через SSH": ("PC through SSH", "电脑通过 SSH"),
    "С Flint 2 без пересылки через SSH": ("Flint 2 without SSH forwarding", "Flint 2 不经 SSH 转发"),
    "{0:.1f} Мбит/с, первый байт через {1:.0f} мс": ("{0:.1f} Mbps, first byte in {1:.0f} ms", "{0:.1f} Mbps，首字节耗时 {1:.0f} 毫秒"),
    " (неполная загрузка)": (" (partial download)", "（下载未完成）"),
    "Сервис замера не вернул данные.": ("The speed test returned no data.", "测速服务未返回数据。"),
    "Не удалось скачать данные через прокси (код curl: {0}).": (
        "Could not download data through the proxy (curl code: {0}).",
        "无法通过代理下载数据（curl 错误码：{0}）。",
    ),
    'Полный VPN…': ('Full VPN…', '全局 VPN…'),
    'Полный VPN для Flint 2': ('Full VPN for Flint 2', 'Flint 2 全局 VPN'),
    'Напрямую, в обход полного VPN': ('Direct access outside Full VPN', '绕过全局 VPN 直接访问'),
    'Домены или зоны через пробел или запятую, например .ru. Применяется при включении VPN.': ('Enter domains or suffixes, such as .ru, separated by spaces or commas. Applied when you start the VPN.', '输入域名或后缀，例如 .ru，用空格或逗号分隔。在启动 VPN 时应用。'),
    'Недопустимое исключение VPN: {0}. Введи домен или зону, например .ru.': ('Invalid VPN exception: {0}. Enter a domain or suffix such as .ru.', '无效的 VPN 例外：{0}。请输入域名或后缀，例如 .ru。'),
    'Можно указать до 128 исключений VPN.': ('You can enter up to 128 VPN exceptions.', '最多可输入 128 个 VPN 例外。'),
    'Не удалось настроить исключения полного VPN. Проверь поддержку dnsmasq и ipset на роутере.': ('Could not configure Full VPN exceptions. Check dnsmasq and ipset support on the router.', '无法配置全局 VPN 例外。请检查路由器是否支持 dnsmasq 和 ipset。'),
    'Полный VPN включён. Прямой выход разрешён для заданных исключений.': ('Full VPN is on. Configured exceptions can connect directly.', '全局 VPN 已开启。已设置的例外可以直接连接。'),
    'Контрольный запрос через туннель не прошёл. Прямой выход доступен только для заданных исключений.': ('The tunnel test failed. Only configured exceptions can connect directly.', '隧道检测失败。只有已设置的例外可以直接连接。'),
    'Включить из файла…': ('Enable from file…', '从文件启用…'),
    'Вернуть прежний режим': ('Restore previous routing', '恢复原路由'),
    'Полный VPN выключен.': ('Full VPN is off.', '全局 VPN 已关闭。'),
    'Полный VPN ждёт подтверждения. Без подтверждения роутер сам вернёт прежний режим.': ('Full VPN is waiting for confirmation. The router will roll back automatically if you do not confirm.', '全局 VPN 正在等待确认。如果未确认，路由器将自动恢复原设置。'),
    'Полный VPN включён. При обрыве VPN прямой выход клиентов заблокирован.': ('Full VPN is on. Direct internet access is blocked if the VPN disconnects.', '全局 VPN 已开启。VPN 断开时，客户端无法直接访问互联网。'),
    'Часть правил полного VPN недоступна. Сделай откат и включи режим заново.': ('Some full VPN rules are missing. Restore previous routing and enable the mode again.', '部分全局 VPN 规则丢失。请先恢复原路由，再重新启用。'),
    'Включение не завершилось. Сделай откат.': ('Setup did not finish. Restore previous routing.', '配置未完成。请恢复原路由。'),
    'Состояние полного VPN неизвестно.': ('Full VPN status is unknown.', '全局 VPN 状态未知。'),
    'WireGuard для основной, гостевой и IoT-сетей. Нужен файл .conf от VPN-провайдера. IPv4 и DNS идут через туннель, внешний IPv6 блокируется. Режим действует до отката или перезагрузки роутера.': ('WireGuard for the main, guest and IoT networks. A .conf profile from your VPN provider is required. IPv4 and DNS use the tunnel. Internet IPv6 is blocked. The mode lasts until you roll back or reboot the router.', '主网络、访客网络和 IoT 网络使用 WireGuard。需要 VPN 提供商的 .conf 配置。IPv4 和 DNS 经过隧道，公网 IPv6 被阻止。恢复原路由或重启路由器后失效。'),
    'Включить полный VPN для всех локальных сетей? Если не подтвердить подключение в течение 90 секунд, роутер вернёт прежнюю маршрутизацию.': ('Enable full VPN for all local networks? The router will restore previous routing unless you confirm within 90 seconds.', '要为所有本地网络启用全局 VPN 吗？如果未在 90 秒内确认，路由器将恢复原路由。'),
    'ПК вышел в интернет через WireGuard. Оставить полный VPN включённым?': ('The PC reached the internet through WireGuard. Keep full VPN on?', '电脑已通过 WireGuard 访问互联网。保留全局 VPN 吗？'),
    'Не удалось подтвердить выход с ПК через VPN.': ('Could not confirm VPN internet access from this PC.', '无法确认此电脑通过 VPN 上网。'),
    'Нужен профиль WireGuard с одним сервером, IPv4-адресом и AllowedIPs = 0.0.0.0/0.': ('Use a WireGuard profile with one peer, an IPv4 address and AllowedIPs = 0.0.0.0/0.', '请使用包含一个对端、IPv4 地址和 AllowedIPs = 0.0.0.0/0 的 WireGuard 配置。'),
    'Профиль содержит неподдерживаемые параметры. Импортируй стандартный .conf от VPN-провайдера.': ('The profile contains unsupported settings. Import a standard .conf from your VPN provider.', '配置包含不支持的设置。请导入 VPN 提供商的标准 .conf 文件。'),
    'Роутер не прошёл проверку совместимости. Проверь прошивку Flint 2 и отключи аппаратное ускорение.': ('Router compatibility check failed. Check the Flint 2 firmware and turn off network acceleration.', '路由器兼容性检查失败。请检查 Flint 2 固件并关闭网络加速。'),
    'WireGuard не смог открыть контрольный HTTPS-сайт. Прежняя маршрутизация сохранена.': ('WireGuard could not reach the HTTPS test site. Previous routing was kept.', 'WireGuard 无法连接 HTTPS 测试站点。原路由已保留。'),
    'Полный VPN уже запущен или переключается. Проверь состояние и при необходимости сделай откат.': ('Full VPN is running or changing. Check its status and roll back if needed.', '全局 VPN 已运行或正在切换。请检查状态，必要时恢复原路由。'),
    'Не удалось подтвердить режим. Проверь состояние и при необходимости сделай откат.': ('Could not confirm full VPN. Check its status and roll back if needed.', '无法确认全局 VPN。请检查状态，必要时恢复原路由。'),
    'Не удалось выполнить операцию с полным VPN. Проверь состояние или сделай откат.': ('The full VPN operation failed. Check its status or restore previous routing.', '全局 VPN 操作失败。请检查状态或恢复原路由。'),
    'Из файла WireGuard…': ('From WireGuard file…', '从 WireGuard 文件…'),
    'Через выбранный сервер': ('Use selected server', '使用选中的服务器'),
    "Выбрать сервер автоматически": ("Select a server automatically", "自动选择服务器"),
    "Отменить поиск": ("Cancel search", "取消搜索"),
    "Обновить подписки, выбрать доступный сервер и включить полный VPN? Если не подтвердить подключение в течение 90 секунд, роутер вернёт прежнюю маршрутизацию.": (
        "Refresh subscriptions, select a reachable server, and enable Full VPN? The router will restore previous routing unless you confirm within 90 seconds.",
        "要更新订阅、选择可用服务器并启用全局 VPN 吗？如果未在 90 秒内确认，路由器将恢复原路由。"),
    "Добавь подписку или загрузи профиль для полного VPN.": (
        "Add a subscription or load a profile that supports Full VPN.", "请添加订阅或加载支持全局 VPN 的配置。"),
    "Нет доступных серверов для полного VPN.": (
        "No reachable servers for Full VPN.", "没有可用于全局 VPN 的服务器。"),
    "Поиск сервера отменён.": ("Server search canceled.", "已取消服务器搜索。"),
    "Запускаю полный VPN через {0}…": ("Starting Full VPN through {0}…", "正在通过 {0} 启动全局 VPN…"),
    "Автовыбор полного VPN: {0}": ("Full VPN selected {0}.", "全局 VPN 已选择 {0}。"),
    "Ни один из проверенных серверов не запустил полный VPN. Прежняя маршрутизация сохранена.": (
        "None of the tested servers could start Full VPN. Previous routing is intact.",
        "所有尝试的服务器均未能启动全局 VPN。已保留原路由。"),
    'Для основной, гостевой и IoT-сетей. Импортируй WireGuard .conf или используй сервер, выбранный во вкладке «Серверы». IPv4 и DNS идут через туннель, внешний IPv6 блокируется. Режим действует до отката или перезагрузки роутера.': ('Covers the main, guest and IoT networks. Import a WireGuard .conf or use the selected server from the Servers tab. IPv4 and DNS use the tunnel. Internet IPv6 is blocked. The mode lasts until you roll back or reboot the router.', '涵盖主网络、访客网络和 IoT 网络。可导入 WireGuard .conf，或使用在“服务器”标签页中选中的服务器。IPv4 和 DNS 经过隧道，公网 IPv6 被阻止。恢复原路由或重启后失效。'),
    'Hysteria 2 и Xray передают TCP и UDP, если их поддерживает сервер. Для остальных протоколов IP используй WireGuard.': ('Hysteria 2 and Xray carry TCP and UDP where supported by the server. Use WireGuard for other IP protocols.', 'Hysteria 2 和 Xray 转发服务器支持的 TCP 和 UDP。其他 IP 协议请使用 WireGuard。'),
    'Включить полный VPN для всех локальных сетей через {0}? Если не подтвердить подключение в течение 90 секунд, роутер вернёт прежнюю маршрутизацию.': ('Enable full VPN for all local networks through {0}? The router will restore previous routing unless you confirm within 90 seconds.', '要让所有本地网络通过 {0} 使用全局 VPN 吗？如果未在 90 秒内确认，路由器将恢复原路由。'),
    'ПК вышел в интернет через выбранный туннель. Оставить полный VPN включённым?': ('The PC reached the internet through the selected tunnel. Keep full VPN on?', '电脑已通过所选隧道访问互联网。保留全局 VPN 吗？'),
    'Для полного VPN выбери Hysteria 2, VLESS, VMess, Trojan или Shadowsocks.': ('Select a Hysteria 2, VLESS, VMess, Trojan or Shadowsocks server for full VPN.', '请选择 Hysteria 2、VLESS、VMess、Trojan 或 Shadowsocks 服务器。'),
    'Туннель не открыл контрольный HTTPS-сайт. Прежняя маршрутизация сохранена.': ('The tunnel could not reach the HTTPS test site. Previous routing was kept.', '隧道无法连接 HTTPS 测试站点。原路由已保留。'),
    'Не удалось запустить TUN-клиент. Проверь профиль и версию клиента на роутере.': ('The TUN client did not start. Check the profile and client version on the router.', '无法启动 TUN 客户端。请检查配置和路由器上的客户端版本。'),
    "Обнаружен конфликт с WireGuard на роутере. Проверь другие VPN-клиенты и маршруты по умолчанию.": (
        "A router WireGuard configuration conflicts with Full VPN. Check other VPN clients and default routes.",
        "路由器上的 WireGuard 配置与全局 VPN 冲突。请检查其他 VPN 客户端和默认路由。",
    ),
    'Подключение': ('Connection', '连接'),
    'Состояние Flint 2': ('Flint 2 status', 'Flint 2 状态'),
    'Режим маршрутизации': ('Routing mode', '路由模式'),
    'DNS на роутере': ('Router DNS', '路由器 DNS'),
    'Проверка с этого ПК': ('Check from this PC', '从本机检测'),
    'Внешний IPv4': ('Public IPv4', '公网 IPv4'),
    'Внешний IPv6': ('Public IPv6', '公网 IPv6'),
    'Ответ на запрос DNS': ('DNS query response', 'DNS 查询响应'),
    'Проверка отправит запросы Cloudflare. Результат относится к этому ПК и контрольным адресам.': ('The check contacts Cloudflare. Results apply to this PC and the test addresses.', '检测会访问 Cloudflare。结果仅适用于本机和检测地址。'),
    'Проверить интернет и DNS': ('Check internet and DNS', '检测网络与 DNS'),
    'Проверяю подключение…': ('Checking connection…', '正在检测连接…'),
    'Не удалось прочитать состояние роутера.': ('Could not read the router status.', '无法读取路由器状态。'),
    'Проверка не завершилась. Переподключись к роутеру.': ('The check did not finish. Reconnect to the router.', '检测未完成。请重新连接路由器。'),
    'Полный VPN ждёт подтверждения': ('Full VPN awaiting confirmation', '全局 VPN 等待确认'),
    'Полный VPN включён': ('Full VPN on', '全局 VPN 已开启'),
    'Полный VPN: часть правил недоступна. Проверь режим или верни прежнюю маршрутизацию.': ('Full VPN: some rules are unavailable. Check the mode or restore previous routing.', '全局 VPN 的部分规则不可用。请检查模式或恢复原路由。'),
    'Полный VPN: включение не завершилось': ('Full VPN: setup incomplete', '全局 VPN 配置未完成'),
    'Выборочная маршрутизация': ('Selective routing', '按规则分流'),
    'Полный VPN выключен': ('Full VPN off', '全局 VPN 已关闭'),
    'DNS клиентов направляется в туннель': ('Client DNS is routed into the tunnel', '客户端 DNS 被转发到隧道'),
    'порт отвечает': ('port listening', '端口正在监听'),
    'порт не слушает': ('port not listening', '端口未监听'),
    'Настроен DNS over HTTPS': ('DNS over HTTPS configured', '已配置 DNS over HTTPS'),
    'DNS over HTTPS не подтверждён': ('DNS over HTTPS not confirmed', '未确认使用 DNS over HTTPS'),
    'Нет ответа от контрольного адреса': ('No response from test address', '检测地址无响应'),
    'Flint 2 вернул DNS-ответ': ('Flint 2 returned a DNS answer', 'Flint 2 返回了 DNS 响应'),
    'Flint 2 не вернул DNS-ответ': ('Flint 2 did not return a DNS answer', 'Flint 2 未返回 DNS 响应'),
    'Контрольный запрос не прошёл. Если туннель недоступен, прямой выход клиентов заблокирован.': ('The test request failed. Direct client internet access is blocked if the tunnel is unavailable.', '检测请求失败。隧道不可用时，客户端无法直接访问互联网。'),
    'Выход через туннель не подтверждён. Проверь маршрут и IPv6.': ('Tunnel internet access was not confirmed. Check routing and IPv6.', '未确认通过隧道上网。请检查路由和 IPv6。'),
    'IPv4 совпал с адресом туннеля при включении. Успешный DNS-ответ не подтверждает путь запроса.': ("IPv4 matches the tunnel's public IP at activation. A DNS answer does not verify the query path.", 'IPv4 与启用时的隧道公网 IP 一致。收到 DNS 响应无法确认查询路径。'),
    'Показан IP контрольного запроса. Для других сайтов маршрут может отличаться.': ('This is the IP of the test request. Other sites may use a different route.', '显示的是检测请求的 IP。访问其他网站时可能走不同的路由。'),
    'Последняя проверка: {0}': ('Last checked: {0}', '上次检测：{0}'),
    'Журнал событий': ('Event log', '事件日志'),
    'Время': ('Time', '时间'),
    'Событие': ('Event', '事件'),
    'Локальный журнал недоступен. Новые события могут не сохраниться.': ('The local log is unavailable. New events may not be saved.', '本地日志不可用。新事件可能无法保存。'),
    'Событий пока нет.': ('No events yet.', '暂无事件。'),
    'Последние 300 событий. Ссылки, имена профилей, пароли и ключи не записываются.': ('Latest 300 events. Links, profile names, passwords and keys are omitted.', '保留最近 300 条事件。不会记录链接、配置名称、密码或密钥。'),
    'Полный VPN запущен. Ожидается подтверждение.': ('Full VPN started. Awaiting confirmation.', '全局 VPN 已启动，等待确认。'),
    'Полный VPN подтверждён.': ('Full VPN confirmed.', '全局 VPN 已确认。'),
    'Не удалось включить или подтвердить полный VPN.': ('Could not enable or confirm full VPN.', '无法启用或确认全局 VPN。'),
    'Запрошен ручной откат полного VPN.': ('Manual full VPN rollback requested.', '已请求手动恢复全局 VPN 之前的路由。'),
    'Запрошен откат после неудачной проверки VPN.': ('Rollback requested after a failed VPN check.', 'VPN 检测失败，已请求恢复原路由。'),
    'Роутер запустил откат по таймеру.': ('The router ran its timed rollback.', '路由器已执行定时回退。'),
    'Откат проверен: прежняя маршрутизация и контрольные запросы восстановились.': ('Rollback verified: previous routing and test connectivity are restored.', '回退已验证：原路由和检测连接已恢复。'),
    'Полный VPN снят. Восстановление связи подтверждено не полностью.': ('Full VPN was removed. Connectivity restoration was only partially verified.', '全局 VPN 已移除，但未能完全验证连接已恢复。'),
    'Не удалось подтвердить, что правила полного VPN сняты.': ('Could not verify removal of full VPN rules.', '无法确认全局 VPN 规则已移除。'),
    'Прокси переключён вручную.': ('Proxy switched manually.', '已手动切换代理。'),
    'Автовыбор переключил прокси на сервер с меньшей задержкой.': ('Auto Select switched the proxy to a lower-latency server.', '自动选择已将代理切换到延迟更低的服务器。'),
    'Восстановлен профиль Hysteria 2 на роутере.': ("The router's Hysteria 2 profile was restored.", '已恢复路由器上的 Hysteria 2 配置。'),
    'Обновлён прокси Discord.': ('Discord proxy updated.', 'Discord 代理已更新。'),
    'Не удалось переключить прокси.': ('Could not switch the proxy.', '无法切换代理。'),
    'Оставить VPN включённым': ('Keep VPN enabled', '保持 VPN 开启'),
    'До автоотката: {0} сек.': ('Automatic rollback in {0} sec.', '{0} 秒后自动回退。'),
    'Время вышло. Проверяю автоматический откат…': ('Time is up. Checking automatic rollback…', '时间已到，正在检查自动回退…'),
    'Роутер ещё не подтвердил завершение отката. Нажми «Проверить».': ('The router has not confirmed rollback yet. Click Check.', '路由器尚未确认回退完成。请点击“检查”。'),
    'совпал с IP туннеля': ('matches tunnel IP', '与隧道 IP 一致'),
    'туннель не подтверждён': ('tunnel not confirmed', '未确认隧道'),
    'обнаружен выход IPv6': ('IPv6 access detected', '检测到 IPv6 访问'),
    'ответа нет': ('no response', '无响应'),
    'доступен': ('reachable', '可访问'),
    'есть ответ': ('answered', '有响应'),
    'IPv4: {0}   ·   IPv6: {1}   ·   DNS: {2}': ('IPv4: {0}   ·   IPv6: {1}   ·   DNS: {2}', 'IPv4：{0}   ·   IPv6：{1}   ·   DNS：{2}'),
    'DNS проверен запросом к Flint 2. Отсутствие ответа IPv6 относится к контрольному адресу.': ('DNS was checked by querying Flint 2. The IPv6 result applies to the test address.', 'DNS 通过查询 Flint 2 检测。IPv6 结果仅适用于检测地址。'),
    'Проверка VPN не пройдена. Возвращаю прежний режим…': ('VPN check failed. Restoring previous routing…', 'VPN 检测失败，正在恢复原路由…'),
    "Добавить зону .jp": ("Add .jp zone", "添加 .jp 域名后缀"),
    "Зона .jp уже добавлена.": ("The .jp zone is already in the list.", ".jp 域名后缀已在列表中。"),
    "Зона .jp добавлена. Нажми «Применить список к роутеру».": (
        "Added the .jp zone. Click Apply list to router.",
        "已添加 .jp 域名后缀。请点击“将列表应用到路由器”。",
    ),
    'По задержке': ('By latency', '按延迟'),
    'По качеству связи': ('By connection quality', '按连接质量'),
    'Режим качества проверяет скорость и сбои. До 10 МБ тестовых загрузок за цикл.': ('Quality mode checks speed and failures. Up to 10 MB of test downloads per round.', '质量模式检测速度和故障，每轮最多下载 10 MB 测试数据。'),
    'Проверяю загрузку {0}/{1}…': ('Checking download {0}/{1}…', '正在检测下载 {0}/{1}…'),
    'Замер качества не удался. Текущий сервер сохранён.': ('Quality check failed. The current server was kept.', '质量检测失败，已保留当前服务器。'),
    '{0} Жду повторного замера ({1}/{2}).': ('{0} Waiting for a repeat check ({1}/{2}).', '{0} 等待复测（{1}/{2}）。'),
    'Переключено по качеству: {0}': ('Switched by connection quality: {0}', '已按连接质量切换：{0}'),
    '{0}: {1:.1f} Мбит/с, {2:.0f} мс, сбоев {3}/{4}.': ('{0}: {1:.1f} Mbps, {2:.0f} ms, {3}/{4} failed checks.', '{0}：{1:.1f} Mbps，{2:.0f} 毫秒，{3}/{4} 次检测失败。'),
    'Не удалось продолжить замеры или переключить сервер.': ('Could not continue measuring or switch servers.', '无法继续检测或切换服务器。'),
    'Автовыбор подтвердил преимущество нового сервера по качеству связи.': ('Auto Select confirmed better connection quality before switching servers.', '自动选择确认连接质量更好后切换了服务器。'),
    'Автовыбор переключил сервер после сбоя загрузки и повторного замера.': ('Auto Select switched servers after a download failure and a repeat check.', '自动选择在下载失败并复测后切换了服务器。'),
    "Показать вывод": ("Show output", "显示输出"),
    "Скрыть вывод": ("Hide output", "隐藏输出"),
    "Аппаратный регион: CN. Если в панели GL.iNet нет VPN, проверь раздел о китайской версии в README.": (
        "Hardware region: CN. If the GL.iNet VPN menu is missing, see the CN edition section in the README.",
        "硬件地区：CN。如果 GL.iNet 管理面板没有 VPN 菜单，请参阅 README 中的中国版说明。",
    ),
    'Сменить регион CN → US…': ('Change region CN → US…', '将地区从 CN 改为 US…'),
    'Аппаратный регион: CN': ('Hardware region: CN', '硬件地区：CN'),
    'Смена аппаратного региона': ('Change hardware region', '更改硬件地区'),
    'Смена региона доступна только для Flint 2 с заводской разметкой, если аппаратный регион и регион прошивки — CN.': ('Region change requires a Flint 2 with the factory layout and both firmware and hardware set to CN.', '仅支持使用原厂分区布局且固件地区与硬件地区均为 CN 的 Flint 2。'),
    'Не удалось получить полную копию заводского раздела.': ('Could not read the entire factory partition.', '无法读取完整的出厂分区。'),
    'Не удалось подтвердить запись US. Не повторяй операцию до проверки раздела.': ('Could not verify the US write. Check the partition before retrying.', '无法验证 US 写入结果。请先检查分区，再尝试重试。'),
    'Проверка раздела перед записью не прошла. Регион не изменён.': ('The pre-write partition check failed. The region was not changed.', '写入前分区检查失败。地区未更改。'),
    'US записан. Перезагрузи Flint 2 вручную.': ('US was written. Reboot Flint 2 manually.', '已写入 US。请手动重启 Flint 2。'),
    'Сохранить копию заводского раздела': ('Save factory partition backup', '保存出厂分区备份'),
    'Сохраняю копию заводского раздела…': ('Saving the factory partition backup…', '正在保存出厂分区备份…'),
    'Роутер перезагружается…': ('The router is rebooting…', '路由器正在重启…'),
    'Регион US записан. После перезагрузки подключись к Flint 2 снова.': ('The US region was written. Connect to Flint 2 again after it reboots.', '已写入 US 地区。重启后请重新连接 Flint 2。'),
    'Перед сменой региона отключи полный VPN.': ('Turn off full VPN before changing the region.', '更改地区前请关闭全局 VPN。'),
    'Копия сохранена: {0}\n\nЗаписать US в заводской раздел и перезагрузить роутер? Подключённые устройства временно потеряют сеть.': ('Backup saved: {0}\n\nWrite US to the factory partition and reboot? Connected devices will temporarily lose connectivity.', '备份已保存：{0}\n\n要将 US 写入出厂分区并重启吗？已连接设备将暂时断网。'),
    'Меняю регион на US…': ('Changing region to US…', '正在将地区改为 US…'),
    "Регион прошивки: {0}": ("Firmware region: {0}", "固件地区：{0}"),
    "Заводской: {0}": ("Factory: {0}", "出厂地区：{0}"),
    "Wi-Fi: {0}": ("Wi-Fi: {0}", "Wi-Fi：{0}"),
    'Открыть программу (.exe)…': ('Open program (.exe)…', '打开程序（.exe）…'),
    'Нужен Proxifier для Windows. Сохрани профиль, загрузи его в Proxifier через File → Load Profile и полностью закрой выбранную программу, если она уже работает. Правило направляет TCP выбранного файла через постоянный сервер. UDP и другие .exe этим правилом не покрываются.': ('Proxifier for Windows is required. Save the profile, load it in Proxifier via File → Load Profile, and exit the selected program if it is already running. The rule sends TCP from this executable through the pinned server. UDP and other executables are outside this rule.', '需要 Windows 版 Proxifier。保存配置文件，然后在 Proxifier 中通过 File → Load Profile 加载。如果所选程序正在运行，请先彻底退出。此规则会将该程序的 TCP 流量转发到固定服务器，不涵盖 UDP 或其他 .exe。'),
    'Выбери .exe, путь к которому не содержит точки с запятой.': ('Select an .exe whose path does not contain a semicolon.', '请选择路径不含分号的 .exe。'),
    'Профиль сохранён: {0}': ('Profile saved: {0}', '配置文件已保存：{0}'),
    'Сохранить профиль Proxifier…': ('Save Proxifier profile…', '保存 Proxifier 配置…'),
    'Профиль загружен, Proxifier запущен': ('Profile loaded and Proxifier running', '配置已加载，Proxifier 正在运行'),
    'Запустить программу': ('Launch program', '启动程序'),
    'Эта программа требует прав администратора. Убедись, что Proxifier перехватывает процессы с повышенными правами, и подтверди запуск через окно Windows (UAC). Продолжить?': ('This program needs administrator privileges. Make sure Proxifier handles elevated processes, then approve the Windows UAC prompt. Continue?', '此程序需要管理员权限。请确保 Proxifier 可以代理提升权限的进程，然后确认 Windows UAC 提示。是否继续？'),
    'Загрузить профиль в Proxifier…': ('Load profile in Proxifier…', '在 Proxifier 中加载配置…'),
    'Proxifier не найден. Установи его из локального комплекта.': ('Proxifier was not found. Install it from the local bundle.', '未找到 Proxifier。请从本地安装包安装。'),
    'Загрузить профиль Flint в Proxifier? Он заменит активный профиль Proxifier. При необходимости сохрани прежний профиль перед переключением.': ('Load the Flint profile in Proxifier? It will replace the active profile. Save your existing profile first if needed.', '要在 Proxifier 中加载 Flint 配置吗？这会替换当前配置。如有需要，请先保存原有配置。'),
    'Отключить через (мин., 0 — без таймера)': ('Disconnect after (min, 0 = no timer)', '断开时间（分钟，0 表示关闭计时）'),
    'Применить таймер': ('Apply timer', '应用计时器'),
    'Укажи от 0 до 10 080 минут.': ('Enter 0 to 10,080 minutes.', '请输入 0 到 10,080 分钟。'),
    'Открытых TCP-соединений: {0}': ('Open TCP connections: {0}', '打开的 TCP 连接：{0}'),
    'Таймер выключен': ('Timer off', '计时器关闭'),
    'Отключение через {0}': ('Disconnects in {0}', '{0} 后断开'),
    'Постоянный сервер отключён по таймеру.': ('The pinned server disconnected when its timer expired.', '固定服务器已按计时器断开。'),
}
