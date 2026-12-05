"""Rank proxy profiles using recent HTTPS transfer measurements."""

from collections import deque
from dataclasses import dataclass
import json
import math
import secrets
from statistics import median

SAMPLE_BYTES = 2_000_000
HISTORY_LENGTH = 5
MIN_ADVANTAGE = 0.15
REQUIRED_ROUNDS = 2


@dataclass(frozen=True)
class Sample:
    latency_ms: float
    mbps: float


def measure(ssh, profile):
    """Use a temporary SOCKS client on Flint for the same HTTPS test on every protocol."""
    port = 24000 + secrets.randbelow(12000)
    if profile["protocol"] == "hysteria2":
        config = {"server": profile["uri"], "socks5": {"listen": f"127.0.0.1:{port}"}}
        start = '/usr/bin/hysteria client -c "$dir/profile.json"'
    else:
        config = {
            "log": {"loglevel": "warning"},
            "inbounds": [{"listen": "127.0.0.1", "port": port, "protocol": "socks",
                          "settings": {"auth": "noauth", "udp": False}}],
            "outbounds": [profile["outbound"]],
        }
        start = '/usr/bin/xray run -format json -c "$dir/profile.json"'

    script = f"""
set -eu
umask 077
dir=$(mktemp -d /tmp/flint-quality.XXXXXX)
pid=
cleanup() {{
    if [ -n "$pid" ]; then kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; fi
    rm -f "$dir/profile.json"
    rmdir "$dir"
}}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
cat > "$dir/profile.json"
if netstat -lnt | grep -q ':{port} '; then exit 1; fi
{start} </dev/null >/dev/null 2>&1 & pid=$!
tries=0
while ! netstat -lnt | grep -q '127.0.0.1:{port} '; do
    kill -0 "$pid" 2>/dev/null
    tries=$((tries+1))
    [ "$tries" -lt 6 ] || exit 1
    sleep 1
done
curl -q --noproxy '' --socks5-hostname 127.0.0.1:{port} --connect-timeout 5 --max-time 12 \
  --max-filesize {SAMPLE_BYTES} --fail --silent --output /dev/null \
  --write-out '%{{size_download}} %{{time_appconnect}} %{{time_starttransfer}} %{{time_total}}' \
  'https://speed.cloudflare.com/__down?bytes={SAMPLE_BYTES}'
"""
    code, output, _ = ssh.run_with_input(script, json.dumps(config).encode("utf-8"), timeout=24)
    if code != 0:
        return None
    try:
        count, latency, first, total = map(float, output.split())
        if not all(map(math.isfinite, (count, latency, first, total))):
            return None
        if count != SAMPLE_BYTES or not 0 < latency <= first < total:
            return None
        mbps = min(1000, count * 8 / (total - first) / 1_000_000)
        return Sample(latency * 1000, mbps)
    except ValueError:
        return None


class QualitySelection:
    """Track successful transfers and require a repeated reason to switch."""

    def __init__(self):
        self.history = {}
        self.challenger = None
        self.rounds = 0
        self.rotation = 0

    def shortlist(self, delays, current):
        ranked = sorted(delays, key=delays.get)
        picked = list(dict.fromkeys(ranked[:3] + ([current] if current is not None else [])))
        if self.challenger in delays and self.challenger not in picked:
            picked.append(self.challenger)
        remaining = [key for key in ranked if key not in picked]
        if remaining and len(picked) < 5:
            picked.append(remaining[self.rotation % len(remaining)])
            self.rotation += 1
        return picked

    def record(self, samples):
        for key, sample in samples.items():
            self.history.setdefault(key, deque(maxlen=HISTORY_LENGTH)).append(sample)

    def metrics(self, key):
        recent = self.history[key]
        good = [sample for sample in recent if sample is not None]
        if not good:
            return None
        speed = median(sample.mbps for sample in good)
        latency = median(sample.latency_ms for sample in good)
        failures = len(recent) - len(good)
        # Throughput has diminishing returns. Repeated failure is expensive.
        score = math.log1p(speed) / (1 + latency / 250) * (len(good) / len(recent)) ** 2
        return speed, latency, failures, len(recent), score

    def choose(self, current, samples):
        self.record(samples)
        good = [key for key, value in samples.items() if value is not None]
        best = max(good, key=lambda key: self.metrics(key)[-1], default=None)
        if best is not None and current is not None and samples.get(current) is not None:
            current_score = self.metrics(current)[-1]
            if best == current or self.metrics(best)[-1] < current_score * (1 + MIN_ADVANTAGE):
                best = None
        if best is None:
            self.challenger = None
            self.rounds = 0
        elif best == self.challenger:
            self.rounds += 1
        else:
            self.challenger = best
            self.rounds = 1
        return best
