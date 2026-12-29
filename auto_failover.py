"""Cooperative monitoring and bounded probes for selective routing."""

from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import json
import time

from localization import tr
import quality_selection
from routing_bootstrap import PROXY_PORTS


CHECK_SECONDS = 10
RETRY_SECONDS = 15
HOLD_SECONDS = 120
COOLDOWN_SECONDS = 300


def active_route(ssh):
    """Only explicit failures of both independent targets mean a broken tunnel."""
    status, out, _ = ssh.run(f"""
if [ -e /tmp/flint-full-vpn ]; then echo full; exit 0; fi
engine=$(cat /opt/proxy-rules/current_engine) || exit 1
case "$engine" in
    xray) port={PROXY_PORTS['xray']} ;;
    hysteria) port={PROXY_PORTS['hysteria']} ;;
    off) echo off; exit 0 ;;
    *) exit 1 ;;
esac
command -v curl >/dev/null || exit 1
probe() {{
    curl -q -4 --noproxy '' --socks5-hostname "127.0.0.1:$port" --connect-timeout 2 \
        --max-time 3 --silent --output /dev/null --write-out '%{{http_code}}' "$1"
}}
if [ "$(probe https://1.1.1.1/cdn-cgi/trace)" = 200 ] ||
   [ "$(probe https://www.google.com/generate_204)" = 204 ]; then
    echo "$engine up"
else
    echo "$engine down"
fi
""", timeout=10)
    if not status and out.strip() == "full":
        raise RuntimeError(tr("Полный VPN уже запущен или переключается. Проверь состояние и при необходимости сделай откат."))
    if not status and out.strip() == "off":
        return "off", None
    result = out.split()
    if status or len(result) != 2 or result[0] not in PROXY_PORTS or result[1] not in ("up", "down"):
        raise RuntimeError(tr("Не удалось определить состояние сервисов."))
    return result[0], result[1] == "up"


def current_key(ssh, engine):
    """Match configs written by the app without logging or persisting credentials."""
    if engine == "off":
        return None
    try:
        if engine == "hysteria":
            config = ssh.read_file("/etc/hysteria/config.yaml")
            server = next(line[7:] for line in config.splitlines() if line.startswith("server:"))
            value = json.loads(server)
            if not isinstance(value, str) or not value.startswith("hysteria2://"):
                return None
        else:
            status, out, _ = ssh.run("cat /etc/xray_manual/config.json")
            if status:
                return None
            value = json.loads(out)["outbounds"][0]
        return json.dumps(value, sort_keys=True)
    except (ValueError, StopIteration, KeyError, TypeError, IndexError, RuntimeError):
        return None


def parallel_results(items, probe, cancel, tick, *, workers=3):
    """Keep only a few SSH channels open. The caller owns all state and writes."""
    remaining = iter(items)
    pending = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        while not cancel.is_set():
            tick()
            while len(pending) < workers and not cancel.is_set():
                item = next(remaining, None)
                if item is None:
                    break
                key, profile = item
                pending[pool.submit(probe, profile)] = key
            if not pending or cancel.is_set():
                return
            done, _ = wait(pending, timeout=0.5, return_when=FIRST_COMPLETED)
            for future in done:
                if cancel.is_set():
                    return
                yield pending.pop(future), future.result()


class Monitor:
    """All callbacks run on the Auto Select worker, including profile changes."""

    def __init__(self, ssh, cancel, profiles, current, remember, switch, notify):
        self.ssh = ssh
        self.cancel = cancel
        self.profiles = profiles
        self.current = current
        self.remember = remember
        self.switch = switch
        self.notify = notify
        self.ranked = []
        self.failed_until = {}
        self.next_check = 0
        self.hold_until = 0
        self.down = False
        self.engine = None

    def available(self, key):
        return self.failed_until.get(key, 0) <= time.monotonic()

    def check(self, *, force=False):
        if self.cancel.is_set() or (not force and time.monotonic() < self.next_check):
            return
        engine, healthy = active_route(self.ssh)
        if self.cancel.is_set():
            return
        if engine != self.engine or (healthy is False and not self.down):
            self.remember(current_key(self.ssh, engine))
            self.engine = engine
        if healthy is False:
            if not self.down:
                self.notify(tr("Туннель не отвечает. Проверяю резервные серверы…"))
            self.down = True
            if not self.recover() and not self.cancel.is_set():
                self.notify(tr("Резерв пока недоступен. Повтор через {0} с.", RETRY_SECONDS))
        elif self.down and healthy:
            self.down = False
            self.notify(tr("Текущий туннель снова работает."))
        elif healthy is None:
            self.down = False
        self.next_check = time.monotonic() + (RETRY_SECONDS if self.down else CHECK_SECONDS)

    def recover(self):
        profiles = self.profiles()
        old = self.current()
        order = dict.fromkeys([*self.ranked, *profiles])
        keys = [k for k in order if k in profiles and k != old and self.available(k)]
        # If every alternative has failed, retry the least recently failed first.
        if not keys:
            keys = sorted((k for k in profiles if k != old), key=lambda k: self.failed_until.get(k, 0))
        batch = [(key, profiles[key]) for key in keys[:6]]

        def probe(profile):
            return quality_selection.reachable(self.ssh, profile)

        for key, ready in parallel_results(batch, probe, self.cancel, lambda: None, workers=2):
            if self.cancel.is_set():
                return False
            if ready:
                # The outage might have ended while probing the reserves.
                engine, healthy = active_route(self.ssh)
                if self.cancel.is_set() or engine != self.engine:
                    return False
                if healthy:
                    self.down = False
                    self.notify(tr("Текущий туннель снова работает."))
                    return True
                if self.switch(key, profiles[key]):
                    if old is not None:
                        self.failed_until[old] = time.monotonic() + COOLDOWN_SECONDS
                    self.failed_until.pop(key, None)
                    self.hold_until = time.monotonic() + HOLD_SECONDS
                    self.engine = "hysteria" if profiles[key]["protocol"] == "hysteria2" else "xray"
                    self.down = False
                    return True
            self.failed_until[key] = time.monotonic() + COOLDOWN_SECONDS
        return False
