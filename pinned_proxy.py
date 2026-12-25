"""Run an independent SOCKS5 proxy on Flint and forward local TCP connections."""

import base64
import json
import os
from pathlib import Path
import shlex
import socket
import socketserver
import subprocess
import threading

from paramiko import SSHException

from localization import tr

LOCAL_PORT = 19882
REMOTE_PORT = 19883
LOOPBACK = "127.0.0.1"
DOWNLOAD_BYTES = 8_000_000


def _relay(source, destination, stop, shutdown_write, abort):
    try:
        while not stop.is_set():
            try:
                data = source.recv(65536)
            except TimeoutError:
                continue
            if not data:
                shutdown_write()
                return
            destination.sendall(data)
    except (OSError, EOFError, SSHException):
        abort()


class PinnedProxy:
    def __init__(self, transport, profile):
        if profile.get("protocol") == "hysteria2":
            config = {"server": profile["uri"], "socks5": {"listen": f"{LOOPBACK}:{REMOTE_PORT}"}}
            program = '/usr/bin/hysteria client -c "$cfg"'
        else:
            config = {"log": {"loglevel": "warning"},
                      "inbounds": [{"listen": LOOPBACK, "port": REMOTE_PORT, "protocol": "socks",
                                    "settings": {"auth": "noauth", "udp": False}}],
                      "outbounds": [profile["outbound"]]}
            program = '/usr/bin/xray run -format json -c "$cfg"'

        self.transport = transport
        stop = self.stop = threading.Event()
        self.clients = set()
        self.clients_lock = threading.Lock()
        clients, clients_lock = self.clients, self.clients_lock

        class Forward(socketserver.BaseRequestHandler):
            def handle(handler):
                client = handler.request
                with clients_lock:
                    if stop.is_set():
                        return
                    clients.add(client)
                try:
                    client.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                    with transport.open_channel("direct-tcpip", (LOOPBACK, REMOTE_PORT),
                                                handler.client_address, timeout=8) as channel:
                        if stop.is_set():
                            return
                        channel.settimeout(8)
                        client.settimeout(8)

                        def abort():
                            channel.close()
                            try:
                                client.shutdown(socket.SHUT_RDWR)
                            except OSError:
                                pass

                        # Keep draining downloads while an upload is blocked by SSH flow control.
                        upload = threading.Thread(target=_relay, args=(
                            client, channel, stop, channel.shutdown_write, abort), daemon=True)
                        upload.start()
                        try:
                            _relay(channel, client, stop, lambda: client.shutdown(socket.SHUT_WR), abort)
                            while upload.is_alive() and not stop.is_set():
                                upload.join(0.25)
                        finally:
                            abort()
                except (OSError, EOFError, SSHException):
                    return
                finally:
                    with clients_lock:
                        clients.discard(client)

        self.server = socketserver.ThreadingTCPServer((LOOPBACK, LOCAL_PORT), Forward)
        self.server.daemon_threads = True
        self.session = None
        try:
            self.session = transport.open_session(timeout=8)
            self.session.settimeout(12)
            script = (
                'umask 077; dir=$(mktemp -d /tmp/flint-pinned.XXXXXX) || exit 1; cfg="$dir/config.json"\n'
                'pid=; guard=\n'
                'cleanup() { [ -z "$guard" ] || kill "$guard" 2>/dev/null; '
                '[ -z "$pid" ] || kill "$pid" 2>/dev/null; rm -f "$cfg" "$dir/client.log"; rmdir "$dir"; }\n'
                'trap cleanup EXIT; trap "exit 1" HUP INT TERM\n'
                'IFS= read -r encoded && printf %s "$encoded" | base64 -d > "$cfg" || exit 1\n'
                f"if netstat -lnt | grep -q ':{REMOTE_PORT} '; then echo PORT; exit 1; fi\n"
                f'{program} </dev/null >"$dir/client.log" 2>&1 & pid=$!\n'
                'i=0; while [ "$i" -lt 9 ]; do sleep 1; '
                'if ! kill -0 "$pid" 2>/dev/null; then '
                'if grep -Eqi "timeout|no recent network activity" "$dir/client.log"; then echo TIMEOUT; else echo FAILED; fi; '
                'exit 1; fi; '
                f"if netstat -lnt | grep -q '{LOOPBACK}:{REMOTE_PORT} '; then break; fi; i=$((i+1)); done\n"
                'if [ "$i" -ge 9 ]; then echo TIMEOUT; exit 1; fi\n'
                # The shell exits when the proxy dies, and the proxy exits when SSH input closes.
                'exec 3<&0\n'
                '( IFS= read -r end <&3; kill "$pid" 2>/dev/null ) & guard=$!\n'
                'printf "READY\\n"; wait "$pid"\n'
            )
            self.session.exec_command(script)
            self.session.sendall(base64.b64encode(json.dumps(config).encode()) + b"\n")
            with self.session.makefile("rb") as stream:
                status = stream.readline().strip()
            if status != b"READY":
                if status == b"PORT":
                    raise RuntimeError(tr("Порт 19883 на роутере уже занят."))
                if status == b"TIMEOUT":
                    raise RuntimeError(tr("Отдельный прокси не успел подключиться к выбранному серверу."))
                raise RuntimeError(tr("Отдельный прокси завершился при запуске. Проверь профиль сервера."))
            threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True).start()
        except BaseException:
            if self.session:
                self.session.close()
            self.server.server_close()
            raise

    def is_active(self):
        return (not self.stop.is_set() and self.transport.is_active()
                and not self.session.closed and not self.session.exit_status_ready())

    def connection_count(self):
        with self.clients_lock:
            return len(self.clients)

    def close(self):
        self.stop.set()
        with self.clients_lock:
            clients = tuple(self.clients)
        for client in clients:
            try:
                client.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        try:
            self.session.shutdown_write()
        except (OSError, EOFError, SSHException):
            pass
        self.session.close()
        self.server.shutdown()
        self.server.server_close()


def _download_arguments(port):
    return ["-q", "--noproxy", "", "--socks5-hostname", f"{LOOPBACK}:{port}",
            "--connect-timeout", "6", "--max-time", "22", "--max-filesize", str(DOWNLOAD_BYTES),
            "--fail", "--silent", "--show-error", "--output", os.devnull,
            "--write-out", "%{size_download} %{time_starttransfer} %{time_total}",
            f"https://speed.cloudflare.com/__down?bytes={DOWNLOAD_BYTES}"]


def _parse_download(code, output):
    fields = output.split()
    if len(fields) != 3:
        raise RuntimeError(tr("Сервис замера не вернул данные."))
    count, first_byte, total = map(float, fields)
    # A slow link may transfer only part of the sample before curl times out.
    if code not in (0, 28) or count <= 0 or first_byte <= 0 or total <= first_byte:
        raise RuntimeError(tr("Не удалось скачать данные через прокси (код curl: {0}).", code))
    return count * 8 / (total - first_byte) / 1_000_000, first_byte * 1000, count < DOWNLOAD_BYTES


def measure_pc_download():
    curl = Path(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "curl.exe")
    completed = subprocess.run(
        [str(curl), *_download_arguments(LOCAL_PORT)],
        capture_output=True, text=True, timeout=25,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    return _parse_download(completed.returncode, completed.stdout)


def measure_router_download(ssh):
    arguments = _download_arguments(REMOTE_PORT)
    arguments[arguments.index("--output") + 1] = "/dev/null"
    code, output, _ = ssh.run(shlex.join(["curl", *arguments]), timeout=27)
    return _parse_download(code, output)
