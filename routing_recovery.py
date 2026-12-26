"""Restore the routing stack of this Flint 2 from a Windows-encrypted snapshot."""
import hashlib
import io
import os
from pathlib import Path
import shlex
import tarfile
import uuid

from localization import tr
import router_restore
from router_restore import checked

SERVICES = ("redsocks", "xray-manual", "xray-discord", "hysteria-manual", "proxy-rules")
FILES = (
    "usr/bin/xray", "usr/bin/hysteria", "usr/sbin/redsocks", "usr/lib/libevent_core-2.1.so.7",
    "etc/redsocks.conf", "etc/xray_manual/config.json", "etc/xray_discord/config.json",
    "etc/hysteria/config.yaml", "opt/proxy-rules/current_engine", "opt/proxy-rules/apply.sh",
    "opt/proxy-rules/switch-proxy.sh", "opt/proxy-rules/watchdog.sh",
    *("etc/init.d/" + name for name in SERVICES), "etc/dnsmasq.conf",
)
BOOTSTRAP_MARKER = "opt/proxy-rules/fpm-bootstrap"
OPTIONAL_FILES = (BOOTSTRAP_MARKER,)
BOOTSTRAP_SCRIPTS = frozenset(
    path for path in FILES if path.startswith("opt/proxy-rules/") and path.endswith(".sh")
) | frozenset("etc/init.d/" + service for service in SERVICES if service != "redsocks")
KIT_FILES = frozenset(FILES) | frozenset(OPTIONAL_FILES)
KIT_LIMIT = 128 * 1024 * 1024
CONFIG_FILES = ("etc/redsocks.conf", "etc/xray_manual/config.json", "etc/xray_discord/config.json",
                "etc/hysteria/config.yaml", "etc/dnsmasq.conf")
READY = "Всё необходимое есть."
BOOTSTRAP_INACTIVE = "test -s /opt/proxy-rules/fpm-bootstrap && grep -qx off /opt/proxy-rules/current_engine"


def apply_dnsmasq(ssh, original, updated, *, restoring=False):
    """Validate and replace the DNS config, restoring it if dnsmasq fails."""
    digest = hashlib.sha256(original.encode("utf-8")).hexdigest()
    vpn_guard = """exec 8>/tmp/flint-full-vpn.lock
if ! flock -n 8 || [ -e /tmp/flint-full-vpn ]; then echo VPN_ACTIVE; exit 1; fi
""" if restoring else ""
    result = ssh.run_with_input(f"""set -eu
umask 077
exec 9>/tmp/flint-dnsmasq.lock
if ! flock -n 9; then echo STALE; exit 1; fi
{vpn_guard}dir=$(mktemp -d /etc/.flint-dnsmasq.XXXXXX)
restore_pending=0
cleanup() {{
    if [ "$restore_pending" = 1 ]; then
        if ! mv -f "$dir/previous" /etc/dnsmasq.conf; then
            echo "DNS backup: $dir/previous" >&2
            return
        fi
        /etc/init.d/dnsmasq restart 8>&- 9>&- >&2 || true
    fi
    rm -f "$dir/config" "$dir/previous" "$dir/replacement"
    rmdir "$dir"
}}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
cat > "$dir/config"
test "$(wc -c < "$dir/config")" -eq {len(updated.encode("utf-8"))}
dnsmasq --test --conf-file="$dir/config" >&2
if [ -L /etc/dnsmasq.conf ]; then echo STALE; exit 1; fi
if [ "$(sha256sum /etc/dnsmasq.conf | cut -d ' ' -f1)" != {digest} ]; then
    echo STALE
    exit 1
fi
cp -p /etc/dnsmasq.conf "$dir/previous"
cp -p "$dir/previous" "$dir/replacement"
cat "$dir/config" > "$dir/replacement"
restore_pending=1
mv -f "$dir/replacement" /etc/dnsmasq.conf
if /etc/init.d/dnsmasq restart 8>&- 9>&- >&2; then
    for attempt in 1 2 3 4 5; do
        if /etc/init.d/dnsmasq running; then restore_pending=0; exit 0; fi
        sleep 1
    done
fi
mv -f "$dir/previous" /etc/dnsmasq.conf
restore_pending=0
if /etc/init.d/dnsmasq restart 8>&- 9>&- >&2 && /etc/init.d/dnsmasq running; then
    echo ROLLED_BACK
else
    echo RESTART_FAILED
fi
exit 1
""", updated.encode("utf-8"), timeout=35)
    if result[0]:
        messages = {
            "STALE": "Список на роутере изменился во время записи. Нажми «Применить» ещё раз.",
            "VPN_ACTIVE": "Перед восстановлением резервной копии отключи полный VPN.",
            "ROLLED_BACK": "DNS не запустился с новым списком. Прежняя конфигурация восстановлена.",
            "RESTART_FAILED": "Прежняя конфигурация DNS возвращена. Проверь запуск службы dnsmasq.",
        }
        if message := messages.get(result[1].strip()):
            raise RuntimeError(tr(message))
    checked(result)


