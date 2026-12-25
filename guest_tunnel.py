"""Build standalone TUN client configurations for a guest OS."""

from copy import deepcopy
from ipaddress import ip_address
from urllib.parse import parse_qsl, urlsplit

from localization import tr


def build_guest_config(profile, guest_os, server_ip=""):
    if guest_os not in {"windows", "linux"}:
        raise ValueError(tr("Для экспорта выбери Windows или Linux."))
    if profile["protocol"] == "hysteria2":
        return _hysteria_config(profile["uri"], server_ip)
    if profile["protocol"] == "http":
        raise ValueError(tr("HTTP-прокси не поддерживает UDP. Выбери другой сервер для виртуальной машины."))
    outbound = deepcopy(profile["outbound"])
    outbound["tag"] = "proxy"
    settings = {
        "name": "FlintGuest",
        "mtu": 1400,
        "gateway": ["198.18.0.1/30", "fd00:198:18::1/126"],
        "autoSystemRoutingTable": ["0.0.0.0/0", "::/0"],
        "autoOutboundsInterface": "auto",
    }
    if guest_os == "windows":
        settings.update(dns=["1.1.1.1"], autoSystemWfpBlockLeak=["dns", "allexceptlan", "misconfigtun"])
    else:
        settings["autoSystemDnsToGateway"] = True
    return {
        "log": {"loglevel": "warning"},
        "dns": {"servers": ["https://1.1.1.1/dns-query"], "tag": "guest-doh"},
        "inbounds": [{"tag": "guest-tun", "protocol": "tun", "settings": settings}],
        "outbounds": [outbound, {"tag": "guest-dns", "protocol": "dns"}],
        "routing": {"rules": [
            {"type": "field", "inboundTag": ["guest-tun"], "port": "53", "outboundTag": "guest-dns"},
            {"type": "field", "inboundTag": ["guest-doh"], "outboundTag": "proxy"},
        ]},
    }


def _hysteria_config(uri, server_ip):
    parsed = urlsplit(uri)
    try:
        address = ip_address(server_ip.strip() or parsed.hostname or "")
        if address.is_unspecified or address.is_loopback or address.is_multicast or getattr(address, "scope_id", None):
            raise ValueError
    except ValueError:
        raise ValueError(tr("Укажи реальный IPv4 или IPv6 адрес именно этого сервера Hysteria 2.")) from None

    # Keep URI auth, port hopping and transport options. Preserve the TLS hostname
    # when replacing a domain with the selected address for the bootstrap route.
    userinfo, separator, authority = parsed.netloc.rpartition("@")
    if authority.startswith("["):
        port_suffix = authority.partition("]")[2]
    else:
        port_suffix = authority[len(authority.split(":", 1)[0]):]
    host = f"[{address}]" if address.version == 6 else str(address)
    server_uri = parsed._replace(netloc=userinfo + separator + host + port_suffix, fragment="").geturl()
    config = {"server": server_uri}
    if not any(key == "sni" and value for key, value in parse_qsl(parsed.query)):
        config["tls"] = {"sni": parsed.hostname}
    route = {"ipv4": ["0.0.0.0/0"], "ipv6": ["::/0"]}
    route[f"ipv{address.version}Exclude"] = [f"{address}/{address.max_prefixlen}"]
    config["tun"] = {
        "name": "FlintGuest",
        "mtu": 1400,
        "address": {"ipv4": "198.18.0.1/30", "ipv6": "fd00:198:18::1/126"},
        "route": route,
    }
    return config
