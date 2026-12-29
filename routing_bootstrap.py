"""Prepare pinned upstream router clients on the PC for first-time setup."""

import hashlib
import io
import json
import os
from pathlib import Path
import tarfile
import tempfile
from urllib.request import urlopen
import zipfile

from localization import tr
import routing_recovery

CLIENTS = {
    "xray": (
        "https://github.com/XTLS/Xray-core/releases/download/v26.10.31/Xray-linux-arm64-v8a.zip",
        "1811c8f1da0c3b6dc707ebaf1c8390e987ba39859a8f0a7aadd8526157f2ec8d",
        15175093,
    ),
    "hysteria": (
        "https://github.com/HyNetworks/hysteria/releases/download/app/v2.12.3/hysteria-linux-arm64",
        "c8dc653c3ba0a28d29a26b8fa52d2086f27c0927afddce95c09965e7174e78b0",
        21299362,
    ),
}
PACKAGE_ROOT = "https://fw.gl-inet.com/releases/mt798x/packages-4.5/aarch64_cortex-a53/packages"
PACKAGES = {
    "libevent2-core7": ("2.1.12-1", "d265fccfbfcb1be7e46cd0ac11bd48153c85acba5ebdca6df95cc84f9cdc3f52"),
    "redsocks": ("0.5-1", "06298a7f69c3204d87edc42e4042b9f150105b3c9b04f743ab17c1deeb17c171"),
    "libmnl0": ("1.0.4-2", "2ea25d6e42f33da31363582a24e3615cb2268d433b3308c731d359b79016be8f"),
    "libipset13": ("7.6-1", "6f8c2f97cc245d4ad109b81d8b05396d4d021578d0eb8b06ca5142ff47593243"),
    "ipset": ("7.6-1", "7252c26ffc4937a1a9bc9a4dfb136e4700677859937af1af8abe54e90ff4b9e6"),
}
SCRIPT_DIR = Path(__file__).parent
PLATFORM_CHECK = """set -eu
[ "$(id -u)" = 0 ]
[ "$(cat /tmp/sysinfo/board_name)" = glinet,gl-mt6000 ]
case "$(cat /etc/glversion):$(uname -m)" in 4.9.*:aarch64) ;; *) exit 1 ;; esac
[ "$(uci -q get network.lan.device)" = br-lan ]
"""
ERRORS = {
    "BUSY": "На роутере уже выполняется настройка. Дождись её завершения.",
    "PLATFORM": "Для первичной установки нужен root на Flint 2 с GL.iNet 4.9.x.",
    "VPN_ACTIVE": "Перед настройкой маршрутизации отключи полный VPN.",
    "DNS_SUPPORT": "Для настройки требуется заводской dnsmasq с поддержкой ipset.",
    "EXISTING": "Обнаружена прежняя настройка маршрутизации. Для неё используй восстановление из комплекта.",
    "PROFILE_MISSING": "Отсутствует конфигурация активного VPN. Восстанови её из комплекта.",
    "PENDING_UCI": "На роутере есть неприменённые настройки. Примени их перед установкой.",
    "PORTS": "Один из портов прокси на роутере уже занят.",
    "TRANSFER": "Роутер не смог проверить файлы настройки.",
    "PACKAGES": "Не удалось установить штатные пакеты redsocks и ipset.",
    "SPACE": "Недостаточно свободной памяти в /overlay.",
    "CLIENTS": "Не удалось проверить конфигурации Xray и Discord Voice.",
    "ACCEL": "Не удалось отключить ускорение, несовместимое с правилами маршрутизации.",
    "RULES": "Роутер не смог применить правила маршрутизации.",
    "RULES_ROLLBACK": "Не удалось вернуть предыдущий скрипт маршрутизации. Копия осталась на роутере.",
    "FIREWALL_ROLLBACK": "Не удалось вернуть прежние правила межсетевого экрана. Копия осталась на роутере.",
    "DNS_APPLY": "Не удалось применить настройки DNS.",
}


def _service(command, profile_check=""):
    return f"""#!/bin/sh /etc/rc.common
START=98
USE_PROCD=1
start_service() {{
    {profile_check}
    procd_open_instance
    procd_set_param command {command}
    procd_set_param respawn
    procd_close_instance
}}
"""