def identity(ssh):
    data = checked(ssh.run("set -e; cat /tmp/sysinfo/board_name /etc/glversion /etc/openwrt_version /sys/class/net/eth0/address")).splitlines()
    if len(data) != 4 or data[0] != "glinet,gl-mt6000":
        raise ValueError(tr("Восстановление поддерживается на GL-MT6000 со штатной прошивкой GL.iNet."))
    return "\n".join(data)


def kit_path(identity_text):
    key = hashlib.sha256(identity_text.encode()).hexdigest()[:20]
    return Path(os.environ["APPDATA"], "FlintProxyManager", f"routing-{key}.dpapi")


def missing(ssh, *, allow_inactive=False, require_voice=True):
    identity(ssh)
    checks = [
        (f"test -{'x' if p.startswith(('usr/bin/', 'usr/sbin/', 'etc/init.d/')) or p.endswith('.sh') else 's'} /{p}"
         + (f" && test ! -L /{p}" if p in CONFIG_FILES else ""), "/" + p)
        for p in FILES
    ]
    checks += [(f"/etc/init.d/{s} enabled", tr("автозапуск ") + s) for s in SERVICES if s != "redsocks"]
    checks += [
        ("dnsmasq -v | grep -qw ipset && dnsmasq --test --conf-file=/etc/dnsmasq.conf", tr("dnsmasq с поддержкой ipset")),
        ("/etc/init.d/dnsmasq running", tr("служба DNS")),
        ('test ! -s /opt/proxy-rules/fpm-bootstrap || test "$(uci -q get mtkhnat.global.enable)" = 0',
         tr("аппаратное ускорение отключено")),
        ("ipset list -n | grep -qx ai_proxy", tr("набор адресов ai_proxy")),
        ("uci show firewall | grep -qF \".path='/opt/proxy-rules/apply.sh'\"", tr("подключение правил к firewall")),
        ("grep -qFx '* * * * * /opt/proxy-rules/watchdog.sh' /etc/crontabs/root", tr("контроль redsocks")),
    ]
    active_checks = [
        ("/etc/init.d/redsocks enabled", tr("автозапуск ") + "redsocks"),
        ("iptables -t nat -S PREROUTING | grep 'br-lan' | grep -q 'match-set ai_proxy dst' || "
         "{ iptables -t nat -S PREROUTING | grep -q 'br-lan.*-j FPM_SELECT_TCP' && "
         "iptables -t nat -S FPM_SELECT_TCP 2>/dev/null | grep -q 'match-set ai_proxy dst'; }", tr("правило маршрутизации LAN")),
        ("case $(cat /opt/proxy-rules/current_engine) in xray) p=10808;; hysteria) p=10810;; *) exit 1;; esac; netstat -lnt |grep -q \":$p \"", tr("порт основного прокси")),
        ("netstat -lnt |grep -q ':12345 '", tr("порт redsocks")),
    ]
    if require_voice:
        active_checks.append(
            ("iptables -t mangle -S PREROUTING | grep -q 'br-lan .*DISCORD_TPROXY'", tr("маршрут Discord"))
        )
    if allow_inactive:
        active_checks = [(f"( {BOOTSTRAP_INACTIVE} ) || ( {cmd} )", label) for cmd, label in active_checks]
    checks.extend(active_checks)
    script = "\n".join(f"( {cmd} ) >/dev/null 2>&1 || echo {shlex.quote(label)}" for cmd, label in checks)
    return checked(ssh.run(script)).splitlines()


def entries(blob):
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as archive:
        names = set()
        size = 0
        for member in archive:
            size += member.size
            if (member.name not in KIT_FILES or member.name in names or size > KIT_LIMIT
                    or not member.isfile() or member.size <= 0):
                raise ValueError(tr("Неполный комплект восстановления."))
            data = archive.extractfile(member).read()
            if member.name == BOOTSTRAP_MARKER and data.strip() not in {b"1", b"2"}:
                raise ValueError(tr("Неполный комплект восстановления."))
            names.add(member.name)
            yield member, data
        if not names.issuperset(FILES):
            raise ValueError(tr("Неполный комплект восстановления."))


