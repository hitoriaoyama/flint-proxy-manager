#!/bin/sh
set -eu
state=/opt/proxy-rules
exec 6>/tmp/flint-selective-switch.lock
flock -x 6
case "$1" in
    xray) port=10808 ;;
    hysteria) port=10810 ;;
    *) exit 1 ;;
esac
previous=$(cat "$state/current_engine")
discord_started=0
enabled_redsocks=0
attempt=0
until netstat -lnt | grep -q ":$port "; do
    attempt=$((attempt + 1))
    [ "$attempt" -lt 5 ]
    sleep 1
done
test "$(curl -q -4 --noproxy '' --socks5-hostname "127.0.0.1:$port" --connect-timeout 5 --max-time 9 \
    --fail --silent https://1.1.1.1/cdn-cgi/trace | grep -c '^ip=')" -eq 1 || exit 1
dir=$(mktemp -d "$state/.switch.XXXXXX")
cleanup() {
    result=$?
    trap - EXIT
    set +e
    if [ "$result" -ne 0 ] && [ -f "$dir/redsocks" ]; then
        restored=1
        cp -p "$dir/redsocks" /etc/redsocks.conf || restored=0
        printf '%s\n' "$previous" > "$state/current_engine" || restored=0
        if [ "$discord_started" -eq 1 ]; then /etc/init.d/xray-discord stop 5>&- 6>&- >&2 || restored=0; fi
        if [ "$enabled_redsocks" -eq 1 ]; then /etc/init.d/redsocks disable 5>&- 6>&- >&2 || restored=0; fi
        if [ "$previous" = off ]; then
            /etc/init.d/redsocks stop 5>&- 6>&- >&2 || restored=0
        else
            /etc/init.d/redsocks restart 5>&- 6>&- >&2 || restored=0
        fi
        /bin/sh "$state/apply.sh" >&2 || restored=0
        if [ "$restored" -eq 0 ]; then
            echo ROUTE_ROLLBACK_FAILED
            return "$result"
        fi
        echo ROUTE_RESTORED
    fi
    rm -f "$dir/redsocks" "$dir/next"
    rmdir "$dir"
    return "$result"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
cp -p /etc/redsocks.conf "$dir/redsocks"
cp -p "$dir/redsocks" "$dir/next"
sed "/^redsocks {/,/^}/{
    s/^\([[:space:]]*\)local_ip[[:space:]]*=[[:space:]]*[^;]*;/\1local_ip = 0.0.0.0;/
    s/^\([[:space:]]*\)local_port[[:space:]]*=[[:space:]]*[0-9]*;/\1local_port = 12345;/
    s/^\([[:space:]]*\)ip[[:space:]]*=[[:space:]]*[^;]*;/\1ip = 127.0.0.1;/
    s/^\([[:space:]]*\)port[[:space:]]*=[[:space:]]*[0-9]*;/\1port = $port;/
    s/^\([[:space:]]*\)type[[:space:]]*=[[:space:]]*[^;]*;/\1type = socks5;/
    /^[[:space:]]*\(login\|password\)[[:space:]]*=/d
}" "$dir/redsocks" > "$dir/next"
/usr/sbin/redsocks -t -c "$dir/next" >/dev/null 2>&1
mv -f "$dir/next" /etc/redsocks.conf
/etc/init.d/redsocks restart 5>&- 6>&- >&2
attempt=0
until netstat -lnt | grep -q ':12345 '; do
    attempt=$((attempt + 1))
    [ "$attempt" -lt 4 ]
    sleep 1
done
printf '%s\n' "$1" > "$state/current_engine"
if [ "$previous" = off ]; then
    discord_started=1
    /etc/init.d/xray-discord start 5>&- 6>&- >&2
    for attempt in 1 2 3 4; do
        netstat -lnu | grep -q ':10054 ' && break
        sleep 1
    done
fi
if ! /etc/init.d/redsocks enabled; then
    enabled_redsocks=1
    /etc/init.d/redsocks enable
fi
/bin/sh "$state/apply.sh"
