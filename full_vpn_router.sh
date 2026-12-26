#!/bin/sh
# Runtime only. Stock UCI, DNS and proxy configurations stay on disk.
set -eu
state=/tmp/flint-full-vpn
vpn=fpmvpn0
table=21882
priority=15
nft_table=flint_full_vpn
legacy_chain=FPM_FULL_VPN
direct_set=fpm_vpn_direct
direct_mark=0x1000000
direct_priority=14
dns_port=55353
phase=$state/phase
expiry_record=/tmp/flint-full-vpn.expired
expiry_baseline=/tmp/flint-full-vpn.expired-baseline

exec 9>/tmp/flint-full-vpn.lock
flock -x 9

input_rule_exists() {
    # iproute2 appends "[detached]" to a rule whose bridge is down.
    ip -4 rule show | awk -v device="$1" -v table="$table" '
        { for (i=1; i<NF; i++) {
            if ($i=="iif" && $(i+1)==device) input=NR
            if ($i=="lookup" && $(i+1)==table) route=NR
        } }
        input==NR && route==NR {found=1}
        END {exit !found}
    '
}

collect_peer_routes() {
    devices=$(wg show interfaces) || return 1
    for dev in $devices; do
        # Interface names are also used as quoted values in the nftables file.
        case "$dev" in ""|*[!a-zA-Z0-9._-]*) return 1 ;; esac
        [ "$dev" != "$vpn" ] || return 1
        allowed=$(wg show "$dev" allowed-ips) || return 1
        # Reject tunnels advertising a default route or split defaults.
        if printf '%s\n' "$allowed" | cut -f2- |
            grep -Eq '(^|[ ,[:space:]])[^ ,[:space:]]+/(0|1)($|[ ,[:space:]])'; then
            return 1
        fi
        ipv4_routes=$(ip -4 route show table all dev "$dev") || return 1
        ipv6_routes=$(ip -6 route show table all dev "$dev") || return 1
        if printf '%s\n' "$ipv4_routes" "$ipv6_routes" |
            grep -Eq '^(default|[0-9a-fA-F.:]+/(0|1))([[:space:]]|$)'; then
            return 1
        fi
        routes=$(ip -4 route show table main dev "$dev" scope link) || return 1
        printf '%s\n' "$routes" |
            awk -v dev="$dev" '/^[0-9.]+(\/[0-9]+)? / && !seen[$1]++ {print $1, dev}'
    done
}

install_peer_routes() {
    while read -r subnet dev; do
        ip -4 route add "$subnet" dev "$dev" table "$table" || return 1
        printf '        iifname { "br-lan", "br-guest", "br-iot" } oifname "%s" ip daddr %s ct direction reply ct state established,related counter return\n' "$dev" "$subnet"
    done < "$state/peer_routes"
}

peer_routes_healthy() {
    while read -r subnet dev; do
        ip -4 route show table "$table" exact "$subnet" |
            awk -v device="$dev" '{
                for (i=1; i<NF; i++) if ($i=="dev" && $(i+1)==device) found=1
            } END {exit !found}' || return 1
    done < "$state/peer_routes"
}

clear_dns_mappings() {
    for subnet in $(cat "$state/subnets"); do
        for proto in udp tcp; do
            conntrack -D -f ipv4 -p "$proto" --orig-src "$subnet" --dport 53 >/dev/null 2>&1 || true
        done
    done
}

client_running() {
    [ -s "$state/client_pid" ] || return 1
    pid=$(cat "$state/client_pid")
    case "$pid" in ''|*[!0-9]*) return 1 ;; esac
    [ -r "/proc/$pid/cmdline" ] &&
        tr '\000' '\n' < "/proc/$pid/cmdline" | grep -Fxq "$state/profile"
}