def capture(ssh, crypt):
    absent = missing(ssh, allow_inactive=True, require_voice=False)
    if absent:
        raise RuntimeError(tr("Комплект можно сохранить с работающего роутера. Требуется: ") + ", ".join(absent))
    path = kit_path(identity(ssh))
    with ssh.transport.open_session(timeout=15) as ch:
        ch.settimeout(120)
        optional = " ".join(OPTIONAL_FILES)
        ch.exec_command(f"cd / && set -- {' '.join(FILES)}; "
                        f"for f in {optional}; do if [ -f \"$f\" ]; then set -- \"$@\" \"$f\"; fi; done; "
                        'tar -chzf - "$@"')
        with ch.makefile("rb") as stream:
            blob = stream.read(KIT_LIMIT + 1)
        if len(blob) > KIT_LIMIT or ch.recv_exit_status():
            raise RuntimeError(tr("Не удалось прочитать файлы маршрутизации."))
    for _ in entries(blob):
        pass
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix("." + uuid.uuid4().hex)
    try:
        tmp.write_bytes(crypt(blob, True))
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)
    return tr("Комплект восстановления сохранён на этом ПК.")


def kit_entries(path, crypt):
    with path.open("rb") as stream:
        encrypted = stream.read(KIT_LIMIT + 65537)
    if len(encrypted) > KIT_LIMIT + 65536:
        raise ValueError(tr("Слишком большой файл копии."))
    yield from entries(crypt(encrypted, False))


def kit_domains(path, crypt, parse_domains):
    domains = set()
    for member, data in kit_entries(path, crypt):
        if member.name == "etc/dnsmasq.conf":
            domains = set(parse_domains(data.decode("utf-8")))
    return domains


def install(ssh, crypt, parse_domains, *, repair_bootstrap):
    absent = missing(ssh, allow_inactive=True, require_voice=False)
    path = kit_path(identity(ssh))
    if not path.is_file():
        if not absent:
            return tr(READY)
        raise RuntimeError(tr("На этом ПК нет комплекта для этого Flint 2 и версии прошивки."))
    if ssh.run('test "$(id -u)" = 0 && dnsmasq -v | grep -qw ipset')[0]:
        raise RuntimeError(tr("Требуются root и dnsmasq с ipset"))
    if ssh.run("test ! -e /tmp/flint-full-vpn")[0]:
        raise RuntimeError(tr("Перед настройкой маршрутизации отключи полный VPN."))
    # Validate the complete archive before the first change.
    files = {member.name: (member, data) for member, data in kit_entries(path, crypt)}
    _, saved_dns = files["etc/dnsmasq.conf"]
    existing = checked(ssh.run("test -f /etc/dnsmasq.conf && test ! -L /etc/dnsmasq.conf && cat /etc/dnsmasq.conf"))
    domains = set(parse_domains(saved_dns.decode("utf-8"))) - set(parse_domains(existing))
    selected = {}
    for name in files:
        dest = "/" + name
        if name in ("etc/dnsmasq.conf", BOOTSTRAP_MARKER) or dest not in absent:
            continue
        if ssh.run(f"test -e {dest} || test -L {dest}")[0] == 0:
            raise RuntimeError(tr("Файл {0} уже есть на роутере, но не прошёл проверку. Восстановление его не заменило.", dest))
        selected[name] = files[name]
    if absent:
        marker = files.get(BOOTSTRAP_MARKER)
        status, version, _ = ssh.run(f"""
marker=/{BOOTSTRAP_MARKER}
if [ -e "$marker" ] || [ -L "$marker" ]; then
    test -f "$marker" && test ! -L "$marker" || exit 1
    version=$(cat "$marker") || exit 1
    case "$version" in 1|2) printf '%s\\n' "$version" ;; *) exit 1 ;; esac
fi
""")
        if status:
            raise RuntimeError(tr("Не удалось определить версию маршрутизации на роутере."))
        live_version = version.strip()
        if selected.keys() & BOOTSTRAP_SCRIPTS:
            saved_version = marker[1].decode("ascii").strip() if marker else ""
            if not live_version and saved_version in {"1", "2"} and BOOTSTRAP_SCRIPTS <= selected.keys():
                # Restore the marker only together with the complete matching script set.
                selected[BOOTSTRAP_MARKER] = marker
                live_version = saved_version
            elif saved_version != live_version:
                raise RuntimeError(tr("Версия скриптов в комплекте не совпадает с установленной маршрутизацией."))
        if not live_version:
            check_legacy_service_setup(ssh)
    if selected:
        payload = io.BytesIO()
        with tarfile.open(fileobj=payload, mode="w:gz") as archive:
            for member, data in selected.values():
                mode = 0o600 if member.name in CONFIG_FILES else member.mode & 0o777
                entry = tarfile.TarInfo(member.name)
                entry.mode, entry.size = mode, len(data)
                archive.addfile(entry, io.BytesIO(data))
        manifest = "".join(f"missing {name}\n" for name in selected).encode()
        router_restore.apply(ssh, {"routing.tgz": payload.getvalue()}, manifest,
                             sum(len(data) for _, data in selected.values()))
    if absent:
        try:
            if live_version:
                repair_bootstrap()
            else:
                activate_legacy_services(ssh)
        except Exception as exc:
            if selected:
                raise RuntimeError(tr("Файлы из комплекта восстановлены. Настройка служб не завершена: {0}", exc)) from exc
            raise
    if domains:
        separator = "" if existing.endswith("\n") else "\n"
        added = "".join(f"ipset=/{domain}/ai_proxy\n" for domain in sorted(domains))
        apply_dnsmasq(ssh, existing, existing + separator + added, restoring=True)
    if not absent:
        return tr("Доменные правила из комплекта добавлены.") if domains else tr(READY)
    absent = missing(ssh, allow_inactive=True, require_voice=False)
    if absent:
        raise RuntimeError(tr("После установки требуется проверить: ") + ", ".join(absent))
    return tr("Маршрутизация восстановлена. ") + tr(READY)