def payload(domains, packages, setup_script, *, clients=None):
    xray = {
        "log": {"loglevel": "warning"},
        "inbounds": [{"listen": "127.0.0.1", "port": 10808, "protocol": "socks",
                      "settings": {"auth": "noauth", "udp": True}}],
        "outbounds": [{"tag": "fpm-inactive", "protocol": "blackhole"}],
    }
    discord = {
        "log": {"loglevel": "warning"},
        "inbounds": [{"listen": "127.0.0.1", "port": 10054, "protocol": "dokodemo-door",
                      "settings": {"network": "udp", "followRedirect": True},
                      "streamSettings": {"sockopt": {"tproxy": "tproxy"}}}],
        "outbounds": [{"tag": "bootstrap-discord", "protocol": "socks",
                       "settings": {"servers": [{"address": "127.0.0.1", "port": 10808}]}}],
    }
    files = {
        "etc/init.d/xray-manual": _service("/usr/bin/xray run -c /etc/xray_manual/config.json",
                                           'grep -qF \'"tag": "fpm-inactive"\' /etc/xray_manual/config.json && return 0'),
        "etc/init.d/hysteria-manual": _service("/usr/bin/hysteria client -c /etc/hysteria/config.yaml",
                                               "grep -q '^server: NULL$' /etc/hysteria/config.yaml && return 0"),
        "etc/init.d/xray-discord": _service("/usr/bin/xray run -c /etc/xray_discord/config.json",
                                            '[ "$(cat /opt/proxy-rules/current_engine)" != off ] || return 0'),
        "etc/init.d/proxy-rules": "#!/bin/sh /etc/rc.common\nSTART=99\nstart() { /bin/sh /opt/proxy-rules/apply.sh; }\n",
        "etc/xray_manual/config.json": json.dumps(xray, indent=2) + "\n",
        "etc/xray_discord/config.json": json.dumps(discord, indent=2) + "\n",
        "etc/hysteria/config.yaml": "server: NULL\nsocks5:\n  listen: 127.0.0.1:10810\nudpTProxy:\n  listen: 127.0.0.1:10811\n",
        "opt/proxy-rules/current_engine": "off\n",
        "opt/proxy-rules/fpm-bootstrap": "2\n",
        "opt/proxy-rules/apply.sh": (SCRIPT_DIR / "routing_bootstrap_rules.sh").read_text(encoding="utf-8"),
        "opt/proxy-rules/switch-proxy.sh": (SCRIPT_DIR / "routing_bootstrap_switch.sh").read_text(encoding="utf-8"),
        "opt/proxy-rules/watchdog.sh": """#!/bin/sh
engine=$(cat /opt/proxy-rules/current_engine)
case "$engine" in
    hysteria) voice_port=10811 ;;
    xray) voice_port=10054 ;;
    *) exit 0 ;;
esac
if ! grep -q '"tag": "bootstrap-discord"' /etc/xray_discord/config.json &&
    netstat -lnu | grep -q ':10054 '; then voice_port=10054; fi
netstat -lnt | grep -q ':12345 ' || /etc/init.d/redsocks restart
if ! iptables -w -t nat -C PREROUTING -i br-lan -p tcp -j FPM_SELECT_TCP 2>/dev/null ||
    { netstat -lnu | grep -q ":$voice_port " &&
      ! iptables -w -t mangle -C PREROUTING -i br-lan -p udp -j DISCORD_TPROXY 2>/dev/null; }; then
    /bin/sh /opt/proxy-rules/apply.sh
fi
""",
    }
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w") as archive:
        contents = {f"files/{name}": text.encode("utf-8") for name, text in files.items()}
        contents.update({f"packages/{name}.ipk": blob for name, blob in packages.items()})
        contents.update({f"clients/{name}": blob for name, blob in (clients or {}).items()})
        contents["domains"] = "".join(f"ipset=/{domain}/ai_proxy\n" for domain in sorted(set(domains))).encode("ascii")
        contents["bootstrap.sh"] = setup_script.encode("utf-8")
        for name, blob in contents.items():
            member = tarfile.TarInfo(name)
            member.size = len(blob)
            member.mode = 0o755 if name.endswith(".sh") or "/init.d/" in name or name.startswith("clients/") else 0o600
            archive.addfile(member, io.BytesIO(blob))
    return data.getvalue()