hysteria_running() {
    [ -s "$state/backend_pid" ] || return 1
    backend_pid=$(cat "$state/backend_pid")
    case "$backend_pid" in ''|*[!0-9]*) return 1 ;; esac
    [ -r "/proc/$backend_pid/cmdline" ] &&
        tr '\000' '\n' < "/proc/$backend_pid/cmdline" | grep -Fxq "$state/backend.yaml"
}

exception_dns_running() {
    [ -s "$state/dns_pid" ] || return 1
    dns_pid=$(cat "$state/dns_pid")
    case "$dns_pid" in ''|*[!0-9]*) return 1 ;; esac
    [ -r "/proc/$dns_pid/cmdline" ] &&
        tr '\000' '\n' < "/proc/$dns_pid/cmdline" | grep -Fxq "$state/dns.conf"
}

cleanup() {
    set +e
    if [ -f "$state/owned" ]; then
        for dev in $(cat "$state/interfaces"); do
            ip -4 rule del priority "$priority" iif "$dev" lookup "$table" 2>/dev/null
            for kind in nat mangle; do
                iptables -w -t "$kind" -D PREROUTING -i "$dev" -j "$legacy_chain" 2>/dev/null
            done
            iptables -w -D FORWARD -i "$dev" -o "$vpn" -j ACCEPT 2>/dev/null
            iptables -w -D FORWARD -i "$vpn" -o "$dev" -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT 2>/dev/null
            if [ -f "$state/direct_owned" ]; then
                for proto in udp tcp; do
                    iptables -w -D INPUT -i "$dev" -p "$proto" --dport "$dns_port" \
                        -m conntrack --ctstate DNAT --ctorigdstport 53 -j ACCEPT 2>/dev/null
                done
            fi
        done
        iptables -w -t mangle -D FORWARD -o "$vpn" -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --clamp-mss-to-pmtu 2>/dev/null
        for kind in nat mangle; do
            iptables -w -t "$kind" -F "$legacy_chain" 2>/dev/null
            iptables -w -t "$kind" -X "$legacy_chain" 2>/dev/null
        done
        ip -4 rule del priority "$priority" oif "$vpn" lookup "$table" 2>/dev/null
        if [ -f "$state/direct_owned" ]; then
            ip -4 rule del priority "$direct_priority" fwmark "$direct_mark/$direct_mark" lookup main 2>/dev/null
            conntrack -D -f ipv4 --mark "$direct_mark/$direct_mark" >/dev/null 2>&1
            if exception_dns_running; then kill "$dns_pid" 2>/dev/null; fi
            if ipset list -n "$direct_set" >/dev/null 2>&1; then
                ipset destroy "$direct_set" 2>/dev/null || return 1
            fi
        fi
        [ ! -f "$state/subnets" ] || clear_dns_mappings
        # Remove NAT mappings created by this interface before opening direct routing.
        if [ -f "$state/address" ]; then
            conntrack -D -f ipv4 --reply-dst "$(cat "$state/address")" >/dev/null 2>&1
        fi
        if client_running; then kill "$pid" 2>/dev/null; fi
        if hysteria_running; then kill "$backend_pid" 2>/dev/null; fi
        ip link del "$vpn" 2>/dev/null
        ip -4 route flush table "$table" 2>/dev/null
        if nft list table inet "$nft_table" >/dev/null 2>&1; then
            nft delete table inet "$nft_table" || return 1
        fi
    fi
    rm -f "$state/profile" "$state/backend.yaml" "$state/backend_pid" "$state/manage" "$state/phase" "$state/deadline" "$state/baseline" "$state/interfaces" \
          "$state/owned" "$state/token" "$state/filter" "$state/exit_ip" "$state/address" "$state/subnets" "$state/client_pid" "$state/engine" \
          "$state/exceptions" "$state/direct_owned" "$state/dns.conf" "$state/dns_pid" "$state/peer_routes"
    rmdir "$state"
}

