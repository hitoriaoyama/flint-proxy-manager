#!/bin/sh
# First-time setup for the stock Flint 2 routing stack.
set -eu
umask 077
exec 9>/tmp/flint-bootstrap.lock
flock -n 9 || { echo BUSY; exit 1; }

dir=$(mktemp -d /tmp/flint-bootstrap.XXXXXX)
changed=0
success=0
applied=0
created_set=0
installed=$dir/installed
backup=$dir/dnsmasq.previous
hp_old=
dns_changed=0
cron_changed=0
package_installing=0
new_redsocks=0
cleanup() {
    result=$?
    trap - EXIT
    set +e
    if [ "$success" -ne 1 ] && [ "$changed" -eq 1 ]; then
        if [ "$applied" -eq 1 ]; then
            /bin/sh /opt/proxy-rules/apply.sh stop
        fi
        if [ "$created_set" -eq 1 ]; then ipset destroy ai_proxy 2>/dev/null; fi
        for svc in proxy-rules xray-manual hysteria-manual xray-discord; do
            if grep -Fxq "etc/init.d/$svc" "$installed"; then
                /etc/init.d/"$svc" stop
                /etc/init.d/"$svc" disable
            fi
        done
        if [ -f "$dir/firewall-added" ]; then
            uci -q delete firewall.flint_routing
            uci commit firewall
        fi
        if [ "$cron_changed" -eq 1 ]; then
            if [ -f "$dir/cron.previous" ]; then
                cp -p "$dir/cron.previous" /etc/crontabs/root
            else
                rm -f /etc/crontabs/root
            fi
            /etc/init.d/cron restart 8>&- 9>&-
        fi
        if [ -n "$hp_old" ]; then
            uci set "mtkhnat.global.enable=$hp_old"
            uci commit mtkhnat
            /etc/init.d/mtkhnat restart 9>&-
        fi
        if [ "$dns_changed" -eq 1 ]; then
            if cp -p "$backup" /etc/dnsmasq.conf; then
                /etc/init.d/dnsmasq restart 8>&- 9>&-
            else
                echo "DNS backup: $backup" >&2
                return "$result"
            fi
        fi
        while IFS= read -r path; do rm -f "/$path"; done < "$installed"
    fi
    if [ "$success" -ne 1 ] && [ "$package_installing" -eq 1 ]; then
        if [ "$new_redsocks" -eq 1 ] && [ -x /etc/init.d/redsocks ]; then
            /etc/init.d/redsocks stop
            /etc/init.d/redsocks disable
        fi
        if [ -f "$dir/redsocks.previous" ]; then
            cp -p "$dir/redsocks.previous" /etc/redsocks.conf
        fi
    fi
    cd /
    rm -rf "$dir"
    return "$result"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
fail() { echo "$1"; exit 1; }

[ "$(id -u)" = 0 ] && [ "$(cat /tmp/sysinfo/board_name)" = glinet,gl-mt6000 ] || fail PLATFORM
case "$(cat /etc/glversion):$(uname -m)" in 4.9.*:aarch64) ;; *) fail PLATFORM ;; esac
[ "$(uci -q get network.lan.device)" = br-lan ] || fail PLATFORM
[ ! -e /tmp/flint-full-vpn ] || fail VPN_ACTIVE
for command in iptables iptables-save ip nft fw3 opkg sha256sum curl flock uci conntrack dnsmasq tar netstat nslookup; do
    command -v "$command" >/dev/null || fail PLATFORM
done
[ -c /dev/net/tun ] && command -v wg >/dev/null || fail PLATFORM
dnsmasq -v | grep -qw ipset || fail DNS_SUPPORT
[ -f /etc/dnsmasq.conf ] && [ ! -L /etc/dnsmasq.conf ] || fail DNS_SUPPORT
iptables -w -t mangle -j TPROXY -h >/dev/null 2>&1 || fail PLATFORM
if [ -f /opt/proxy-rules/fpm-bootstrap ]; then
    for path in /opt/proxy-rules/apply.sh /opt/proxy-rules/switch-proxy.sh /opt/proxy-rules/watchdog.sh \
        /etc/init.d/proxy-rules /etc/init.d/xray-manual /etc/init.d/hysteria-manual /etc/init.d/xray-discord; do
        [ -x "$path" ] || fail EXISTING
    done
    echo EXISTS
    exit 0
fi
[ -z "$(uci -q changes firewall)" ] && [ -z "$(uci -q changes mtkhnat)" ] || fail PENDING_UCI
for path in /opt/proxy-rules/apply.sh /opt/proxy-rules/switch-proxy.sh /opt/proxy-rules/current_engine \
    /etc/init.d/proxy-rules /etc/init.d/xray-manual /etc/init.d/hysteria-manual /etc/init.d/xray-discord \
    /etc/xray_manual/config.json /etc/hysteria/config.yaml /etc/xray_discord/config.json \
    /opt/proxy-rules/watchdog.sh; do
    if [ -e "$path" ] || [ -L "$path" ]; then fail EXISTING; fi
done
if uci -q get firewall.flint_routing >/dev/null; then fail EXISTING; fi
if iptables -w -t nat -S FPM_SELECT_TCP >/dev/null 2>&1 ||
   iptables -w -t mangle -S DISCORD_TPROXY >/dev/null 2>&1; then fail EXISTING; fi
if iptables-save | grep -Eq -- '-j (FLOWOFFLOAD|OFFLOAD)'; then fail ACCEL; fi
for port in 10808 10810 12345 10054 10811; do
    if netstat -lntu | awk -v p=":$port" '$4 ~ (p "$") {found=1} END {exit !found}'; then fail PORTS; fi