def prepare_clients(cache: Path) -> None:
    for name in CLIENTS:
        prepare_client(name, cache)
    for name in PACKAGES:
        prepare_package(name, cache)


def cache_path() -> Path:
    appdata = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    return appdata / "FlintProxyManager" / "router-clients"


def install_clients(ssh) -> None:
    """Install missing clients without changing any router service or route."""
    if ssh.run(PLATFORM_CHECK)[0]:
        raise RuntimeError(tr(ERRORS["PLATFORM"]))
    missing = [name for name in CLIENTS if ssh.run(f"test -x /usr/bin/{name}")[0] != 0]
    binaries = [(name, prepare_client(name, cache_path())) for name in missing]
    if not binaries:
        return
    code, space, _ = ssh.run("df -Pk /overlay | tail -1 | awk '{print $4}'")
    if code or not space.strip().isdecimal() or int(space) * 1024 < sum(len(data) for _, data in binaries) + 2 * 1024 * 1024:
        raise RuntimeError(tr("Недостаточно свободной памяти в /overlay."))
    for name, data in binaries:
        digest = hashlib.sha256(data).hexdigest()
        # A temporary executable is verified on the router before installation.
        cmd = f"""set -eu
umask 077
exec 9>/tmp/flint-bootstrap.lock
flock -n 9
target=/usr/bin/{name}
stage=$(mktemp /usr/bin/.flint-{name}.XXXXXX)
trap 'rm -f "$stage"' EXIT
cat > "$stage"
if [ -x "$target" ]; then exit 0; fi
test ! -e "$target" && test ! -L "$target"
test "$(sha256sum "$stage" | cut -d ' ' -f1)" = {digest}
chmod 755 "$stage"
"$stage" version >/dev/null 2>&1
mv -f "$stage" "$target"
"""
        if ssh.run_with_input(cmd, data, timeout=180)[0]:
            raise RuntimeError(tr("Роутер не смог установить {0}.", name))


def prepare_client(name, cache: Path) -> bytes:
    """Fetch a release over HTTPS and verify it before opening the archive."""
    url, digest, size = CLIENTS[name]
    data = verified_asset(name, cache, url, digest, size)
    if name == "xray":
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            data = archive.read("xray")
    # ELF64, little-endian, AArch64.
    if not data.startswith(b"\x7fELF\x02\x01") or data[18:20] != b"\xb7\x00":
        raise RuntimeError(tr("Файл {0} не предназначен для архитектуры Flint 2.", name))
    return data


def prepare_package(name, cache: Path):
    version, digest = PACKAGES[name]
    url = f"{PACKAGE_ROOT}/{name}_{version}_aarch64_cortex-a53.ipk"
    return verified_asset(name, cache, url, digest, 2_000_000)


def verified_asset(name, cache, url, digest, size_limit):
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / f"{name}-{digest[:16]}.asset"
    data = target.read_bytes() if target.is_file() and target.stat().st_size <= size_limit else b""
    if hashlib.sha256(data).hexdigest() != digest:
        with urlopen(url, timeout=20) as response:
            data = response.read(size_limit + 1)
        if len(data) > size_limit or hashlib.sha256(data).hexdigest() != digest:
            raise RuntimeError(tr("Контрольная сумма файла {0} не совпала.", name))
        with tempfile.NamedTemporaryFile(dir=cache, delete=False) as stream:
            temporary = Path(stream.name)
        try:
            temporary.write_bytes(data)
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
    return data


