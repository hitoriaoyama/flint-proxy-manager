"""Prepare protocol-specific clients for Flint's temporary full VPN mode."""

from copy import deepcopy
from dataclasses import dataclass, field
import hashlib
import io
from ipaddress import IPv4Address, IPv4Interface, ip_address
import json
from pathlib import Path
import re
import shlex
import tarfile
import uuid

from localization import tr

STATE = "/tmp/flint-full-vpn"
SCRIPT = Path(__file__).with_name("full_vpn_router.sh")
HYSTERIA_SOCKS_PORT = 19884
AUTO_PROTOCOLS = frozenset({"hysteria2", "vless", "vmess", "trojan", "shadowsocks"})
AUTO_ATTEMPTS = 3


class OperationError(RuntimeError):
    def __init__(self, marker, message):
        super().__init__(message)
        self.marker = marker

def parse_exceptions(text):
    """Convert domain and zone suffixes into dnsmasq-compatible names."""
    domains = set()
    for value in re.split(r"[,\s]+", text.strip()):
        if not value:
            continue
        try:
            name = value.removeprefix("*.").removeprefix(".").removesuffix(".")
            name = name.encode("idna").decode("ascii").lower()
        except UnicodeError:
            name = ""
        if (len(name) > 253 or not any(c.isalpha() for c in name.split(".")[-1])
                or not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                           for label in name.split("."))):
            raise ValueError(tr("Недопустимое исключение VPN: {0}. Введи домен или зону, например .ru.", value))
        domains.add(name)
    if len(domains) > 128:
        raise ValueError(tr("Можно указать до 128 исключений VPN."))
    return sorted(domains)


@dataclass(frozen=True)
class Profile:
    address: str
    dns: str
    mtu: int
    engine: str
    config: str = field(repr=False)
    backend: str = field(default="", repr=False)


def read_profile(path):
    def invalid():
        return ValueError(tr("Нужен профиль WireGuard с одним сервером, IPv4-адресом и AllowedIPs = 0.0.0.0/0."))

    file = Path(path)
    if file.stat().st_size > 32768:
        raise invalid()
    sections = {}
    current = None
    for raw in file.read_text(encoding="utf-8-sig").splitlines():
        line = raw.partition("#")[0].strip()
        if not line:
            continue
        if line in ("[Interface]", "[Peer]") and line not in sections:
            sections[line] = current = {}
            continue
        key, sep, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if current is None or not sep or not value or key in current:
            raise invalid()
        current[key] = value

    interface, peer = sections.get("[Interface]", {}), sections.get("[Peer]", {})
    if (set(interface) - {"PrivateKey", "Address", "DNS", "MTU"}
            or set(peer) - {"PublicKey", "PresharedKey", "Endpoint", "AllowedIPs", "PersistentKeepalive"}):
        raise ValueError(tr("Профиль содержит неподдерживаемые параметры. Импортируй стандартный .conf от VPN-провайдера."))

    key_pattern = r"[A-Za-z0-9+/]{43}="
    if not all(re.fullmatch(key_pattern, key) for key in
               (interface.get("PrivateKey", ""), peer.get("PublicKey", ""), peer.get("PresharedKey", "A"*43+"="))):
        raise invalid()
    endpoint = re.fullmatch(r"([A-Za-z0-9._-]+|\[[0-9A-Fa-f:]+\]):([0-9]{1,5})", peer.get("Endpoint", ""))
    if not endpoint or not 1 <= int(endpoint[2]) <= 65535:
        raise invalid()
    allowed = {value.strip() for value in peer.get("AllowedIPs", "").split(",")}
    if "0.0.0.0/0" not in allowed or allowed - {"0.0.0.0/0", "::/0"}:
        raise invalid()

    try:
        addresses = [ip_address(item.strip().split("/", 1)[0]) for item in interface["Address"].split(",")]
        v4, = [IPv4Address(item) for item in addresses if item.version == 4]
        if v4.is_loopback or v4.is_unspecified or v4.is_multicast or v4.is_link_local:
            raise invalid()
        dns = IPv4Address(next(value.strip() for value in interface.get("DNS", "1.1.1.1").split(",")
                               if ":" not in value))
        if dns.is_loopback or dns.is_unspecified or dns.is_multicast or dns.is_link_local:
            raise invalid()
        mtu = int(interface.get("MTU", "1420"))
        keepalive = int(peer.get("PersistentKeepalive", "25"))
        if not 1280 <= mtu <= 1500 or not 0 <= keepalive <= 65535:
            raise invalid()
    except (ValueError, KeyError, StopIteration):
        raise invalid() from None

    secret = interface["PrivateKey"]
    peer_key = peer["PublicKey"]
    lines = ["[Interface]", f"PrivateKey = {secret}", "[Peer]", f"PublicKey = {peer_key}",
             f"Endpoint = {endpoint[0]}", "AllowedIPs = 0.0.0.0/0",
             f"PersistentKeepalive = {keepalive}"]
    if "PresharedKey" in peer:
        lines.append("PresharedKey = " + peer["PresharedKey"])
    return Profile(str(IPv4Interface(f"{v4}/32")), str(dns), mtu, "wireguard", "\n".join(lines) + "\n")