healthy() {
    case "$(cat "$state/engine" 2>/dev/null || echo wireguard)" in
        xray) client_running || return 1 ;;
        hysteria) client_running && hysteria_running || return 1 ;;
        wireguard) ;;
        *) return 1 ;;
    esac
    ip -4 route show table "$table" | grep -q "^default dev $vpn" &&
    nft list table inet "$nft_table" >/dev/null 2>&1 &&
    ip link show up dev "$vpn" | grep -q . || return 1
    if [ -s "$state/exceptions" ]; then
        exception_dns_running && ipset list -n "$direct_set" >/dev/null 2>&1 &&
        ip -4 rule show | grep -Fq "fwmark $direct_mark/$direct_mark lookup main" &&
        iptables -w -t mangle -C "$legacy_chain" -m set --match-set "$direct_set" dst \
            -p tcp --syn ! -d 1.1.1.1 -j MARK --set-xmark "$direct_mark/$direct_mark" 2>/dev/null || return 1
        for dev in $(cat "$state/interfaces"); do
            for proto in udp tcp; do
                iptables -w -C INPUT -i "$dev" -p "$proto" --dport "$dns_port" \
                    -m conntrack --ctstate DNAT --ctorigdstport 53 -j ACCEPT 2>/dev/null || return 1
            done
        done
    fi
    for dev in $(cat "$state/interfaces"); do
        input_rule_exists "$dev" &&
        iptables -w -C FORWARD -i "$dev" -o "$vpn" -j ACCEPT 2>/dev/null &&
        iptables -w -t mangle -C PREROUTING -i "$dev" -j "$legacy_chain" 2>/dev/null &&
        iptables -w -t nat -C PREROUTING -i "$dev" -j "$legacy_chain" 2>/dev/null || return 1
    done
    if [ -f "$state/peer_routes" ]; then
        peer_routes_healthy || return 1
    fi
}

case "$1" in
    status)
        if [ ! -f "$phase" ]; then echo incomplete
        elif ! healthy; then echo degraded
        else cat "$phase"
        fi
        exit
        ;;
    confirm)
        read -r uptime _ < /proc/uptime
        [ -r "$state/deadline" ] && [ "${uptime%%.*}" -lt "$(cat "$state/deadline")" ] &&
            [ -f "$phase" ] && [ "$(cat "$phase")" = pending ] &&
            [ "$(cat "$state/token")" = "$2" ] && healthy || { echo CHANGED; exit 1; }
        echo active > "$phase"
        exit
        ;;
    stop)
        cleanup
        exit $?
        ;;
    expire)
        if [ -f "$phase" ] && [ "$(cat "$phase")" = pending ] &&
           [ "$(cat "$state/token")" = "$2" ]; then
            umask 077
            rm -f "$expiry_baseline"
            if [ -f "$state/baseline" ]; then
                cp "$state/baseline" "$expiry_baseline"
            fi
            if cleanup; then
                printf '%s\n' "$2" > "$expiry_record"
            else
                exit 1
            fi
        fi
        exit 0
        ;;
    start) ;;
    *) exit 1 ;;
esac

trap 'result=$?; if [ "$result" -ne 0 ]; then cleanup; fi' EXIT
trap 'exit 1' HUP INT TERM
preflight() { echo PREFLIGHT; exit 1; }

[ "$(cat /tmp/sysinfo/board_name)" = glinet,gl-mt6000 ] || preflight
case "$(cat /etc/glversion)" in 4.9.*) ;; *) preflight ;; esac
for cmd in ip wg nft iptables iptables-save uci curl conntrack; do command -v "$cmd" >/dev/null || preflight; done
[ "$(uci -q get mtkhnat.global.enable || echo unknown)" = 0 ] || preflight
if ! collect_peer_routes > "$state/peer_routes"; then echo WG_CONFLICT; exit 1; fi
ip -br link show | grep -Eq '^tun[0-9]|^ovpn' && preflight
command -v pgrep >/dev/null && pgrep -x openvpn >/dev/null && preflight
iptables-save | grep -Eq -- '-j (FLOWOFFLOAD|OFFLOAD)' && preflight
ip -4 rule show | grep -Eq "^$priority:" && preflight
[ -z "$(ip -4 route show table "$table" 2>/dev/null || true)" ] || preflight
ip link show "$vpn" >/dev/null 2>&1 && preflight
nft list table inet "$nft_table" >/dev/null 2>&1 && preflight
for kind in nat mangle; do
    iptables -w -t "$kind" -S "$legacy_chain" >/dev/null 2>&1 && preflight
