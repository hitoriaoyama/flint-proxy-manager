"""Bundle the same shell transactions used by the desktop application."""
from pathlib import Path
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app
import auto_failover
import quality_selection

assets = Path(sys.argv[1])
assets.mkdir(parents=True, exist_ok=True)


class Capture:
    def run(self, command, **kwargs):
        self.command = command
        return 0, "xray up", ""

    def run_with_input(self, command, data, **kwargs):
        self.command = command
        return 0, "", ""

    def save(self, name, command=None):
        (assets / (name + ".sh")).write_text(command or self.command, encoding="utf-8", newline="\n")


out = Capture()
auto_failover.active_route(out)
out.save("health")
app.ManagerApp.switch_discord_voice(out, {"protocol": "hysteria2"})
out.save("voice", out.command.replace("flock -n 5", "flock -n 5\ntest ! -e /tmp/flint-full-vpn", 1))
for engine, profile in (("xray", {"protocol": "vless", "outbound": {}}),
                        ("hysteria", {"protocol": "hysteria2", "uri": "hysteria2://example.test"})):
    app.ManagerApp.apply_router_profile(out, engine, "a" * 1234567, original="fixture")
    script = out.command.replace("1234567", "@SIZE@").replace(
        app.hashlib.sha256(b"fixture").hexdigest(), "@SHA@")
    assert "@SIZE@" in script and "@SHA@" in script
    out.save("activate-" + engine, script.replace("flock -n 5",
        "flock -n 5\ntest ! -e /tmp/flint-full-vpn\ntest \"$(cat /opt/proxy-rules/current_engine)\" = @ENGINE@", 1))
    quality_selection._through_profile(out, profile, 39783,
        "-4 --connect-timeout 3 --max-time 4 --fail --silent --output /dev/null "
        "--write-out '%{time_total}' https://1.1.1.1/cdn-cgi/trace", attempts=25, timeout=10)
    out.save("probe-" + engine, out.command.replace("39783", "@PORT@"))

with zipfile.ZipFile(sys.argv[2]) as jar:
    for name in jar.namelist():
        if name.startswith("META-INF/LICENSE"):
            (assets / Path(name).name).write_bytes(jar.read(name))
