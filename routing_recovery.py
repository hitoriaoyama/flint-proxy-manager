"""Restore the routing stack of this Flint 2 from a Windows-encrypted snapshot."""
import hashlib
import io
import os
from pathlib import Path
import shlex
import tarfile
import uuid

from localization import tr

SERVICES = ("redsocks", "xray-manual", "xray-discord", "hysteria-manual", "proxy-rules")
FILES = (
    "usr/bin/xray", "usr/bin/hysteria", "usr/sbin/redsocks", "usr/lib/libevent_core-2.1.so.7",
    "etc/redsocks.conf", "etc/xray_manual/config.json", "etc/xray_discord/config.json",
    "etc/hysteria/config.yaml", "opt/proxy-rules/current_engine", "opt/proxy-rules/apply.sh",
    "opt/proxy-rules/switch-proxy.sh", "opt/proxy-rules/watchdog.sh",
    *("etc/init.d/" + name for name in SERVICES), "etc/dnsmasq.conf",
)
OPTIONAL_FILES = ("opt/proxy-rules/fpm-bootstrap",)
CONFIG_FILES = ("etc/redsocks.conf", "etc/xray_manual/config.json", "etc/xray_discord/config.json",
                "etc/hysteria/config.yaml", "etc/dnsmasq.conf")
READY = "Всё необходимое есть."
BOOTSTRAP_INACTIVE = "test -s /opt/proxy-rules/fpm-bootstrap && grep -qx off /opt/proxy-rules/current_engine"


def checked(result):
    code, out, err = result
    if code:
        raise RuntimeError((err or out).strip() or tr("Команда на роутере завершилась с кодом {0}.", code))
    return out