done
if [ -s "$state/exceptions" ]; then
    command -v ipset >/dev/null && command -v dnsmasq >/dev/null || preflight
    ipset list -n "$direct_set" >/dev/null 2>&1 && preflight
    ip -4 rule show | grep -Eq "^$direct_priority:" && preflight
fi

# Include all stock local networks even when the guest and IoT bridges are down.
: > "$state/interfaces"
for zone in lan guest iot; do
    dev=$(uci -q get "network.$zone.device") || preflight
    [ "$dev" = "br-$zone" ] || preflight
    echo "$dev" >> "$state/interfaces"
done
test "$(wc -l < "$state/interfaces")" -eq 3 || preflight

token=$2
address=$3
dns=$4
mtu=$5
engine=$6
printf '%s\n' "$token" > "$state/token"
printf '%s\n' "${address%/*}" > "$state/address"
printf '%s\n' "$engine" > "$state/engine"
touch "$state/owned"

case "$engine" in
    wireguard)
        ip link add "$vpn" type wireguard
        wg setconf "$vpn" "$state/profile" 2>/dev/null
        ip -4 addr add "$address" dev "$vpn"
        ;;
    hysteria|xray)
        [ -c /dev/net/tun ] && [ -x /usr/bin/xray ] || preflight
        if [ "$engine" = hysteria ]; then
            [ -x /usr/bin/hysteria ] || preflight
            socks_port=$7
            if netstat -lnt | grep -q ":$socks_port "; then
                echo BACKEND_PORT; exit 1
            fi
            (
                trap '' HUP
                exec 9>&-
                exec /usr/bin/hysteria client -c "$state/backend.yaml"
            ) </dev/null >/dev/null 2>&1 &
            printf '%s\n' "$!" > "$state/backend_pid"
            attempt=0
            until netstat -lnt | grep -q "127.0.0.1:$socks_port "; do
                if ! kill -0 "$!" 2>/dev/null || [ "$attempt" -ge 10 ]; then
                    echo ENGINE; exit 1
                fi
                sleep 1
                attempt=$((attempt + 1))
            done
            rm -f "$state/backend.yaml"
        fi
        # Xray owns the interface, and the manager owns its routing.
        (
            trap '' HUP
            exec 9>&-
            exec /usr/bin/xray run -format json -c "$state/profile"
        ) </dev/null >/dev/null 2>&1 &
        printf '%s\n' "$!" > "$state/client_pid"
        attempt=0
        while ! ip link show up dev "$vpn" 2>/dev/null | grep -q .; do
            if ! kill -0 "$!" 2>/dev/null || [ "$attempt" -ge 15 ]; then
                echo ENGINE; exit 1
            fi
            sleep 1
            attempt=$((attempt + 1))
        done
        ip -4 addr add "$address" dev "$vpn"
        ;;
    *) preflight ;;
esac
ip -4 addr show dev "$vpn" | grep -Fq "inet $address " || { echo ENGINE; exit 1; }
rm -f "$state/profile"
ip link set dev "$vpn" mtu "$mtu" up
ip -4 route add unreachable default metric 42700 table "$table"
ip -4 route add default dev "$vpn" metric 10 table "$table"
ip -4 rule add priority "$priority" oif "$vpn" lookup "$table"
ip -4 route get 1.1.1.1 oif "$vpn" | grep -q "dev $vpn" || preflight

