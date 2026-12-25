#!/bin/sh
set -eu
tcp=FPM_SELECT_TCP
voice=DISCORD_TPROXY
ports=19294:19344,50000:50100
mark=0x2/0xffffffff
table=200
state=/opt/proxy-rules
exec 7>/tmp/flint-selective.lock
flock -x 7

remove_rules() {
    while iptables -w -t nat -D PREROUTING -i br-lan -p tcp -j "$tcp" 2>/dev/null; do :; done
    while iptables -w -t mangle -D PREROUTING -i br-lan -p udp -j "$voice" 2>/dev/null; do :; done
    while iptables -w -D FORWARD -i br-lan -p udp --dport 443 -m set --match-set ai_proxy dst -m comment --comment fpm-selective -j DROP 2>/dev/null; do :; done
    iptables -w -t nat -F "$tcp" 2>/dev/null || true
    iptables -w -t nat -X "$tcp" 2>/dev/null || true
    iptables -w -t mangle -F "$voice" 2>/dev/null || true
    iptables -w -t mangle -X "$voice" 2>/dev/null || true
    while iptables -w -D INPUT -i br-lan -p tcp --dport 12345 -m conntrack --ctstate DNAT -m comment --comment fpm-selective -j ACCEPT 2>/dev/null; do :; done
    while iptables -w -D INPUT ! -i lo -p tcp --dport 12345 -m comment --comment fpm-selective -j DROP 2>/dev/null; do :; done
    while iptables -w -D INPUT -i br-lan -p udp -m multiport --dports "$ports" -m mark --mark "$mark" -m comment --comment fpm-selective -j ACCEPT 2>/dev/null; do :; done
}

hook_lan() {
    chain_table=$1
    proto=$2
    target=$3
    # Full VPN's ACCEPT bypass must precede selective interception.
    position=$(iptables -w -t "$chain_table" -S PREROUTING |
        awk '/^-A PREROUTING / {n++; if (/-i br-lan .* -j FPM_FULL_VPN$/ || /-i br-lan -j FPM_FULL_VPN$/) {print n+1; exit}}')
    iptables -w -t "$chain_table" -I PREROUTING "${position:-1}" -i br-lan -p "$proto" -j "$target"
}

if [ "${1:-}" = stop ]; then
    remove_rules
    if [ -f /tmp/flint-selective-policy-owned ]; then
        ip -4 rule del priority 110 fwmark "$mark" lookup "$table" 2>/dev/null || true
        ip -4 route del local default dev lo table "$table" 2>/dev/null || true
        rm -f /tmp/flint-selective-policy-owned
    fi
    exit 0
fi

ipset list -n ai_proxy >/dev/null 2>&1 || ipset create ai_proxy hash:ip family inet
engine=$(cat "$state/current_engine")
remove_rules
case "$engine" in
    off)
        iptables -w -I INPUT ! -i lo -p tcp --dport 12345 -m comment --comment fpm-selective -j DROP
        exit 0
        ;;
    hysteria) voice_port=10811 ;;
    xray) voice_port=10054 ;;
    *) exit 1 ;;
esac
iptables -w -I INPUT ! -i lo -p tcp --dport 12345 -m comment --comment fpm-selective -j DROP
if ! netstat -lnt | grep -q ':12345 '; then exit 1; fi

iptables -w -t nat -N "$tcp"
iptables -w -t nat -A "$tcp" -p tcp -m set --match-set ai_proxy dst \
    -m multiport --dports 80,443,2053,2083,2087,2096,8443 -j REDIRECT --to-ports 12345
hook_lan nat tcp "$tcp"
iptables -w -I FORWARD -i br-lan -p udp --dport 443 -m set --match-set ai_proxy dst -m comment --comment fpm-selective -j DROP
iptables -w -I INPUT -i br-lan -p tcp --dport 12345 -m conntrack --ctstate DNAT -m comment --comment fpm-selective -j ACCEPT

# The separate Discord service takes precedence for a manually pinned voice profile.
if ! grep -q '"tag": "bootstrap-discord"' /etc/xray_discord/config.json; then
    if netstat -lnu | grep -q ':10054 '; then voice_port=10054; fi
fi
if ! netstat -lnu | grep -q ":$voice_port "; then exit 0; fi
if ! ip -4 rule show | grep -Eq 'fwmark 0x2(/0xffffffff)? lookup 200([[:space:]]|$)'; then
    test -z "$(ip -4 route show table "$table" 2>/dev/null || true)"
    # Record ownership before the first change so stop can undo a partial start.
    touch /tmp/flint-selective-policy-owned
    ip -4 route add local default dev lo table "$table"
    ip -4 rule add priority 110 fwmark "$mark" lookup "$table"
fi
ip -4 route show table "$table" | grep -q '^local default dev lo'
iptables -w -t mangle -N "$voice"
iptables -w -t mangle -A "$voice" -p udp -m multiport --dports "$ports" \
    -j TPROXY --on-port "$voice_port" --on-ip 127.0.0.1 --tproxy-mark "$mark"
hook_lan mangle udp "$voice"
iptables -w -I INPUT -i br-lan -p udp -m multiport --dports "$ports" -m mark --mark "$mark" -m comment --comment fpm-selective -j ACCEPT