def setup(ssh, domains):
    status, _, _ = ssh.run("test ! -L /opt/proxy-rules/fpm-bootstrap && grep -qx 1 /opt/proxy-rules/fpm-bootstrap 2>/dev/null")
    if status == 0 and ssh.run("test -f /opt/proxy-rules/apply.sh")[0] == 0:
        update_rules(ssh)
    if not routing_recovery.missing(ssh, allow_inactive=True, require_voice=False):
        return "existing"
    script = (SCRIPT_DIR / "routing_bootstrap_router.sh").read_text(encoding="utf-8")
    # The same router-side preflight runs before streaming files and before mutation.
    code, out, _ = ssh.run_with_input("/bin/sh -s -- check", script.encode())
    if code:
        raise RuntimeError(tr(ERRORS.get(out.strip(), "Роутер не прошёл предварительную проверку.")))
    if out.strip() not in {"PREFLIGHT_OK", "REPAIR"}:
        raise RuntimeError(tr("Роутер не прошёл предварительную проверку."))
    packages = {}
    if ssh.run("command -v ipset >/dev/null && test -x /usr/sbin/redsocks && test -x /etc/init.d/redsocks "
               "&& test -s /usr/lib/libevent_core-2.1.so.7 && test -s /etc/redsocks.conf")[0]:
        packages = {name: prepare_package(name, cache_path()) for name in PACKAGES}
    clients = {name: prepare_client(name, cache_path()) for name in CLIENTS
               if ssh.run(f"test -x /usr/bin/{name}")[0]}
    archive = payload(domains, packages, script, clients=clients)
    staged_size = len(archive) + sum(map(len, clients.values())) + 4 * 1024 * 1024
    code, space, _ = ssh.run("df -Pk /tmp | tail -1 | awk '{print $4}'")
    if code or not space.strip().isdecimal() or int(space) * 1024 < staged_size:
        raise RuntimeError(tr("Недостаточно места в ") + "/tmp")
    digest = hashlib.sha256(archive).hexdigest()
    command = f"""set -eu
umask 077
dir=$(mktemp -d /tmp/flint-bootstrap-upload.XXXXXX)
trap 'rm -f "$dir/payload.tar" "$dir/bootstrap.sh"; rmdir "$dir"' EXIT
cat > "$dir/payload.tar"
if [ "$(sha256sum "$dir/payload.tar" | cut -d ' ' -f1)" != {digest} ]; then
    echo TRANSFER
    exit 1
fi
tar -xOf "$dir/payload.tar" bootstrap.sh > "$dir/bootstrap.sh"
/bin/sh "$dir/bootstrap.sh" {digest} "$dir/payload.tar"
"""
    code, out, _ = ssh.run_with_input(command, archive, timeout=240)
    lines = out.splitlines()
    result = lines[-1].strip() if lines else ""
    if code or result not in {"READY", "REPAIRED"}:
        reason = next((line for line in lines if line in ERRORS), "")
        details = [tr(ERRORS.get(reason, "Не удалось завершить настройку маршрутизации."))]
        for line in lines:
            if line == "SETUP_ROLLED_BACK":
                details.append(tr("Прежние настройки возвращены. Можно повторить установку."))
            elif line.startswith("ROLLBACK_INCOMPLETE /tmp/flint-bootstrap."):
                details.append(tr("Откат завершился не полностью. Копии сохранены на роутере в {0}.", line.split(" ", 1)[1]))
            elif line.startswith("PACKAGES_RETAINED "):
                details.append(tr("Установленные пакеты оставлены для повторной настройки: {0}.", line.split(" ", 1)[1]))
        raise RuntimeError("\n".join(details))
    if missing := routing_recovery.missing(ssh, allow_inactive=True, require_voice=False):
        raise RuntimeError(tr("После установки требуется проверить: ") + ", ".join(missing))
    return result.lower()


def update_rules(ssh):
    """Repair the first bootstrap revision without replacing user profiles."""
    data = (SCRIPT_DIR / "routing_bootstrap_rules.sh").read_text(encoding="utf-8").encode()
    digest = hashlib.sha256(data).hexdigest()
    code, out, _ = ssh.run_with_input(f"""set -eu
umask 077
exec 9>/tmp/flint-bootstrap.lock
flock -n 9 || {{ echo BUSY; exit 1; }}
if [ -e /tmp/flint-full-vpn ]; then echo VPN_ACTIVE; exit 1; fi
state=/opt/proxy-rules
if [ -L "$state/fpm-bootstrap" ] || ! grep -qx 1 "$state/fpm-bootstrap"; then exit 0; fi
test -x "$state/apply.sh" && test ! -L "$state/apply.sh"
dir=$(mktemp -d "$state/.update.XXXXXX")
changed=0
cleanup() {{
    code=$?
    trap - EXIT
    if [ "$code" -ne 0 ] && [ "$changed" -eq 1 ]; then
        if mv -f "$dir/previous" "$state/apply.sh"; then
            /bin/sh "$state/apply.sh" >&2 || true
        else
            echo RULES_ROLLBACK
            return "$code"
        fi
    fi
    rm -f "$dir/previous" "$dir/next" "$dir/version"
    rmdir "$dir"
    return "$code"
}}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
cat > "$dir/next"
test "$(sha256sum "$dir/next" | cut -d ' ' -f1)" = {digest}
sh -n "$dir/next"
chmod 755 "$dir/next"
cp -p "$state/apply.sh" "$dir/previous"
changed=1
mv -f "$dir/next" "$state/apply.sh"
/bin/sh "$state/apply.sh" >&2 || {{ echo RULES; exit 1; }}
printf '2\n' > "$dir/version"
mv -f "$dir/version" "$state/fpm-bootstrap"
""", data, timeout=30)
    if code:
        marker = out.strip().splitlines()[-1] if out.strip() else ""
        raise RuntimeError(tr(ERRORS.get(marker, "Не удалось обновить правила маршрутизации.")))


