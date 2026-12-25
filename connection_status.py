"""Read-only connection overview and opt-in network probes."""

from dataclasses import dataclass
from ipaddress import IPv4Address, IPv6Address
import os
from pathlib import Path
import secrets
import socket
import struct
import subprocess

from full_vpn import STATE


@dataclass(frozen=True)
class RouterState:
    mode: str
    tunnel: str
    exit_ip: str
    engine: str
    proxy_listening: bool
    selective: bool
    doh: bool


def read_router_state(ssh):
    command = f"""
    if [ -x {STATE}/manage ]; then
        printf 'mode=%s\\n' "$(sh {STATE}/manage status)"
        printf 'tunnel=%s\\n' "$(cat {STATE}/engine 2>/dev/null || echo wireguard)"
        printf 'exit_ip=%s\\n' "$(cat {STATE}/exit_ip 2>/dev/null)"
    elif [ -d {STATE} ]; then
        echo mode=incomplete
    else
        echo mode=off
    fi
    engine=$(cat /opt/proxy-rules/current_engine 2>/dev/null)
    case "$engine" in
        xray) port=10808 ;;
        hysteria) port=10810 ;;
        *) port=0 ;;
    esac
    printf 'engine=%s\\n' "$engine"
    if [ "$port" -ne 0 ] && netstat -lnt 2>/dev/null |
       awk -v port="$port" '$4 ~ ("^(127\\.0\\.0\\.1|0\\.0\\.0\\.0|::):" port "$") {{found=1}} END {{exit !found}}'; then
        echo proxy_listening=yes
    fi
    if iptables -t nat -S PREROUTING 2>/dev/null | grep -E 'br-lan.*--match-set ai_proxy.*REDIRECT' >/dev/null ||
       (iptables -t nat -S PREROUTING 2>/dev/null | grep -q 'br-lan.*-j FPM_SELECT_TCP' &&
        iptables -t nat -S FPM_SELECT_TCP 2>/dev/null | grep -q -- '--match-set ai_proxy.*REDIRECT'); then
        echo selective=yes
    fi
    if pidof https-dns-proxy >/dev/null &&
       grep -q '^no-resolv$' /var/etc/dnsmasq.conf* 2>/dev/null &&
       grep -Eq '^server=127\\.0\\.0\\.1#505[34]$' /var/etc/dnsmasq.conf* 2>/dev/null; then
        echo doh=yes
    fi
    """
    code, output, _ = ssh.run(command, timeout=8)
    if code != 0:
        raise OSError("Router overview is unavailable.")
    data = dict(line.split("=", 1) for line in output.splitlines() if "=" in line)
    return RouterState(
        data.get("mode", "unknown"), data.get("tunnel", ""), data.get("exit_ip", ""),
        data.get("engine", ""), data.get("proxy_listening") == "yes",
        data.get("selective") == "yes", data.get("doh") == "yes",
    )


def public_ip(version):
    address_class = IPv4Address if version == 4 else IPv6Address
    target = "https://1.1.1.1/cdn-cgi/trace" if version == 4 else "https://[2606:4700:4700::1111]/cdn-cgi/trace"
    curl = Path(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "curl.exe")
    try:
        completed = subprocess.run(
            [str(curl), "-q", "--noproxy", "*", f"-{version}", "--connect-timeout", "4",
             "--max-time", "5", "--fail", "--silent", target],
            capture_output=True, text=True, timeout=7,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if completed.returncode == 0:
            for line in completed.stdout.splitlines():
                if line.startswith("ip="):
                    return str(address_class(line[3:]))
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return None



@dataclass(frozen=True)
class InternetChecks:
    ipv4: str | None
    ipv6: str | None
    dns: bool

    def availability(self):
        return [bool(self.ipv4), bool(self.ipv6), self.dns]


def check_internet(router_host):
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=3) as pool:
        ipv4 = pool.submit(public_ip, 4)
        ipv6 = pool.submit(public_ip, 6)
        dns = pool.submit(router_dns_responds, router_host)
        return InternetChecks(ipv4.result(), ipv6.result(), dns.result())


def route_signature(state):
    return [state.engine, state.selective, state.doh]

def router_dns_responds(router_host):
    """Ask the router explicitly. This does not inspect the PC DNS settings."""
    name = b"\x07example\x03org\x00"
    transaction = secrets.randbits(16)
    query = struct.pack("!6H", transaction, 0x0100, 1, 0, 0, 0) + name + struct.pack("!2H", 1, 1)
    if ":" in router_host:
        family = socket.AF_INET6
    else:
        family = socket.AF_INET
    try:
        with socket.socket(family, socket.SOCK_DGRAM) as client:
            client.settimeout(3)
            client.connect((router_host, 53))
            client.send(query)
            reply = client.recv(4096)
        identifier, flags, questions, answers, _, _ = struct.unpack_from("!6H", reply)
        return (identifier == transaction and flags & 0x8000 != 0 and flags & 0x020F == 0
                and questions == 1 and answers > 0 and reply[12:len(query)] == query[12:])
    except (OSError, struct.error):
        return False