def profile_from_server(server):
    """Keep automatic routing disabled. The router owns the TUN routes."""
    protocol = server.get("protocol")
    backend = ""
    address = "198.18.92.1/30"
    if protocol == "hysteria2":
        engine = "hysteria"
        backend = json.dumps({
            "server": server["uri"],
            "socks5": {"listen": f"127.0.0.1:{HYSTERIA_SOCKS_PORT}"},
        }, ensure_ascii=True) + "\n"
        outbound = {
            "protocol": "socks",
            "settings": {"servers": [{"address": "127.0.0.1", "port": HYSTERIA_SOCKS_PORT}]},
        }
    elif protocol in AUTO_PROTOCOLS:
        engine = "xray"
        outbound = deepcopy(server["outbound"])
    else:
        raise ValueError(tr("Для полного VPN выбери Hysteria 2, VLESS, VMess, Trojan или Shadowsocks."))
    outbound["tag"] = "proxy"
    config = {
        "log": {"loglevel": "warning"},
        "inbounds": [{"protocol": "tun", "settings": {"name": "fpmvpn0", "MTU": 1400}}],
        "outbounds": [outbound],
    }
    return Profile(address, "1.1.1.1", 1400, engine, json.dumps(config, ensure_ascii=True) + "\n", backend)


def _run(result):
    code, out, _ = result
    if code:
        messages = {
            "PREFLIGHT": "Роутер не прошёл проверку совместимости. Проверь прошивку Flint 2 и отключи аппаратное ускорение.",
            "WG_CONFLICT": "Обнаружен конфликт с WireGuard на роутере. Проверь другие VPN-клиенты и маршруты по умолчанию.",
            "PROBE": "Туннель не открыл контрольный HTTPS-сайт. Прежняя маршрутизация сохранена.",
            "ENGINE": "Не удалось запустить TUN-клиент. Проверь профиль и версию клиента на роутере.",
            "BACKEND_PORT": "На роутере занят локальный SOCKS-порт полного VPN.",
            "EXCEPTIONS": "Не удалось настроить исключения полного VPN. Проверь поддержку dnsmasq и ipset на роутере.",
            "BUSY": "Полный VPN уже запущен или переключается. Проверь состояние и при необходимости сделай откат.",
            "CHANGED": "Не удалось подтвердить режим. Проверь состояние и при необходимости сделай откат.",
        }
        marker = out.strip().splitlines()[-1] if out.strip() else ""
        raise OperationError(marker, tr(messages.get(marker, "Не удалось выполнить операцию с полным VPN. Проверь состояние или сделай откат.")))
    return out.strip()


def status(ssh):
    return _run(ssh.run(f'''if [ -x {STATE}/manage ]; then /bin/sh {STATE}/manage status
elif [ -d {STATE} ]; then echo incomplete
else echo off; fi'''))


def start(ssh, profile, baseline, exceptions=""):
    domains = parse_exceptions(exceptions)
    token = uuid.uuid4().hex
    # Dropbear limits the length of exec requests. Transfer the script and
    # private profile together over SSH stdin.
    data = io.BytesIO()
    files = {
        "manage": SCRIPT.read_text(encoding="utf-8").encode(),
        "profile": profile.config.encode("ascii"),
        "baseline": json.dumps(baseline, ensure_ascii=True).encode(),
        "exceptions": "\n".join(domains).encode("ascii"),
    }
    if profile.backend:
        files["backend.yaml"] = profile.backend.encode("ascii")
    with tarfile.open(fileobj=data, mode="w") as archive:
        for name, blob in files.items():
            member = tarfile.TarInfo(name)
            member.size = len(blob)
            member.mode = 0o700 if name == "manage" else 0o600
            archive.addfile(member, io.BytesIO(blob))
    payload = data.getvalue()
    digest = hashlib.sha256(payload).hexdigest()
    installer = f'''set -eu
umask 077
if ! mkdir {STATE}; then echo BUSY; exit 1; fi
trap 'rm -f {STATE}/profile {STATE}/backend.yaml {STATE}/manage {STATE}/baseline {STATE}/exceptions {STATE}/payload.tar; rmdir {STATE}' EXIT
trap 'exit 1' HUP INT TERM
cat > {STATE}/payload.tar
test "$(sha256sum {STATE}/payload.tar | cut -d ' ' -f1)" = {digest}
tar -xf {STATE}/payload.tar -C {STATE}
rm -f {STATE}/payload.tar
trap - EXIT
exec /bin/sh {STATE}/manage start {shlex.join([token, profile.address, profile.dns, str(profile.mtu), profile.engine, str(HYSTERIA_SOCKS_PORT)])}
'''
    address = _run(ssh.run_with_input(installer, payload, timeout=60))
    return token, str(IPv4Address(address.splitlines()[-1]))