def router_dns_ready(ssh):
    return ssh.run("nslookup example.org 127.0.0.1 >/dev/null 2>&1", timeout=6)[0] == 0


PROXY_PORTS = {"xray": 10808, "hysteria": 10810}


def proxy_probe(port):
    return (
        f"curl -q -4 --noproxy '' --socks5-hostname 127.0.0.1:{port} --connect-timeout 4 --max-time 7 "
        "--fail --silent https://1.1.1.1/cdn-cgi/trace | grep -q '^ip='"
    )


def activate_proxy(engine):
    """Verify the listener and guard the older router script against partial writes."""
    port = PROXY_PORTS[engine]
    return f"""set -eu
umask 077
{proxy_probe(port)} || {{ echo PROXY_UNREACHABLE; exit 1; }}
state=/opt/proxy-rules
if [ -s "$state/fpm-bootstrap" ]; then
    exec "$state/switch-proxy.sh" {engine}
fi

dir=$(mktemp -d /etc/.flint-active-proxy.XXXXXX)
changed=0
cleanup() {{
    code=$?
    trap - EXIT
    restored=1
    if [ "$code" -ne 0 ] && [ "$changed" -eq 1 ]; then
        if ! cmp -s "$dir/redsocks" /etc/redsocks.conf || ! redsocks_running; then
            cp -p "$dir/redsocks" /etc/redsocks.conf || restored=0
            /etc/init.d/redsocks restart 5>&- >&2 || restored=0
        fi
        if ! cmp -s "$dir/engine" "$state/current_engine"; then
            cp -p "$dir/engine" "$state/current_engine" || restored=0
        fi
        if [ -f "$dir/discord" ]; then iptables-restore -w --noflush < "$dir/discord" || restored=0; fi
        redsocks_running || restored=0
        if [ "$restored" -eq 0 ]; then
            echo ROUTE_ROLLBACK_FAILED
            return "$code"
        fi
        echo ROUTE_RESTORED
    fi
    rm -f "$dir/redsocks" "$dir/engine" "$dir/discord" "$dir/discord.rules"
    rmdir "$dir"
    return "$code"
}}
redsocks_running() {{
    netstat -lntp | awk '$4 ~ /:12345$/ && $NF ~ /\\/redsocks$/ {{ok=1}} END {{exit !ok}}'
}}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
cp -p /etc/redsocks.conf "$dir/redsocks"
cp -p "$state/current_engine" "$dir/engine"
iptables -w -t mangle -S > "$dir/discord.rules"
if grep -qx -- '-N DISCORD_TPROXY' "$dir/discord.rules"; then
    command -v iptables-restore >/dev/null
    {{
        printf '*mangle\\n-F DISCORD_TPROXY\\n'
        sed -n '/^-A DISCORD_TPROXY /p' "$dir/discord.rules"
        printf 'COMMIT\\n'
    }} > "$dir/discord"
fi
changed=1
"$state/switch-proxy.sh" {engine} 5>&- >&2
test "$(cat "$state/current_engine")" = {engine}
awk '/^redsocks[[:space:]]*[{{]/ {{found=1}} /^[}}]/ {{found=0}}
     found && $0 ~ /^[[:space:]]*port[[:space:]]*=[[:space:]]*{port};/ {{ok=1}}
     END {{exit !ok}}' /etc/redsocks.conf
redsocks_running
"""


def proxy_ready(ssh, engine):
    port = PROXY_PORTS.get(engine)
    if port is None:
        return False
    return ssh.run(proxy_probe(port), timeout=9)[0] == 0