def apply_dnsmasq(ssh, original, updated):
    """Validate and replace the DNS config, restoring it if dnsmasq fails."""
    digest = hashlib.sha256(original.encode("utf-8")).hexdigest()
    result = ssh.run_with_input(f"""set -eu
umask 077
exec 9>/tmp/flint-dnsmasq.lock
if ! flock -n 9; then echo STALE; exit 1; fi
dir=$(mktemp -d /etc/.flint-dnsmasq.XXXXXX)
restore_pending=0
cleanup() {{
    if [ "$restore_pending" = 1 ]; then
        if ! mv -f "$dir/previous" /etc/dnsmasq.conf; then
            echo "DNS backup: $dir/previous" >&2
            return
        fi
        /etc/init.d/dnsmasq restart >&2 || true
    fi
    rm -f "$dir/config" "$dir/previous" "$dir/replacement"
    rmdir "$dir"
}}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
cat > "$dir/config"
test "$(wc -c < "$dir/config")" -eq {len(updated.encode("utf-8"))}
dnsmasq --test --conf-file="$dir/config" >&2
if [ "$(sha256sum /etc/dnsmasq.conf | cut -d ' ' -f1)" != {digest} ]; then
    echo STALE
    exit 1
fi
cp -p /etc/dnsmasq.conf "$dir/previous"
cp -p "$dir/previous" "$dir/replacement"
cat "$dir/config" > "$dir/replacement"
restore_pending=1
mv -f "$dir/replacement" /etc/dnsmasq.conf
if /etc/init.d/dnsmasq restart >&2; then
    for attempt in 1 2 3 4 5; do
        if /etc/init.d/dnsmasq running; then restore_pending=0; exit 0; fi
        sleep 1
    done
fi
mv -f "$dir/previous" /etc/dnsmasq.conf
restore_pending=0
if /etc/init.d/dnsmasq restart >&2 && /etc/init.d/dnsmasq running; then
    echo ROLLED_BACK
else
    echo RESTART_FAILED
fi
exit 1
""", updated.encode("utf-8"), timeout=35)
    if result[0]:
        messages = {
            "STALE": "Список на роутере изменился во время записи. Нажми «Применить» ещё раз.",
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
        members = archive.getmembers()
        names = {m.name for m in members}
        if (len(members) != len(names) or not set(FILES) <= names <= set(FILES + OPTIONAL_FILES)
                or any(not m.isfile() or not m.size for m in members)):
            raise ValueError(tr("Неполный комплект восстановления."))
        for m in members:
            yield m, archive.extractfile(m).read()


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
        blob = ch.makefile("rb").read()
        if ch.recv_exit_status():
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


def kit_domains(path, crypt, parse_domains):
    blob = crypt(path.read_bytes(), False)
    files = {m.name: data for m, data in entries(blob)}
    return set(parse_domains(files["etc/dnsmasq.conf"].decode("utf-8")))


def install(ssh, crypt, parse_domains):
    absent = missing(ssh, allow_inactive=True, require_voice=False)
    path = kit_path(identity(ssh))
    if not path.is_file():
        if not absent:
            return tr(READY)
        raise RuntimeError(tr("На этом ПК нет комплекта для этого Flint 2 и версии прошивки."))
    blob = crypt(path.read_bytes(), False)
    if ssh.run('test "$(id -u)" = 0 && dnsmasq -v | grep -qw ipset')[0]:
        raise RuntimeError(tr("Требуются root и dnsmasq с ipset"))
    # Validate the complete archive before the first change.
    files = list(entries(blob))
    saved_dns = next(data for member, data in files if member.name == "etc/dnsmasq.conf")
    existing = checked(ssh.run("test -f /etc/dnsmasq.conf && test ! -L /etc/dnsmasq.conf && cat /etc/dnsmasq.conf"))
    domains = set(parse_domains(saved_dns.decode("utf-8"))) - set(parse_domains(existing))
    space = int(checked(ssh.run("df -Pk /overlay | tail -1 | awk '{print $4}'")).strip()) * 1024
    required = sum(m.size for m, _ in files if "/"+m.name in absent)
    if space < required + 2*1024*1024:
        raise ValueError(tr("Недостаточно свободной памяти в /overlay."))
    for m, data in files:
        dest = "/" + m.name
        if m.name == "etc/dnsmasq.conf":
            continue
        elif dest not in absent and m.name not in OPTIONAL_FILES:
            continue
        elif m.name in OPTIONAL_FILES and ssh.run(f"test -e {dest}")[0] == 0:
            continue
        elif dest.startswith("/usr/") and ssh.run(f"test -s {dest}")[0] == 0:
            checked(ssh.run(f"chmod {m.mode & 0o777:o} {dest}"))
            continue
        tmp = dest + ".flint-" + uuid.uuid4().hex
        cmd = (f"set -e; umask 077; mkdir -p {dest.rsplit('/',1)[0]}; trap 'rm -f {tmp}' EXIT; "
               f"cat > {tmp}; test $(wc -c < {tmp}) -eq {len(data)}; "
               f"chmod {m.mode & 0o777:o} {tmp}; mv -f {tmp} {dest}")
        checked(ssh.run_with_input(cmd, data, timeout=180))
    if absent:
        checked(ssh.run("""
set -e
if ! uci show firewall | grep -qF ".path='/opt/proxy-rules/apply.sh'"; then
    uci set firewall.flint_routing=include
    uci set firewall.flint_routing.path=/opt/proxy-rules/apply.sh
    uci set firewall.flint_routing.reload=1
    uci commit firewall
fi
for svc in xray-manual xray-discord hysteria-manual proxy-rules; do /etc/init.d/$svc enable; done
if [ "$(cat /opt/proxy-rules/current_engine)" != off ]; then
    /etc/init.d/redsocks enable
    for svc in xray-manual xray-discord hysteria-manual redsocks; do /etc/init.d/$svc restart; done
fi
/opt/proxy-rules/apply.sh
line='* * * * * /opt/proxy-rules/watchdog.sh'
if ! grep -qFx "$line" /etc/crontabs/root; then
    printf '\\n%s\\n' "$line" >> /etc/crontabs/root
    /etc/init.d/cron restart
fi
sleep 2
""", timeout=120))
    if domains:
        separator = "" if existing.endswith("\n") else "\n"
        added = "".join(f"ipset=/{domain}/ai_proxy\n" for domain in sorted(domains))
        apply_dnsmasq(ssh, existing, existing + separator + added)
    if not absent:
        return tr("Доменные правила из комплекта добавлены.") if domains else tr(READY)
    if not domains:
        checked(ssh.run("/etc/init.d/dnsmasq restart"))
    absent = missing(ssh, allow_inactive=True, require_voice=False)
    if absent:
        raise RuntimeError(tr("После установки требуется проверить: ") + ", ".join(absent))
    return tr("Маршрутизация восстановлена. ") + tr(READY)