def start_ranked(ssh, servers, baseline, exceptions, before_attempt):
    """Try another server only after the router confirms cleanup of the failed one."""
    for server in servers:
        before_attempt(server)
        try:
            token, _ = start(ssh, profile_from_server(server), baseline, exceptions)
        except OperationError as exc:
            if exc.marker not in {"PROBE", "ENGINE"} or not rules_removed(ssh):
                raise
        else:
            return token, server
    raise RuntimeError(tr("Ни один из проверенных серверов не запустил полный VPN. Прежняя маршрутизация сохранена."))


def confirm(ssh, token):
    _run(ssh.run(f"/bin/sh {STATE}/manage confirm {shlex.quote(token)}"))


def rollback(ssh):
    _run(ssh.run(f"if [ -x {STATE}/manage ]; then /bin/sh {STATE}/manage stop; elif [ -d {STATE} ]; then echo CHANGED; exit 1; fi", timeout=30))


def saved_baseline(ssh, expired=False):
    path = STATE + ('.expired-baseline' if expired else '/baseline')
    code, output, _ = ssh.run(f"cat {path} 2>/dev/null", timeout=5)
    if code != 0:
        return None
    data = json.loads(output)
    if (isinstance(data, dict) and isinstance(data.get("route"), list)
            and isinstance(data.get("checks"), list) and len(data["checks"]) == 3):
        return data
    return None


def timers(ssh):
    """Report seconds remaining, the current activation token and last expiry."""
    code, output, _ = ssh.run(f"""
read -r uptime _ < /proc/uptime
deadline=$(cat {STATE}/deadline 2>/dev/null || echo 0)
echo "$((deadline - ${{uptime%%.*}}))"
cat {STATE}/token 2>/dev/null || echo -
cat {STATE}.expired 2>/dev/null || echo -
""", timeout=5)
    if code != 0:
        return None, "", ""
    remaining, token, expired = output.strip().splitlines()
    return max(0, int(remaining)) if not remaining.startswith("-") else None, token, expired


def rules_removed(ssh):
    """Check that the runtime interface and firewall/routing rules are gone."""
    code, _, _ = ssh.run(f"""
test ! -d {STATE} || exit 1
for cmd in ip nft iptables; do command -v "$cmd" >/dev/null || exit 1; done
ip link show fpmvpn0 >/dev/null 2>&1 && exit 1
ip -4 rule show | grep -Eq 'lookup 21882([[:space:]]|$)' && exit 1
routes=$(ip -4 route show table all) || exit 1
printf '%s\n' "$routes" | grep -Eq 'table 21882([[:space:]]|$)' && exit 1
tables=$(nft list tables) || exit 1
printf '%s\n' "$tables" | grep -Fxq 'table inet flint_full_vpn' && exit 1
forward=$(iptables -w -S FORWARD) || exit 1
printf '%s\n' "$forward" | grep -q 'fpmvpn0' && exit 1
input=$(iptables -w -S INPUT) || exit 1
printf '%s\n' "$input" | grep -Eq -- '--dport 55353 .*--ctorigdstport 53' && exit 1
for kind in nat mangle; do
    iptables -w -t "$kind" -S FPM_FULL_VPN >/dev/null 2>&1 && exit 1
done
ip -4 rule show | grep -Eq '^14:.*fwmark 0x1000000(/0x1000000)?[[:space:]]+lookup main' && exit 1
if command -v ipset >/dev/null; then
    ipset list -n fpm_vpn_direct >/dev/null 2>&1 && exit 1
fi
exit 0
""", timeout=8)
    return code == 0
