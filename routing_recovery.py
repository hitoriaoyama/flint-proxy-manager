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
READY = "Всё необходимое есть."


def checked(result):
    code, out, err = result
    if code:
        raise RuntimeError((err or out).strip() or tr("Команда на роутере завершилась с кодом {0}.", code))
    return out


def identity(ssh):
    data = checked(ssh.run("set -e; cat /tmp/sysinfo/board_name /etc/glversion /etc/openwrt_version /sys/class/net/eth0/address")).splitlines()
    if len(data) != 4 or data[0] != "glinet,gl-mt6000":
        raise ValueError(tr("Восстановление поддерживается на GL-MT6000 со штатной прошивкой GL.iNet."))
    return "\n".join(data)


def kit_path(identity_text):
    key = hashlib.sha256(identity_text.encode()).hexdigest()[:20]
    return Path(os.environ["APPDATA"], "FlintProxyManager", f"routing-{key}.dpapi")


def missing(ssh):
    identity(ssh)
    checks = [(f"test -{'x' if p.startswith(('usr/bin/', 'usr/sbin/', 'etc/init.d/')) or p.endswith('.sh') else 's'} /{p}", "/"+p) for p in FILES]
    checks += [(f"/etc/init.d/{s} enabled", tr("автозапуск ") + s) for s in SERVICES]
    checks += [
        ("dnsmasq -v | grep -qw ipset && dnsmasq --test --conf-file=/etc/dnsmasq.conf", tr("dnsmasq с поддержкой ipset")),
        ("ipset list -n | grep -qx ai_proxy", tr("набор адресов ai_proxy")),
        ("iptables -t nat -S PREROUTING | grep 'br-lan' | grep -q 'match-set ai_proxy dst'", tr("правило маршрутизации LAN")),
        ("iptables -t mangle -S PREROUTING | grep -q 'br-lan .*DISCORD_TPROXY'", tr("маршрут Discord")),
        ("uci show firewall | grep -qF \".path='/opt/proxy-rules/apply.sh'\"", tr("подключение правил к firewall")),
        ("grep -qFx '* * * * * /opt/proxy-rules/watchdog.sh' /etc/crontabs/root", tr("контроль redsocks")),
        ("case $(cat /opt/proxy-rules/current_engine) in xray) p=10808;; hysteria) p=10810;; *) exit 1;; esac; netstat -lnt |grep -q \":$p \"", tr("порт основного прокси")),
        ("netstat -lnt |grep -q ':12345 '", tr("порт redsocks")),
    ]
    script = "\n".join(f"( {cmd} ) >/dev/null 2>&1 || echo {shlex.quote(label)}" for cmd, label in checks)
    return checked(ssh.run(script)).splitlines()


def entries(blob):
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as archive:
        members = archive.getmembers()
        if len(members) != len(FILES) or {m.name for m in members} != set(FILES) or any(not m.isfile() or not m.size for m in members):
            raise ValueError(tr("Неполный комплект восстановления."))
        for m in members:
            yield m, archive.extractfile(m).read()


def capture(ssh, crypt):
    absent = missing(ssh)
    if absent:
        raise RuntimeError(tr("Комплект можно сохранить с работающего роутера. Требуется: ") + ", ".join(absent))
    path = kit_path(identity(ssh))
    with ssh.transport.open_session(timeout=15) as ch:
        ch.settimeout(120)
        ch.exec_command("cd / && tar -chzf - " + " ".join(FILES))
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


def install(ssh, crypt):
    absent = missing(ssh)
    if not absent:
        return tr(READY)
    path = kit_path(identity(ssh))
    if not path.is_file():
        raise RuntimeError(tr("На этом ПК нет комплекта для этого Flint 2 и версии прошивки."))
    blob = crypt(path.read_bytes(), False)
    if ssh.run('test "$(id -u)" = 0 && dnsmasq -v | grep -qw ipset')[0]:
        raise RuntimeError(tr("Требуются root и dnsmasq с ipset"))
    # Validate the complete archive before the first change.
    files = list(entries(blob))
    space = int(checked(ssh.run("df -Pk /overlay | tail -1 | awk '{print $4}'")).strip()) * 1024
    required = sum(m.size for m, _ in files if "/"+m.name in absent)
    if space < required + 2*1024*1024:
        raise ValueError(tr("Недостаточно свободной памяти в /overlay."))
    for m, data in files:
        dest = "/" + m.name
        if m.name == "etc/dnsmasq.conf":
            existing = checked(ssh.run("if [ -f /etc/dnsmasq.conf ]; then cat /etc/dnsmasq.conf; fi"))
            rules = [line for line in data.decode().splitlines() if line.startswith("ipset=/") and line not in existing.splitlines()]
            if not rules and dest not in absent:
                continue
            data = (existing.rstrip() + "\n" + "\n".join(rules) + "\n").encode()
        elif dest not in absent:
            continue
        elif dest.startswith("/usr/") and ssh.run(f"test -s {dest}")[0] == 0:
            checked(ssh.run(f"chmod {m.mode & 0o777:o} {dest}"))
            continue
        tmp = dest + ".flint-" + uuid.uuid4().hex
        validate = f"dnsmasq --test --conf-file={tmp}; " if dest == "/etc/dnsmasq.conf" else ""
        cmd = (f"set -e; umask 077; mkdir -p {dest.rsplit('/',1)[0]}; trap 'rm -f {tmp}' EXIT; "
               f"cat > {tmp}; test $(wc -c < {tmp}) -eq {len(data)}; "
               f"chmod {m.mode & 0o777:o} {tmp}; {validate}mv -f {tmp} {dest}")
        checked(ssh.run_with_input(cmd, data, timeout=180))
    checked(ssh.run("""
set -e
if ! uci show firewall | grep -qF ".path='/opt/proxy-rules/apply.sh'"; then
    uci set firewall.flint_routing=include
    uci set firewall.flint_routing.path=/opt/proxy-rules/apply.sh
    uci set firewall.flint_routing.reload=1
    uci commit firewall
fi
for svc in redsocks xray-manual xray-discord hysteria-manual proxy-rules; do /etc/init.d/$svc enable; done
for svc in xray-manual xray-discord hysteria-manual redsocks; do /etc/init.d/$svc restart; done
/opt/proxy-rules/apply.sh || true
/etc/init.d/dnsmasq restart
line='* * * * * /opt/proxy-rules/watchdog.sh'
if ! grep -qFx "$line" /etc/crontabs/root; then
    printf '\\n%s\\n' "$line" >> /etc/crontabs/root
    /etc/init.d/cron restart
fi
sleep 2
""", timeout=120))
    absent = missing(ssh)
    if absent:
        raise RuntimeError(tr("После установки требуется проверить: ") + ", ".join(absent))
    return tr("Маршрутизация восстановлена. ") + tr(READY)