# Verify a real TLS connection before changing any client routes.
curl -q -4 --noproxy '*' --interface "$vpn" --connect-timeout 8 --max-time 12 \
    --fail --silent https://1.1.1.1/cdn-cgi/trace |
    awk -F= '/^ip=[0-9.]+$/ {print $2}' > "$state/exit_ip"
[ -s "$state/exit_ip" ] || { echo PROBE; exit 1; }

dns_target="dnat ip to $dns"
direct_forward=""
direct_input=""
restore_direct_mark=""
if [ -s "$state/exceptions" ]; then
    exceptions_failed() { echo EXCEPTIONS; exit 1; }
    ip -4 route get "$dns" oif "$vpn" | grep -q "dev $vpn" || exceptions_failed
    ipset create "$direct_set" hash:ip family inet timeout 600 || exceptions_failed
    touch "$state/direct_owned"
    cat > "$state/dns.conf" <<EOF
port=$dns_port
no-resolv
no-hosts
server=$dns@$vpn
max-ttl=300
max-cache-ttl=300
EOF
    while IFS= read -r domain || [ -n "$domain" ]; do
        printf 'ipset=/%s/%s\n' "$domain" "$direct_set" >> "$state/dns.conf"
    done < "$state/exceptions"
    dnsmasq --test -C "$state/dns.conf" >&2 || exceptions_failed
    (
        trap '' HUP
        exec 9>&-
        exec dnsmasq --keep-in-foreground -C "$state/dns.conf" --pid-file="$state/dns_pid"
    ) </dev/null >/dev/null 2>&1 &
    printf '%s\n' "$!" > "$state/dns_pid"
    sleep 1
    exception_dns_running || exceptions_failed
    ip -4 rule add priority "$direct_priority" fwmark "$direct_mark/$direct_mark" lookup main || exceptions_failed
    dns_target="redirect to :$dns_port"
    wan_dev=$(ip -4 route get 1.1.1.1 | awk 'NR == 1 {for (i=1; i<NF; i++) if ($i == "dev") {print $(i+1); exit}}')
    case "$wan_dev" in ""|*[!a-zA-Z0-9._-]*) exceptions_failed ;; esac
    direct_forward="iifname { \"br-lan\", \"br-guest\", \"br-iot\" } oifname \"$wan_dev\" meta nfproto ipv4 meta mark & $direct_mark != 0 counter return"
    direct_input="
        iifname { \"br-lan\", \"br-guest\", \"br-iot\" } meta nfproto ipv4 ct status dnat meta l4proto { tcp, udp } th dport $dns_port return
        tcp dport $dns_port drop
        udp dport $dns_port drop"
    restore_direct_mark="
    chain restore_direct_mark {
        type filter hook prerouting priority -145; policy accept;
        iifname { \"br-lan\", \"br-guest\", \"br-iot\" } meta nfproto ipv4 ct direction original meta mark & $direct_mark != 0 ct mark set ct mark | $direct_mark
        iifname { \"br-lan\", \"br-guest\", \"br-iot\" } meta nfproto ipv4 ct direction original ct mark & $direct_mark != 0 meta mark set meta mark | $direct_mark
    }"
fi

# Only replies to peer-initiated connections are allowed past the VPN filter.
# Existing firewall policy still decides which connections may cross those interfaces.
peer_forward=$(install_peer_routes) || preflight

# nft chains have separate ownership and survive a firewall3 reload.
# Legacy ACCEPTs cannot override a drop in this forwarding hook.
cat > "$state/filter" <<EOF
table inet $nft_table {
    $restore_direct_mark
    chain forward {
        type filter hook forward priority -25; policy accept;
        iifname { "br-lan", "br-guest", "br-iot" } oifname { "br-lan", "br-guest", "br-iot" } return
        iifname { "br-lan", "br-guest", "br-iot" } meta nfproto ipv6 counter drop
        $peer_forward
        $direct_forward
        iifname { "br-lan", "br-guest", "br-iot" } oifname != "$vpn" counter drop
    }
    chain input {
        type filter hook input priority -25; policy accept;
        iifname "$vpn" ct state new counter drop
        $direct_input
        iifname { "br-lan", "br-guest", "br-iot" } udp dport 53 counter drop
        iifname { "br-lan", "br-guest", "br-iot" } tcp dport 53 counter drop
        iifname { "br-lan", "br-guest", "br-iot" } ct status dnat counter drop
        iifname { "br-lan", "br-guest", "br-iot" } meta mark & 0x2 != 0 counter drop
    }
    chain dns_redirect {
        type nat hook prerouting priority -105; policy accept;
        iifname { "br-lan", "br-guest", "br-iot" } meta nfproto ipv4 udp dport 53 $dns_target
        iifname { "br-lan", "br-guest", "br-iot" } meta nfproto ipv4 tcp dport 53 $dns_target
    }
    chain tunnel_snat {
        type nat hook postrouting priority 95; policy accept;
        oifname "$vpn" meta nfproto ipv4 masquerade
    }
}
EOF
nft -c -f "$state/filter" || preflight

# Arm rollback before changing client traffic. The guard releases the lock
# and survives the management SSH connection closing.
read -r uptime _ < /proc/uptime
echo "$((${uptime%%.*} + 90))" > "$state/deadline"
echo pending > "$phase"
(
    trap '' HUP
    exec 9>&-
    sleep 90
    if [ -x "$state/manage" ]; then /bin/sh "$state/manage" expire "$token"; fi
) </dev/null >/dev/null 2>&1 &
nft -f "$state/filter"

for kind in nat mangle; do
    iptables -w -t "$kind" -N "$legacy_chain"
    if [ "$kind" = mangle ] && [ -f "$state/direct_owned" ]; then
        iptables -w -t mangle -A "$legacy_chain" -m set --match-set "$direct_set" dst \
            -p tcp --syn ! -d 1.1.1.1 -j MARK --set-xmark "$direct_mark/$direct_mark"
        iptables -w -t mangle -A "$legacy_chain" -m set --match-set "$direct_set" dst \
            ! -p tcp ! -d 1.1.1.1 -m conntrack --ctstate NEW -j MARK --set-xmark "$direct_mark/$direct_mark"
    fi
    iptables -w -t "$kind" -A "$legacy_chain" -j ACCEPT
done

# Copy only directly connected local routes. The existing firewall still
# controls forwarding between the local networks.
: > "$state/subnets"
for dev in $(cat "$state/interfaces"); do
    if ip link show "$dev" >/dev/null 2>&1; then
        ip -4 route show table main dev "$dev" scope link |
            awk '/^[0-9.]+\/[0-9]+ / {print $1}' |
            while read -r subnet; do
                ip -4 route add "$subnet" dev "$dev" table "$table"
                echo "$subnet" >> "$state/subnets"
            done
    fi
done
iptables -w -t mangle -I FORWARD 1 -o "$vpn" -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --clamp-mss-to-pmtu
for dev in $(cat "$state/interfaces"); do
    iptables -w -t mangle -I PREROUTING 1 -i "$dev" -j "$legacy_chain"
    iptables -w -t nat -I PREROUTING 1 -i "$dev" -j "$legacy_chain"
    ip -4 rule add priority "$priority" iif "$dev" lookup "$table"
    iptables -w -I FORWARD 1 -i "$dev" -o "$vpn" -j ACCEPT
    iptables -w -I FORWARD 1 -i "$vpn" -o "$dev" -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
    if [ -f "$state/direct_owned" ]; then
        for proto in udp tcp; do
            iptables -w -I INPUT 1 -i "$dev" -p "$proto" --dport "$dns_port" \
                -m conntrack --ctstate DNAT --ctorigdstport 53 -j ACCEPT
        done
    fi
done

clear_dns_mappings
cat "$state/exit_ip"