done

cat > "$dir/payload.tar"
[ "$(sha256sum "$dir/payload.tar" | cut -d ' ' -f1)" = "$1" ] || fail TRANSFER
tar -xf "$dir/payload.tar" -C "$dir"
for path in "$dir"/files/etc/init.d/* "$dir"/files/opt/proxy-rules/*.sh; do
    sh -n "$path" || fail TRANSFER
done
if ! command -v ipset >/dev/null || [ ! -x /usr/sbin/redsocks ] || [ ! -x /etc/init.d/redsocks ]; then
    command -v opkg >/dev/null || fail PACKAGES
    set --
    for package in libevent2-core7 redsocks libmnl0 libipset13 ipset; do
        if ! opkg status "$package" | grep -q '^Status: .* installed'; then
            set -- "$@" "$dir/packages/$package.ipk"
        fi
    done
    if [ "$#" -gt 0 ]; then
        for path in "$@"; do [ -s "$path" ] || fail PACKAGES; done
        opkg --noaction install "$@" >&2 || fail PACKAGES
        if [ -f /etc/redsocks.conf ]; then cp -p /etc/redsocks.conf "$dir/redsocks.previous"; fi
        if [ ! -x /etc/init.d/redsocks ]; then new_redsocks=1; fi
        package_installing=1
        opkg install "$@" 9>&- >&2 || fail PACKAGES
        if [ "$new_redsocks" -eq 1 ]; then
            /etc/init.d/redsocks stop
            /etc/init.d/redsocks disable
        fi
    fi
    command -v ipset >/dev/null && [ -x /usr/sbin/redsocks ] && [ -x /etc/init.d/redsocks ] || fail PACKAGES
fi
[ -f /etc/redsocks.conf ] || fail PACKAGES

[ -x /usr/bin/xray ] && [ -x /usr/bin/hysteria ] || fail CLIENTS
/usr/bin/xray run -test -c "$dir/files/etc/xray_manual/config.json" >/dev/null 2>&1 || fail CLIENTS
/usr/bin/xray run -test -c "$dir/files/etc/xray_discord/config.json" >/dev/null 2>&1 || fail CLIENTS
test "$(df -Pk /overlay | tail -1 | awk '{print $4}')" -ge 2048 || fail PACKAGES

: > "$installed"
changed=1
cd "$dir/files"
for file in etc/init.d/* etc/xray_manual/config.json etc/hysteria/config.yaml etc/xray_discord/config.json \
            opt/proxy-rules/*.sh opt/proxy-rules/current_engine opt/proxy-rules/fpm-bootstrap; do
    [ ! -e "/$file" ] && [ ! -L "/$file" ] || fail EXISTING
    mkdir -p "/${file%/*}"
    echo "$file" >> "$installed"
    cp -p "$file" "/$file"
done
cd /
uci set firewall.flint_routing=include
touch "$dir/firewall-added"
uci set firewall.flint_routing.path=/opt/proxy-rules/apply.sh
uci set firewall.flint_routing.reload=1
uci commit firewall
for svc in xray-manual xray-discord hysteria-manual proxy-rules; do /etc/init.d/"$svc" enable; done

old_hnat=$(uci -q get mtkhnat.global.enable || true)
case "$old_hnat" in
    0) ;;
    1)
        hp_old=$old_hnat
        uci set mtkhnat.global.enable=0
        uci commit mtkhnat
        /etc/init.d/mtkhnat restart 9>&- >&2 || fail ACCEL
        ;;
    *) fail ACCEL ;;
esac
if iptables-save | grep -Eq -- '-j (FLOWOFFLOAD|OFFLOAD)'; then fail ACCEL; fi

# Init files load on boot. The firewall include reinstates the rules after a reload.
if ! ipset list -n ai_proxy >/dev/null 2>&1; then
    ipset create ai_proxy hash:ip family inet || fail RULES
    created_set=1
fi
applied=1
/bin/sh /opt/proxy-rules/apply.sh || fail RULES
exec 8>/tmp/flint-dnsmasq.lock
flock -n 8 || fail DNS_APPLY
cp -p /etc/dnsmasq.conf "$backup"
cp -p "$backup" "$dir/dnsmasq.next"
printf '\n' >> "$dir/dnsmasq.next"
while IFS= read -r line; do
    grep -Fxq "$line" "$backup" || printf '%s\n' "$line" >> "$dir/dnsmasq.next"
done < "$dir/domains"
dnsmasq --test --conf-file="$dir/dnsmasq.next" >&2 || fail DNS_APPLY
stage=$(mktemp /etc/.flint-bootstrap-dns.XXXXXX)
echo "${stage#/}" >> "$installed"
cp -p "$dir/dnsmasq.next" "$stage"
dns_changed=1
mv -f "$stage" /etc/dnsmasq.conf
/etc/init.d/dnsmasq restart 8>&- 9>&- >&2 || fail DNS_APPLY
attempt=0
until /etc/init.d/dnsmasq running; do
    attempt=$((attempt + 1))
    [ "$attempt" -lt 5 ] || fail DNS_APPLY
    sleep 1
done
mkdir -p /etc/crontabs
if ! grep -Fxq '* * * * * /opt/proxy-rules/watchdog.sh' /etc/crontabs/root 2>/dev/null; then
    if [ -f /etc/crontabs/root ]; then cp -p /etc/crontabs/root "$dir/cron.previous"; fi
    cron_changed=1
    printf '\n%s\n' '* * * * * /opt/proxy-rules/watchdog.sh' >> /etc/crontabs/root
    /etc/init.d/cron restart 8>&- 9>&- >&2
fi
success=1
echo READY
