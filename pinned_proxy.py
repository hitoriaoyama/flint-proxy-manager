"""Forward a local SOCKS5 TCP listener to an independent client on Flint."""
import base64
import json
import select
import socketserver
import threading

from localization import tr


class PinnedProxy:
    def __init__(self, transport, profile):
        remote_port = 19883
        if profile.get("protocol") == "hysteria2":
            config = {"server": profile["uri"], "socks5": {"listen": f"127.0.0.1:{remote_port}"}}
            program = '/usr/bin/hysteria client -c "$cfg"'
        else:
            config = {"inbounds": [{"listen": "127.0.0.1", "port": remote_port, "protocol": "socks",
                                    "settings": {"auth": "noauth", "udp": False}}],
                      "outbounds": [profile["outbound"]]}
            program = '/usr/bin/xray run -format json -c "$cfg"'

        stop = self.stop = threading.Event()
        class Forward(socketserver.BaseRequestHandler):
            def handle(handler):
                try:
                    with transport.open_channel("direct-tcpip", ("127.0.0.1", remote_port),
                                                handler.client_address, timeout=8) as channel:
                        channel.settimeout(10)
                        handler.request.settimeout(10)
                        while not stop.is_set():
                            ready, _, _ = select.select([handler.request, channel], [], [], 0.5)
                            for source in ready:
                                data = source.recv(32768)
                                if not data:
                                    return
                                target = channel if source is handler.request else handler.request
                                target.sendall(data)
                except (EOFError, OSError):
                    return

        self.server = socketserver.ThreadingTCPServer(("127.0.0.1", 19882), Forward)
        self.server.daemon_threads = True
        self.session = None
        try:
            self.session = transport.open_session(timeout=8)
            self.session.settimeout(12)
            script = (
                'umask 077; dir=$(mktemp -d /tmp/flint-pinned.XXXXXX) || exit 1; cfg="$dir/config.json"\n'
                'pid=; trap \'[ -z "$pid" ] || kill "$pid" 2>/dev/null; rm -f "$cfg"; rmdir "$dir"\' EXIT\n'
                'IFS= read -r encoded && printf %s "$encoded" | base64 -d > "$cfg" || exit 1\n'
                f"netstat -lnt | grep -q ':{remote_port} ' && exit 1\n"
                f'{program} </dev/null >/dev/null 2>&1 & pid=$!\n'
                'i=0; while [ "$i" -lt 5 ]; do sleep 1; kill -0 "$pid" || exit 1; '
                f"if netstat -lnt | grep -q '127.0.0.1:{remote_port} '; then "
                'echo READY; read -r end; exit; fi; i=$((i+1)); done; exit 1'
            )
            self.session.exec_command(script)
            self.session.sendall(base64.b64encode(json.dumps(config).encode()) + b"\n")
            if self.session.makefile("rb").readline().strip() != b"READY":
                raise RuntimeError(tr("Не удалось запустить отдельный прокси на роутере. Проверь профиль и порт 19883."))
            threading.Thread(target=self.server.serve_forever, daemon=True).start()
        except BaseException:
            if self.session:
                self.session.close()
            self.server.server_close()
            raise

    def close(self):
        self.stop.set()
        self.server.shutdown()
        self.server.server_close()
        self.session.close()