LEGACY_FIREWALL_PATH = """uci show firewall | grep -qF ".path='/opt/proxy-rules/apply.sh'"
"""
LEGACY_FIREWALL_SAFE = f"""
if ! ( {LEGACY_FIREWALL_PATH} ); then
    test -z "$(uci -q changes firewall)"
    test -z "$(uci -q get firewall.flint_routing || true)"
fi
"""


def check_legacy_service_setup(ssh):
    if ssh.run("set -e\n" + LEGACY_FIREWALL_SAFE)[0]:
        raise RuntimeError(tr("Настройка firewall конфликтует с восстановлением. Проверь секцию flint_routing и неприменённые изменения."))


def activate_legacy_services(ssh):
    checked(ssh.run(f"""
set -e
exec 9>/tmp/flint-bootstrap.lock
exec 8>/tmp/flint-general-profile.lock
exec 7>/tmp/flint-full-vpn.lock
flock -n 9 && flock -n 8 && flock -n 7 && test ! -e /tmp/flint-full-vpn || exit 1
{LEGACY_FIREWALL_SAFE}
if ! ( {LEGACY_FIREWALL_PATH} ); then
    uci set firewall.flint_routing=include
    uci set firewall.flint_routing.path=/opt/proxy-rules/apply.sh
    uci set firewall.flint_routing.reload=1
    uci commit firewall
fi
for svc in xray-manual xray-discord hysteria-manual proxy-rules; do
    /etc/init.d/"$svc" enabled || /etc/init.d/"$svc" enable
done
engine=$(cat /opt/proxy-rules/current_engine)
case "$engine" in
    xray) port=10808 ;;
    hysteria) port=10810 ;;
    off) port= ;;
    *) exit 1 ;;
esac
if [ -n "$port" ]; then
    /etc/init.d/redsocks enabled || /etc/init.d/redsocks enable
    netstat -lnt | grep -q ":$port " || /etc/init.d/"$engine"-manual start 7>&- 8>&- 9>&-
    netstat -lnt | grep -q ':12345 ' || /etc/init.d/redsocks start 7>&- 8>&- 9>&-
    netstat -lnu | grep -q ':10054 ' || /etc/init.d/xray-discord start 7>&- 8>&- 9>&-
fi
/opt/proxy-rules/apply.sh
line='* * * * * /opt/proxy-rules/watchdog.sh'
if ! grep -qFx "$line" /etc/crontabs/root 2>/dev/null; then
    printf '\\n%s\\n' "$line" >> /etc/crontabs/root
    /etc/init.d/cron restart 7>&- 8>&- 9>&-
fi
if ! /etc/init.d/dnsmasq running; then
    /etc/init.d/dnsmasq restart 7>&- 8>&- 9>&-
fi
for attempt in 1 2 3 4 5; do
    if /etc/init.d/dnsmasq running &&
        {{ [ -z "$port" ] || (netstat -lnt | grep -q ":$port " && netstat -lnt | grep -q ':12345 '); }}; then
        exit 0
    fi
    sleep 1
done
exit 1
""", timeout=120))
