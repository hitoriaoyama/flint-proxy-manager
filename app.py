from __future__ import annotations

import base64
import ctypes
import hashlib
import ipaddress
import json
import os
import posixpath
import re
import shlex
import socket
import stat
import subprocess
import sys
import tarfile
import threading
import time
import tkinter as tk
import uuid
from localization import LANGUAGES, load_language, save_language, tr
from guest_tunnel import build_guest_config
import auto_failover
import connection_status
import desktop_ui
from event_history import EventHistory, MESSAGES as EVENT_MESSAGES
import factory_region
import full_vpn
import proxifier_profile
import quality_selection
import router_backup
import routing_bootstrap
import routing_recovery
from ctypes import wintypes
from datetime import datetime, timezone
from itertools import zip_longest
from tkinter import filedialog, messagebox, simpledialog, ttk
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.parse import parse_qs, unquote, urlsplit
from urllib.request import Request, urlopen

try:
    import paramiko
except ImportError as exc:
    paramiko = None
    SSH_IMPORT_ERROR = str(exc)


APP_NAME = "Flint Proxy Manager"
SUBSCRIPTION_STORE_NAME = "subscriptions.dpapi"
ROUTER_PASSWORD_STORE_NAME = "router-password.dpapi"
DISCORD_CONFIG_PATH = "/etc/xray_discord/config.json"
GENERAL_CONFIG_PATH = "/etc/xray_manual/config.json"
DNSMASQ_PATH = "/etc/dnsmasq.conf"
DOMAIN_BEGIN = "# BEGIN FLINT PROXY MANAGER"
DOMAIN_END = "# END FLINT PROXY MANAGER"
AI_IPSET_SUFFIX = "/ai_proxy"
JAPAN_DOMAIN_SUFFIX = "jp"
YOUTUBE_DOMAINS = {"googlevideo.com", "youtube.com", "youtubei.googleapis.com", "youtube.googleapis.com", "ytimg.com"}
AUTO_SSH_CHECK_SECONDS = 15
AUTO_SSH_RETRY_SECONDS = 10
ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001
SERVICE_DOMAIN_PRESETS: dict[str, tuple[str, ...]] = {
    "ChatGPT": (
        "chat.com", "chatgpt.com", "openai.com", "oaistatic.com", "oaiusercontent.com",
        "oaistatsig.com", "cdn.openaimerge.com", "challenges.cloudflare.com",
        "ct.sendgrid.net", "intercom.io", "intercomcdn.com", "cdn.workos.com",
        "forwarder.workos.com", "frontend-apps-multi-region.workos.com", "setup.workos.com",
        "images.workoscdn.com", "workos.imgix.net", "humb.apple.com", "js.stripe.com",
        "o207216.ingest.sentry.io", "o33249.ingest.sentry.io", "rum.browser-intake-datadoghq.com",
    ),
    "Gemini": (
        "gemini.google.com", "accounts.google.com", "apis.google.com", "ogs.google.com",
        "generativelanguage.googleapis.com", "jnn-pa.googleapis.com", "waa-pa.clients6.google.com",
        "www.googleapis.com", "fonts.googleapis.com", "fonts.gstatic.com", "ssl.gstatic.com",
        "www.gstatic.com", "lh3.googleusercontent.com", "lh5.googleusercontent.com",
    ),
    "Claude": ("claude.ai", "claude.com", "anthropic.com", "claudeusercontent.com"),
    "X": ("x.com", "twitter.com", "t.co", "twimg.com"),
    "Discord": ("discord.com", "discord.gg", "discord.media", "discordapp.com", "discordapp.net", "discordcdn.com"),
    "WhatsApp": ("whatsapp.com", "whatsapp.net", "wa.me", "whatsappbrand.com"),
    "Threads": ("threads.com", "threads.net", "threads-cdn.com", "instagram.com", "cdninstagram.com",
                "fbcdn.net", "fbsbx.com"),
    "GitHub": ("github.com", "githubusercontent.com", "githubassets.com", "github.io",
               "ghcr.io", "github-cloud.s3.amazonaws.com"),
}
HAPP_LINK_RE = re.compile(r"(?:vless|vmess|trojan|shadowsocks|ss|hysteria2|hy2|socks5?)://[^\s\"']+", re.I)


class SubscriptionVault:
    """Store subscription URLs and cached profiles encrypted with Windows DPAPI."""
    MAGIC = b"FPM1"

    @staticmethod
    def _crypt(data: bytes, protect: bool) -> bytes:
        if os.name != "nt":
            raise RuntimeError(tr("Зашифрованное локальное хранилище подписок доступно только в Windows."))

        class DataBlob(ctypes.Structure):
            _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]

        source = ctypes.create_string_buffer(data)
        source_blob = DataBlob(len(data), ctypes.cast(source, ctypes.POINTER(ctypes.c_byte)))
        output_blob = DataBlob()
        crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        if protect:
            func = crypt32.CryptProtectData
            func.argtypes = [ctypes.POINTER(DataBlob), wintypes.LPCWSTR, ctypes.POINTER(DataBlob), ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(DataBlob)]
            func.restype = wintypes.BOOL
            ok = func(ctypes.byref(source_blob), "Flint Proxy Manager subscriptions", None, None, None, 0x1, ctypes.byref(output_blob))
        else:
            func = crypt32.CryptUnprotectData
            func.argtypes = [ctypes.POINTER(DataBlob), ctypes.POINTER(wintypes.LPWSTR), ctypes.POINTER(DataBlob), ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(DataBlob)]
            func.restype = wintypes.BOOL
            ok = func(ctypes.byref(source_blob), None, None, None, None, 0x1, ctypes.byref(output_blob))
        if not ok:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            return ctypes.string_at(output_blob.pbData, output_blob.cbData)
        finally:
            kernel32.LocalFree.argtypes = [ctypes.c_void_p]
            kernel32.LocalFree.restype = ctypes.c_void_p
            kernel32.LocalFree(ctypes.cast(output_blob.pbData, ctypes.c_void_p))

    @classmethod
    def path(cls) -> str:
        appdata = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Roaming")
        folder = os.path.join(appdata, "FlintProxyManager")
        os.makedirs(folder, exist_ok=True)
        return os.path.join(folder, SUBSCRIPTION_STORE_NAME)

    @classmethod
    def load(cls) -> list[dict]:
        path = cls.path()
        if not os.path.exists(path):
            return []
        with open(path, "rb") as file:
            contents = file.read()
        if not contents.startswith(cls.MAGIC):
            raise RuntimeError(tr("Локальный файл подписок имеет неизвестный формат."))
        data = json.loads(cls._crypt(contents[len(cls.MAGIC):], False).decode("utf-8"))
        if not isinstance(data, list):
            raise RuntimeError(tr("Локальное хранилище подписок повреждено."))
        return data

    @classmethod
    def save(cls, subscriptions: list[dict]) -> None:
        path = cls.path()
        encoded = cls.MAGIC + cls._crypt(json.dumps(subscriptions, ensure_ascii=False).encode("utf-8"), True)
        temporary = path + ".new"
        with open(temporary, "wb") as file:
            file.write(encoded)
        os.replace(temporary, path)


class RouterPasswordVault:
    MAGIC = b"FPP1"

    @classmethod
    def path(cls) -> str:
        folder = os.path.dirname(SubscriptionVault.path())
        return os.path.join(folder, ROUTER_PASSWORD_STORE_NAME)

    @classmethod
    def load(cls) -> str | None:
        path = cls.path()
        if not os.path.isfile(path):
            return None
        with open(path, "rb") as file:
            stored = file.read()
        if not stored.startswith(cls.MAGIC):
            raise RuntimeError(tr("Файл сохранённого пароля имеет неизвестный формат."))
        return SubscriptionVault._crypt(stored[len(cls.MAGIC):], False).decode("utf-8")

    @classmethod
    def save(cls, password: str) -> None:
        if not password:
            raise ValueError(tr("Поле пароля пустое."))
        path = cls.path()
        temporary = path + ".new"
        stored = cls.MAGIC + SubscriptionVault._crypt(password.encode("utf-8"), True)
        with open(temporary, "wb") as file:
            file.write(stored)
        os.replace(temporary, path)

    @classmethod
    def delete(cls) -> None:
        path = cls.path()
        if os.path.exists(path):
            os.remove(path)


class RouterSSH:
    def __init__(self, host: str, username: str, password: str, port: int = 22, trust_prompt=None):
        if paramiko is None:
            if getattr(sys, "frozen", False):
                raise RuntimeError(tr("Не удалось загрузить SSH-компонент приложения: {0}", SSH_IMPORT_ERROR))
            raise RuntimeError(tr("Не установлен Paramiko. Выполни: py -3 -m pip install -r requirements.txt"))
        self.host = host
        self.username = username
        self.port = port
        self.trust_prompt = trust_prompt
        connection = socket.create_connection((host, port), timeout=8)
        try:
            self.transport = paramiko.Transport(connection)
        except BaseException:
            connection.close()
            raise
        self.transport.banner_timeout = 12
        self.transport.auth_timeout = 12
        try:
            self.transport.start_client(timeout=12)
            key = self.transport.get_remote_server_key()
            self._verify_host_key(key)
            self.transport.auth_password(username, password, fallback=False)
            if self.transport.is_authenticated():
                self.transport.set_keepalive(AUTO_SSH_CHECK_SECONDS)
                return
        except Exception:
            self.close()
            raise
        self.close()
        raise RuntimeError(tr("Роутер не принял логин или пароль."))

    def _known_hosts_path(self) -> str:
        return os.path.join(os.path.expanduser("~"), ".ssh", "known_hosts")

    def _verify_host_key(self, key) -> None:
        known_file = self._known_hosts_path()
        known = paramiko.HostKeys()
        if os.path.isfile(known_file):
            try:
                known.load(known_file)
            except Exception as exc:
                raise RuntimeError(tr("Не удалось прочитать SSH known_hosts: {0}", exc)) from exc
        lookup_host = self.host if self.port == 22 else f"[{self.host}]:{self.port}"
        entry = known.lookup(lookup_host)
        if entry:
            trusted = entry.get(key.get_name())
            if trusted is not None and trusted == key:
                return
            raise RuntimeError(tr("SSH-ключ роутера изменился. Подключение остановлено; проверь ключ роутера вручную."))

        fingerprint = base64.b64encode(hashlib.sha256(key.asbytes()).digest()).decode("ascii").rstrip("=")
        prompt = self.trust_prompt or messagebox.askyesno
        accepted = prompt(
            tr("Проверка SSH-ключа"),
            tr("Для этого роутера ещё нет сохранённого SSH-ключа.\n\nАдрес: {0}\nАлгоритм: {1}\nSHA-256: {2}\n\nЕсли это твой Flint 2 и адрес верный, сохранить этот ключ?", lookup_host, key.get_name(), fingerprint),
        )
        if not accepted:
            raise RuntimeError(tr("Подключение отменено: SSH-ключ не подтверждён."))
        os.makedirs(os.path.dirname(known_file), exist_ok=True)
        known.add(lookup_host, key.get_name(), key)
        known.save(known_file)

    def run(self, command: str, timeout: int = 25) -> tuple[int, str, str]:
        return self.run_with_input(command, None, timeout)

    def run_with_input(self, command: str, data: bytes | None, timeout: int = 30) -> tuple[int, str, str]:
        if not self.is_connected():
            raise ConnectionError(tr("SSH-соединение закрыто. Подключись к роутеру заново."))
        channel = self.transport.open_session(timeout=timeout)
        channel.settimeout(timeout)
        try:
            # Paramiko's channel timeout does not cover the remote exec acknowledgment.
            timer = threading.Timer(timeout, self.close)
            timer.daemon = True
            timer.start()
            try:
                channel.exec_command(command)
            finally:
                timer.cancel()
            if data is not None:
                channel.sendall(data)
                channel.shutdown_write()
            deadline = time.monotonic() + timeout
            stdout = bytearray()
            stderr = bytearray()
            while not channel.exit_status_ready():
                if time.monotonic() > deadline:
                    raise TimeoutError(tr("Роутер не ответил вовремя."))
                if channel.recv_ready():
                    stdout.extend(channel.recv(65536))
                if channel.recv_stderr_ready():
                    stderr.extend(channel.recv_stderr(65536))
                time.sleep(0.03)
            while channel.recv_ready():
                stdout.extend(channel.recv(65536))
            while channel.recv_stderr_ready():
                stderr.extend(channel.recv_stderr(65536))
            status = channel.recv_exit_status()
            if status == -1:
                raise ConnectionError(tr("SSH-соединение закрыто. Подключись к роутеру заново."))
            return status, stdout.decode("utf-8", "replace"), stderr.decode("utf-8", "replace")
        finally:
            channel.close()

    def write_temp(self, filename: str, content: str) -> None:
        # Filenames are selected only by this app; profile text is sent on stdin, never in a shell command.
        allowed = {"discord.json", "general.json", "dnsmasq.conf", "hysteria.yaml", "probe.json", "probe.yaml"}
        if filename not in allowed:
            raise ValueError(tr("Недопустимое имя временного файла."))
        status, _, _ = self.run_with_input(f"umask 077; cat > /tmp/flint-proxy-manager-{filename}",
                                           content.encode("utf-8"), timeout=20)
        if status != 0:
            raise RuntimeError(tr("Роутер не сохранил временный файл."))

    def read_file(self, path: str) -> str:
        allowed = {DNSMASQ_PATH, "/opt/proxy-rules/current_engine", "/etc/hysteria/config.yaml"}
        if path not in allowed:
            raise ValueError(tr("Недопустимый путь."))
        status, out, err = self.run(f"cat {path}")
        if status:
            raise RuntimeError(err.strip() or tr("Не удалось прочитать {0}", path))
        return out

    def list_directory(self, path: str) -> list:
        quoted = shlex.quote(path.rstrip("/") or "/")
        command = (
            f"[ -d {quoted} ] && [ -r {quoted} ] && [ -x {quoted} ] || exit 1; "
            f"for entry in {quoted}/* {quoted}/.[!.]* {quoted}/..?*; do "
            "[ -e \"$entry\" ] || [ -L \"$entry\" ] || continue; "
            "name=${entry##*/}; "
            "if [ -d \"$entry\" ]; then kind=d; elif [ -f \"$entry\" ]; then kind=f; elif [ -L \"$entry\" ]; then kind=l; else continue; fi; "
            "details=$(ls -Lldn \"$entry\" 2>/dev/null); "
            "set -f; set -- $details; set +f; mode=$1; size=$5; "
            "[ -n \"$mode\" ] || mode=----------; "
            "printf '%s\\t%s\\t%s\\t%s\\n' \"$kind\" \"${size:-0}\" \"$mode\" \"$name\"; "
            "done"
        )
        status, out, err = self.run(command)
        if status:
            raise RuntimeError(err.strip() or out.strip() or tr("Не удалось прочитать каталог {0}", path))
        entries = []
        for line in out.splitlines():
            parts = line.split("\t", 3)
            if len(parts) != 4:
                continue
            kind, size, mode, name = parts
            try:
                file_size = int(size)
            except ValueError:
                file_size = 0
            file_mode = self._mode_from_ls(mode, kind)
            entries.append(SimpleNamespace(filename=name, st_mode=file_mode, st_size=file_size))
        return sorted(entries, key=lambda item: (not stat.S_ISDIR(item.st_mode), item.filename.lower()))

    @staticmethod
    def _mode_from_ls(details: str, kind: str = "f") -> int:
        permissions = details[:10]
        type_bits = stat.S_IFDIR if kind == "d" else stat.S_IFLNK if kind == "l" else stat.S_IFREG
        if len(permissions) < 10:
            return type_bits | 0o644
        mode = 0
        for index, positions in enumerate(((1, 2, 3), (4, 5, 6), (7, 8, 9))):
            read_bit, write_bit, execute_bit = ((0o400, 0o200, 0o100), (0o040, 0o020, 0o010), (0o004, 0o002, 0o001))[index]
            if permissions[positions[0]] == "r":
                mode |= read_bit
            if permissions[positions[1]] == "w":
                mode |= write_bit
            execute_char = permissions[positions[2]]
            if execute_char in "xst":
                mode |= execute_bit
            if index == 0 and execute_char in "sS":
                mode |= 0o4000
            elif index == 1 and execute_char in "sS":
                mode |= 0o2000
            elif index == 2 and execute_char in "tT":
                mode |= 0o1000
        return type_bits | mode

    def resolve_file_path(self, path: str) -> str:
        status, out, err = self.run(f"readlink -f {shlex.quote(path)}")
        resolved = out.strip()
        if status or not resolved.startswith("/"):
            raise RuntimeError(err.strip() or out.strip() or tr("Не удалось определить полный путь к {0}", path))
        return resolved

    def read_text_file(self, path: str, max_bytes: int = 2_000_000) -> tuple[str, int]:
        quoted = shlex.quote(path)
        status, out, err = self.run(f"wc -c < {quoted}; ls -ldn {quoted}")
        if status:
            raise RuntimeError(err.strip() or out.strip() or tr("Не удалось получить сведения о файле {0}", path))
        lines = out.splitlines()
        if len(lines) < 2:
            raise RuntimeError(tr("Роутер не вернул размер и права файла."))
        try:
            size = int(lines[0].strip())
        except ValueError as exc:
            raise RuntimeError(tr("Не удалось разобрать сведения о файле от роутера.")) from exc
        mode = self._mode_from_ls(lines[1].split()[0] if lines[1].split() else "")
        if size > max_bytes:
            raise ValueError(tr("Файл слишком большой для текстового редактора ({0} байт). Лимит — {1} байт.", format(size, ","), format(max_bytes, ",")))
        status, encoded, err = self.run(f"base64 {quoted}", timeout=30)
        if status:
            raise RuntimeError(err.strip() or tr("Не удалось прочитать {0}", path))
        try:
            raw = base64.b64decode(encoded, validate=False)
            if len(raw) > max_bytes:
                raise ValueError(tr("Файл превышает лимит текстового редактора."))
            return raw.decode("utf-8"), mode
        except (ValueError, UnicodeDecodeError) as exc:
            raise ValueError(tr("Файл не является UTF-8 текстом или повреждён.")) from exc

    def write_text_file(self, path: str, content: str, mode: int | None = None) -> None:
        if not self.transport or not self.transport.is_active():
            raise RuntimeError(tr("SSH-соединение закрыто. Подключись к роутеру заново."))
        encoded = content.encode("utf-8")
        if len(encoded) > 2_000_000:
            raise ValueError(tr("Текст превышает лимит 2 МБ."))
        parent, name = posixpath.split(path.rstrip("/"))
        if not name or name in {".", ".."}:
            raise ValueError(tr("Укажи путь к существующему файлу."))
        parent = parent or "/"
        temporary = f"{parent}/.{name}.flint-tmp-{uuid.uuid4().hex}"
        quoted_temp, quoted_path = shlex.quote(temporary), shlex.quote(path)
        permissions = f"chmod {mode & 0o7777:o} {quoted_temp} && " if mode is not None else ""
        command = f"umask 077; base64 -d > {quoted_temp} && {permissions}mv -f {quoted_temp} {quoted_path}"
        status, out, err = self.run_with_input(command, base64.b64encode(encoded))
        if status:
            raise RuntimeError(err.strip() or out.strip() or tr("Не удалось сохранить {0}", path))

    def measure_proxy_latency(self, profile: dict) -> float:
        """Measure latency to the same target using each protocol's native proxy probe."""
        if profile.get("protocol") == "hysteria2":
            config = "server: " + json.dumps(profile["uri"], ensure_ascii=False) + "\n"
            command = (
                "umask 077\n"
                "dir=$(mktemp -d /tmp/flint-latency.XXXXXX) || exit 1\n"
                "trap 'rm -f \"$dir/profile.yaml\"; rmdir \"$dir\"' EXIT\n"
                "trap 'exit 1' HUP INT TERM\n"
                "cat > \"$dir/profile.yaml\" || exit 1\n"
                "n=0\n"
                "while [ $n -lt 3 ]; do\n"
                "  output=$(timeout 8 /usr/bin/hysteria ping 1.1.1.1:443 -c \"$dir/profile.yaml\" 2>&1) || { printf '%s\\n' \"$output\"; exit 1; }\n"
                "  result=$(printf '%s\\n' \"$output\" | sed -n 's/.*\"time\": \"\\([0-9.]*\\)ms\".*/\\1/p' | tail -n 1)\n"
                "  if [ -z \"$result\" ]; then printf '%s\\n' \"$output\"; exit 1; fi\n"
                "  printf '%s\\n' \"$result\"\n"
                "  n=$((n + 1))\n"
                "done"
            )
            status, out, err = self.run_with_input(command, config.encode("utf-8"), timeout=35)
            if status:
                if "timeout" in (err + out).lower():
                    raise RuntimeError(tr("Hysteria 2 не ответила за время замера."))
                raise RuntimeError(tr("Hysteria не вернула результат проверки."))
            samples = [float(line.strip()) for line in out.splitlines() if re.fullmatch(r"\d+(?:\.\d+)?", line.strip())]
            if len(samples) != 3:
                raise RuntimeError(tr("Туннель не вернул три успешных замера."))
            samples.sort()
            return samples[1]
        elif isinstance(profile.get("outbound"), dict):
            port = 24000 + uuid.uuid4().int % 12000
            outbound = json.loads(json.dumps(profile["outbound"]))
            outbound["tag"] = "proxy"
            config = json.dumps({
                "log": {"loglevel": "warning"},
                "inbounds": [{
                    "listen": "127.0.0.1", "port": port, "protocol": "socks",
                    "settings": {"auth": "noauth", "udp": False},
                }],
                "outbounds": [outbound, {"protocol": "freedom", "settings": {}, "tag": "direct"}],
            }, ensure_ascii=False, indent=2)
        else:
            raise ValueError(tr("Неизвестный тип прокси для замера."))

        command = (
            "umask 077\n"
            "dir=$(mktemp -d /tmp/flint-latency.XXXXXX) || exit 1\n"
            "pid=\n"
            'cleanup() { if [ -n "$pid" ]; then kill "$pid" 2>/dev/null; wait "$pid" 2>/dev/null; fi; '
            'rm -f "$dir/profile.json" "$dir/probe.log"; rmdir "$dir"; }\n'
            "trap cleanup EXIT\n"
            "trap 'exit 1' HUP INT TERM\n"
            "cat > \"$dir/profile.json\" || exit 1\n"
            f"if netstat -lnt | grep -q ':{port} '; then exit 1; fi\n"
            '/usr/bin/xray run -c "$dir/profile.json" >"$dir/probe.log" 2>&1 </dev/null &\n'
            "pid=$!\n"
            "ready=0\n"
            "tries=0\n"
            "while [ $tries -lt 50 ]; do\n"
            f"  if netstat -lntp 2>/dev/null | awk -v pid=\"$pid\" '$4 == \"127.0.0.1:{port}\" && index($NF, pid \"/\") == 1 {{ok=1}} END {{exit !ok}}'; then ready=1; break; fi\n"
            "  if ! kill -0 \"$pid\" 2>/dev/null; then break; fi\n"
            "  sleep 0.1\n"
            "  tries=$((tries + 1))\n"
            "done\n"
            'if [ "$ready" -ne 1 ]; then cat "$dir/probe.log"; exit 1; fi\n'
            "n=0\n"
            "while [ $n -lt 3 ]; do\n"
            f"  result=$(curl -q --noproxy '' --socks5-hostname 127.0.0.1:{port} --connect-timeout 5 --max-time 10 --fail -sS -o /dev/null -w '%{{time_appconnect}}' https://1.1.1.1/cdn-cgi/trace) || exit 1\n"
            "  printf '%s\\n' \"$result\"\n"
            "  n=$((n + 1))\n"
            "done"
        )
        status, out, err = self.run_with_input(command, config.encode("utf-8"), timeout=40)
        if status:
            if re.search(r"timeout|timed out", err + out, re.IGNORECASE):
                raise RuntimeError(tr("Xray не ответил за время замера."))
            raise RuntimeError(tr("Не удалось провести замер через прокси."))
        try:
            samples = [float(line.strip()) * 1000 for line in out.splitlines() if re.fullmatch(r"\d+(?:\.\d+)?", line.strip())]
        except ValueError as exc:
            raise RuntimeError(tr("Не удалось разобрать результат замера.")) from exc
        if len(samples) != 3:
            raise RuntimeError(tr("Туннель не вернул три успешных замера."))
        samples.sort()
        return samples[1]

    def is_connected(self) -> bool:
        return self.transport.is_active() and self.transport.is_authenticated()

    def check_connection(self) -> None:
        status, _, _ = self.run("true", timeout=5)
        if status:
            raise ConnectionError(tr("Роутер не ответил на проверку SSH."))

    def close(self) -> None:
        if getattr(self, "transport", None):
            self.transport.close()


def xray_profile_from_json(raw: str) -> list[dict]:
    obj = json.loads(raw)
    result = []
    configs = obj if isinstance(obj, list) else [obj]
    for config in configs:
        if not isinstance(config, dict):
            continue
        outbounds = config.get("outbounds", [])
        if isinstance(outbounds, dict):
            outbounds = [outbounds]
        if not isinstance(outbounds, list):
            continue
        for outbound in outbounds:
            if not isinstance(outbound, dict):
                continue
            protocol = outbound.get("protocol", "").lower()
            if protocol not in {"vless", "vmess", "trojan", "shadowsocks", "socks", "http"}:
                continue
            item = json.loads(json.dumps(outbound))
            label = {"vless": "VLESS", "vmess": "VMess", "trojan": "Trojan", "shadowsocks": "Shadowsocks", "socks": "SOCKS", "http": "HTTP"}.get(protocol, protocol)
            name = str(item.pop("remarks", "") or item.get("tag", tr("{0}-профиль", label)))
            item["tag"] = "proxy"
            if protocol == "vless":
                item.pop("mux", None)
            result.append({"name": name, "protocol": protocol, "outbound": item})
    if not result:
        raise ValueError(tr("В JSON не найден поддерживаемый outbound: VLESS, VMess, Trojan, Shadowsocks, SOCKS или HTTP."))
    return result


def decode_b64_text(value: str) -> str:
    value = value.strip()
    value += "=" * (-len(value) % 4)
    try:
        return base64.b64decode(value, altchars=b"-_", validate=False).decode("utf-8")
    except Exception as exc:
        raise ValueError(tr("Не удалось декодировать ссылку из Base64.")) from exc


def stream_settings_for_link(network: str, security: str, host: str = "", path: str = "/", sni: str = "", fingerprint: str = "", alpn: str = "", allow_insecure: bool = False) -> dict:
    network = "ws" if network.lower() in ("ws", "websocket") else network.lower()
    stream = {"network": network, "security": security}
    if security == "tls":
        tls = {"allowInsecure": allow_insecure}
        if sni:
            tls["serverName"] = sni
        if fingerprint:
            tls["fingerprint"] = fingerprint
        if alpn:
            tls["alpn"] = [part for part in alpn.split(",") if part]
        stream["tlsSettings"] = tls
    if network == "ws":
        stream["wsSettings"] = {"path": path or "/", "headers": {"Host": host} if host else {}}
    elif network == "grpc":
        stream["grpcSettings"] = {"serviceName": path.strip("/") if path else "", "multiMode": False}
    elif network == "xhttp":
        stream["xhttpSettings"] = {"host": host, "path": path or "/", "mode": "auto"}
    return stream


def xray_profile_from_vmess(link: str) -> dict:
    encoded = link.split("://", 1)[1].split("#", 1)[0]
    try:
        data = json.loads(decode_b64_text(encoded))
    except json.JSONDecodeError as exc:
        raise ValueError(tr("Ссылка VMess содержит некорректный JSON.")) from exc
    address = str(data.get("add", data.get("address", "")))
    if not address:
        raise ValueError(tr("В ссылке VMess нет адреса сервера."))
    try:
        port = int(data.get("port", 0))
        alter_id = int(data.get("aid", data.get("alterId", 0)))
    except (TypeError, ValueError) as exc:
        raise ValueError(tr("В ссылке VMess некорректный порт или alterId.")) from exc
    user_id = str(data.get("id", ""))
    if not user_id or not 1 <= port <= 65535:
        raise ValueError(tr("В ссылке VMess отсутствует UUID или порт некорректен."))
    network = str(data.get("net", "tcp")).lower()
    tls_setting = str(data.get("tls", "")).lower()
    if tls_setting not in ("", "none", "false", "0", "tls"):
        raise ValueError(tr("VMess transport security «{0}» этой версией не поддерживается.", tls_setting))
    security = "tls" if tls_setting == "tls" else "none"
    stream = stream_settings_for_link(
        network, security, str(data.get("host", "")), str(data.get("path", "/")),
        str(data.get("sni", "")), str(data.get("fp", "")), str(data.get("alpn", "")),
        str(data.get("allowInsecure", "false")).lower() in ("1", "true"),
    )
    outbound = {
        "protocol": "vmess",
        "settings": {"vnext": [{"address": address, "port": port, "users": [{"id": user_id, "alterId": alter_id, "security": str(data.get("scy", "auto"))}]}]},
        "streamSettings": stream,
        "tag": "proxy",
    }
    return {"name": str(data.get("ps") or f"VMess {address}:{port}"), "protocol": "vmess", "outbound": outbound}


def xray_profile_from_trojan(link: str) -> dict:
    parsed = urlsplit(link)
    if not parsed.hostname or not parsed.port:
        raise ValueError(tr("В ссылке Trojan отсутствует сервер или порт."))
    password = unquote(parsed.netloc.rsplit("@", 1)[0]) if "@" in parsed.netloc else ""
    if not password:
        raise ValueError(tr("В ссылке Trojan отсутствует пароль."))
    params = {key.lower(): values[-1] for key, values in parse_qs(parsed.query, keep_blank_values=True).items()}
    network = params.get("type", params.get("network", "tcp")).lower()
    security = params.get("security", "tls").lower()
    stream = stream_settings_for_link(
        network, security, params.get("host", ""), params.get("path", "/"),
        params.get("sni", params.get("peer", "")), params.get("fp", ""), params.get("alpn", ""),
        params.get("allowinsecure", "0").lower() in ("1", "true"),
    )
    outbound = {"protocol": "trojan", "settings": {"servers": [{"address": parsed.hostname, "port": parsed.port, "password": password}]}, "streamSettings": stream, "tag": "proxy"}
    return {"name": unquote(parsed.fragment) or f"Trojan {parsed.hostname}:{parsed.port}", "protocol": "trojan", "outbound": outbound}


def xray_profile_from_shadowsocks(link: str) -> dict:
    body = link.split("://", 1)[1]
    name = unquote(body.rsplit("#", 1)[1]) if "#" in body else ""
    body = body.split("#", 1)[0]
    if "plugin=" in body.lower():
        raise ValueError(tr("Shadowsocks plugin-ссылки пока не поддерживаются."))
    parsed = urlsplit("ss://" + body)
    if not parsed.port and "@" not in body:
        decoded = decode_b64_text(body.split("?", 1)[0])
        parsed = urlsplit("ss://" + decoded)
    if not parsed.hostname or not parsed.port:
        raise ValueError(tr("В ссылке Shadowsocks некорректно указан сервер или порт."))
    auth = parsed.netloc.rsplit("@", 1)[0] if "@" in parsed.netloc else ""
    if auth and ":" not in auth:
        auth = decode_b64_text(auth)
    if ":" not in auth:
        raise ValueError(tr("В ссылке Shadowsocks отсутствует метод шифрования или пароль."))
    method, password = auth.split(":", 1)
    outbound = {"protocol": "shadowsocks", "settings": {"servers": [{"address": parsed.hostname, "port": parsed.port, "method": unquote(method), "password": unquote(password)}]}, "tag": "proxy"}
    return {"name": name or f"Shadowsocks {parsed.hostname}:{parsed.port}", "protocol": "shadowsocks", "outbound": outbound}


def xray_profile_from_socks(link: str) -> dict:
    body = link.split("://", 1)[1]
    name = unquote(body.rsplit("#", 1)[1]) if "#" in body else ""
    body = body.split("#", 1)[0]
    parsed = urlsplit("socks://" + body)
    if not parsed.port and "@" not in body:
        decoded = decode_b64_text(body)
        parsed = urlsplit("socks://" + decoded)
    if not parsed.hostname or not parsed.port:
        raise ValueError(tr("В SOCKS-ссылке некорректно указан сервер или порт."))
    server = {"address": parsed.hostname, "port": parsed.port}
    if parsed.username is not None:
        server["users"] = [{"user": unquote(parsed.username), "pass": unquote(parsed.password or "")}]
    protocol = "socks"
    outbound = {"protocol": protocol, "settings": {"servers": [server]}, "tag": "proxy"}
    return {"name": name or f"SOCKS {parsed.hostname}:{parsed.port}", "protocol": protocol, "outbound": outbound}


def xray_profile_from_link(link: str) -> dict:
    scheme = urlsplit(link.strip()).scheme.lower()
    if scheme == "vmess":
        return xray_profile_from_vmess(link.strip())
    if scheme == "trojan":
        return xray_profile_from_trojan(link.strip())
    if scheme in ("ss", "shadowsocks"):
        return xray_profile_from_shadowsocks(link.strip())
    if scheme in ("socks", "socks5"):
        return xray_profile_from_socks(link.strip())
    if scheme != "vless":
        raise ValueError(tr("Формат ссылки не поддерживается."))
    parsed = urlsplit(link.strip())
    if parsed.scheme.lower() != "vless" or not parsed.hostname or not parsed.port:
        raise ValueError(tr("Нужна корректная ссылка vless:// с адресом и портом."))
    params = {key.lower(): values[-1] for key, values in parse_qs(parsed.query, keep_blank_values=True).items()}
    user_id = unquote(parsed.username or "")
    if not user_id:
        raise ValueError(tr("В ссылке VLESS отсутствует UUID."))
    network = params.get("type", params.get("network", "tcp")).lower()
    security = params.get("security", "none").lower()
    outbound = {
        "protocol": "vless",
        "settings": {
            "vnext": [{
                "address": parsed.hostname,
                "port": parsed.port,
                "users": [{"id": user_id, "encryption": params.get("encryption", "none")}],
            }]
        },
        "streamSettings": {"network": network, "security": security},
        "tag": "proxy",
    }
    user = outbound["settings"]["vnext"][0]["users"][0]
    if params.get("flow"):
        user["flow"] = params["flow"]

    if security == "tls":
        tls = {"allowInsecure": params.get("allowinsecure", "0") in ("1", "true")}
        server_name = params.get("sni", params.get("servername", ""))
        if server_name:
            tls["serverName"] = server_name
        if params.get("fp"):
            tls["fingerprint"] = params["fp"]
        if params.get("alpn"):
            tls["alpn"] = [part for part in params["alpn"].split(",") if part]
        outbound["streamSettings"]["tlsSettings"] = tls
    elif security == "reality":
        reality = {"show": False, "fingerprint": params.get("fp", "firefox")}
        for source, target in (("sni", "serverName"), ("pbk", "publicKey"), ("sid", "shortId"), ("spx", "spiderX")):
            if params.get(source):
                reality[target] = params[source]
        outbound["streamSettings"]["realitySettings"] = reality

    if network == "xhttp":
        outbound["streamSettings"]["xhttpSettings"] = {
            "host": params.get("host", ""),
            "path": params.get("path", "/"),
            "mode": params.get("mode", "auto"),
        }
    elif network in ("ws", "websocket"):
        outbound["streamSettings"]["network"] = "ws"
        outbound["streamSettings"]["wsSettings"] = {
            "path": params.get("path", "/"),
            "headers": {"Host": params.get("host", "")} if params.get("host") else {},
        }
    elif network == "grpc":
        outbound["streamSettings"]["grpcSettings"] = {
            "serviceName": params.get("serviceName", params.get("servicename", "")),
            "multiMode": params.get("mode", "") == "multi",
        }
    name = unquote(parsed.fragment) or f"VLESS {parsed.hostname}:{parsed.port}"
    return {"name": name, "protocol": "vless", "outbound": outbound}


def hysteria_profile_from_link(link: str) -> dict:
    link = link.strip().rstrip(",;")
    parsed = urlsplit(link)
    if parsed.scheme.lower() not in ("hy2", "hysteria2") or not parsed.hostname:
        raise ValueError(tr("Нужна ссылка Hysteria 2 вида hy2:// или hysteria2://."))
    try:
        # Force validation when a single port is present. Multi-port hopping is
        # allowed by the protocol and is kept inside the URI.
        _ = parsed.port
    except ValueError:
        if not re.search(r":\d+(?:-\d+)?(?:,\d+(?:-\d+)?)*$", parsed.netloc.rsplit("@", 1)[-1]):
            raise ValueError(tr("В ссылке Hysteria 2 некорректно указан порт."))
    uri = "hysteria2" + link[link.index(":"):]
    name = unquote(parsed.fragment) or f"Hysteria 2 {parsed.hostname}"
    return {"name": name, "protocol": "hysteria2", "uri": uri}


def parse_profiles(raw: str) -> list[dict]:
    raw = raw.strip()
    if not raw:
        raise ValueError(tr("Вставь ссылку/подписку Happ или Xray JSON."))
    if raw.startswith("happ://crypto"):
        raise ValueError(tr("Зашифрованную happ://crypto подписку эта версия не открывает. Скопируй из Happ отдельный профиль или обычную HTTPS-подписку."))
    if raw.startswith("http://") or raw.startswith("https://"):
        request = Request(raw, headers={"User-Agent": "Flint-Proxy-Manager/1.0"})
        try:
            with urlopen(request, timeout=15) as response:
                data = response.read(2_000_000).decode("utf-8", "replace").strip()
        except HTTPError as exc:
            raise ValueError(
                tr("Сервер подписки вернул HTTP {0} ({1}). Это ошибка ответа провайдера; импортёр не получил данные для разбора.", exc.code, exc.reason)
            ) from exc
        if not HAPP_LINK_RE.search(data) and not data.startswith(("{", "[")):
            try:
                data = base64.b64decode(data + "=" * (-len(data) % 4)).decode("utf-8", "replace")
            except Exception:
                pass
        links = HAPP_LINK_RE.findall(data)
        if links:
            return [profile_from_link(link.rstrip("\r\n,;")) for link in links]
        if data.startswith(("{", "[")):
            return xray_profile_from_json(data)
        raise ValueError(tr("Подписка не содержит поддерживаемых Happ-профилей или Xray JSON."))
    if raw.startswith(("{", "[")):
        return xray_profile_from_json(raw)
    if HAPP_LINK_RE.match(raw):
        return [profile_from_link(raw)]
    links = HAPP_LINK_RE.findall(raw)
    if links:
        return [profile_from_link(link.rstrip("\r\n,;")) for link in links]
    raise ValueError(tr("Не распознана ссылка VLESS/VMess/Trojan/SS/SOCKS/Hysteria 2 или Xray JSON."))


def profile_from_link(link: str) -> dict:
    scheme = urlsplit(link).scheme.lower()
    if scheme in ("hy2", "hysteria2"):
        return hysteria_profile_from_link(link)
    return xray_profile_from_link(link)


def hysteria_config(existing: str, profile: dict) -> str:
    """Replace only server credentials in the router's existing Hysteria config."""
    if profile.get("protocol") != "hysteria2" or not profile.get("uri"):
        raise ValueError(tr("Выбери профиль Hysteria 2."))
    result = []
    skipping = False
    server_seen = False
    for line in existing.splitlines():
        if line and not line[0].isspace():
            skipping = False
            key = line.split(":", 1)[0].strip()
            if key == "server":
                result.append("server: " + json.dumps(profile["uri"], ensure_ascii=False))
                server_seen = True
                continue
            if key in {"auth", "tls", "obfs"}:
                skipping = True
                continue
        if not skipping:
            result.append(line)
    if not server_seen:
        raise ValueError(tr("В конфиге Hysteria на роутере не найдено поле server."))
    return "\n".join(result).rstrip() + "\n"


def discord_config(profile: dict) -> str:
    protocol = profile.get("protocol")
    if protocol == "hysteria2":
        outbound = {"protocol": "socks", "settings": {"servers": [{"address": "127.0.0.1", "port": 10810}]}}
    else:
        outbound = json.loads(json.dumps(profile["outbound"]))
        if protocol == "vless":
            outbound["mux"] = {"enabled": True, "xudpConcurrency": 16, "xudpProxyUDP443": "allow"}
    outbound["tag"] = "discord-voice"
    config = {
        "log": {"loglevel": "warning"},
        "inbounds": [{
            "listen": "127.0.0.1", "port": 10054, "protocol": "dokodemo-door",
            "settings": {"network": "udp", "followRedirect": True},
            "streamSettings": {"sockopt": {"tproxy": "tproxy"}}, "tag": "discord-udp-in",
        }],
        "outbounds": [outbound],
        "routing": {"rules": [{"type": "field", "inboundTag": ["discord-udp-in"], "outboundTag": "discord-voice"}]},
    }
    return json.dumps(config, ensure_ascii=False, indent=2)


def general_config(profile: dict, listen: str = "0.0.0.0") -> str:
    outbound = json.loads(json.dumps(profile["outbound"]))
    outbound["tag"] = "proxy"
    config = {
        "log": {"loglevel": "warning"},
        "inbounds": [{
            "listen": listen, "port": 10808, "protocol": "socks",
            "settings": {"auth": "noauth", "udp": True},
        }],
        "outbounds": [outbound, {"protocol": "freedom", "settings": {}, "tag": "direct"}],
    }
    return json.dumps(config, ensure_ascii=False, indent=2)


def valid_domain(value: str) -> str:
    value = value.strip().lower()
    if value in ("jp", "jp.", ".jp", ".jp.", "*.jp", "*.jp."):
        return JAPAN_DOMAIN_SUFFIX
    value = re.sub(r"^https?://", "", value)
    value = value.split("/", 1)[0].split(":", 1)[0].rstrip(".")
    try:
        value = value.encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise ValueError(tr("Не удалось преобразовать домен в IDNA.")) from exc
    # YouTube rotates video hosts under these domains between requests.
    # Route the stable parent domain so the rule also covers future hosts.
    if value == "googlevideo.com" or value.endswith(".googlevideo.com"):
        return "googlevideo.com"
    if value == "youtube.com" or value.endswith(".youtube.com"):
        return "youtube.com"
    if len(value) > 253 or "." not in value:
        raise ValueError(tr("Введи домен, например discord.com или example.org."))
    labels = value.split(".")
    if any(not label or len(label) > 63 or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", label) for label in labels):
        raise ValueError(tr("Домен содержит недопустимые символы."))
    try:
        ipaddress.ip_address(value)
    except ValueError:
        return value
    raise ValueError(tr("Добавляй доменное имя, а не IP-адрес."))


def domains_from_dnsmasq(config: str) -> list[str]:
    domains = set()
    for line in config.splitlines():
        stripped = line.strip()
        if not stripped.startswith("ipset=/") or not stripped.endswith(AI_IPSET_SUFFIX):
            continue
        body = stripped[len("ipset=/"):-len(AI_IPSET_SUFFIX)]
        for item in body.split("/"):
            if item:
                try:
                    domains.add(valid_domain(item))
                except ValueError:
                    continue
    return sorted(domains)


def dnsmasq_with_domains(config: str, domains: list[str]) -> str:
    result = []
    for line in config.splitlines():
        stripped = line.strip()
        if stripped in {DOMAIN_BEGIN, DOMAIN_END}:
            continue
        if stripped.startswith("ipset=/") and stripped.endswith(AI_IPSET_SUFFIX):
            body = stripped[len("ipset=/"):-len(AI_IPSET_SUFFIX)]
            entries = body.split("/")
            unrecognized = []
            for entry in entries:
                try:
                    valid_domain(entry)
                except ValueError:
                    unrecognized.append(entry)
            if not unrecognized:
                continue
            if unrecognized != entries:
                line = "ipset=/" + "/".join(unrecognized) + AI_IPSET_SUFFIX
        result.append(line)
    block = [DOMAIN_BEGIN]
    block.extend(f"ipset=/{domain}{AI_IPSET_SUFFIX}" for domain in sorted(set(domains)))
    block.append(DOMAIN_END)
    return "\n".join(result).rstrip() + "\n\n" + "\n".join(block) + "\n"


def parse_router_stats(raw: str) -> dict:
    sections = {}
    matches = list(re.finditer(r"^__(CPU|MEM|LOAD|UPTIME|DISK|WAN|NET)__\s*$", raw, re.M))
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(raw)
        sections[match.group(1)] = raw[match.end():end].strip()

    cpu_values = re.search(r"^cpu\s+([\d ]+)", sections.get("CPU", ""), re.M)
    cpu = [int(value) for value in cpu_values.group(1).split()] if cpu_values else []
    mem = {name: int(value) for name, value in re.findall(r"^(MemTotal|MemAvailable|MemFree|Buffers|Cached):\s+(\d+)", sections.get("MEM", ""), re.M)}
    load_parts = sections.get("LOAD", "").split()
    uptime_parts = sections.get("UPTIME", "").split()
    disk_parts = sections.get("DISK", "").split()
    wan_match = re.search(r"\bdev\s+(\S+)", sections.get("WAN", ""))
    network = {}
    for line in sections.get("NET", "").splitlines():
        if ":" not in line:
            continue
        name, counters = line.split(":", 1)
        values = counters.split()
        if len(values) >= 9:
            try:
                network[name.strip()] = (int(values[0]), int(values[8]))
            except ValueError:
                pass
    available = mem.get("MemAvailable", mem.get("MemFree", 0) + mem.get("Buffers", 0) + mem.get("Cached", 0))
    return {
        "cpu_total": sum(cpu),
        "cpu_idle": (cpu[3] + (cpu[4] if len(cpu) > 4 else 0)) if len(cpu) > 3 else 0,
        "memory_total_kb": mem.get("MemTotal", 0),
        "memory_available_kb": available,
        "load": load_parts[:3],
        "uptime_seconds": float(uptime_parts[0]) if uptime_parts else 0,
        "disk_parts": disk_parts,
        "wan_interface": wan_match.group(1) if wan_match else "",
        "network": network,
    }


class ProfileRollbackError(RuntimeError):
    """The router could not confirm the previous profile is running."""


class ManagerApp:
    def __init__(self, root: tk.Tk, language: str = "ru"):
        self.root = root
        self.language = language
        self.root.title(APP_NAME)
        self.root.geometry("1140x760")
        self.root.minsize(930, 640)
        desktop_ui.configure(root)
        self.connecting = False
        self.closing = threading.Event()
        self.startup_retry = None
        self.startup_preferences = None
        self.startup_enabled = False
        self.startup_error = None
        if os.name == "nt":
            import windows_startup
            try:
                self.startup_enabled = windows_startup.enabled()
                if self.startup_enabled:
                    self.startup_preferences = windows_startup.load_options()
            except OSError as exc:
                self.startup_error = str(exc)
        self.stats_visible = False
        self.files_loaded = False
        self.ssh: RouterSSH | None = None
        self.can_reconnect_router = False
        self.profiles: list[dict] = []
        self.ping_running = False
        self.subscriptions: list[dict] = []
        self.active_subscription_ids: list[str] = []
        self.subscription_busy = False
        self.subscription_load_error: str | None = None
        self.password_load_error: str | None = None
        self.stats_running = False
        self.stats_after_id = None
        self.stats_previous: dict | None = None
        self.stats_previous_time: float | None = None
        self.domains: list[str] = []
        self.domain_baseline: set[str] = set()
        self.full_vpn_exceptions = tk.StringVar()
        self.file_path_var = tk.StringVar(value="/")
        self.open_file_path: str | None = None
        self.open_file_mode: int | None = None
        self.router_directory_entries: list = []
        self.folder_history = []
        self.folder_index = -1
        self.folder_request = 0
        self.console_busy = False

        options = self.startup_preferences or {}
        self.host_var = tk.StringVar(value=options.get("host", "192.168.8.1"))
        self.user_var = tk.StringVar(value=options.get("user", "root"))
        self.password_var = tk.StringVar()
        self.remember_password_var = tk.BooleanVar(value=False)
        self.status_var = tk.StringVar(value=tr("Не подключено"))
        self.engine_var = tk.StringVar(value=tr("Основной прокси: неизвестно"))
        self.profile_var = tk.StringVar()
        self.domain_var = tk.StringVar()
        self.subscription_name_var = tk.StringVar()
        self.subscription_url_var = tk.StringVar()
        self.subscription_status_var = tk.StringVar(value=tr("Подписок пока нет"))
        self.stats_auto_var = tk.BooleanVar(value=True)
        self.stats_status_var = tk.StringVar(value=tr("Подключись к роутеру, чтобы начать сбор статистики"))
        self.proxy_status_var = tk.StringVar(value=tr("Статус прокси неизвестен"))
        self.proxy_status_running = False
        self.overview_request = 0
        self.overview_after = None
        self.overview_busy = False
        self.overview_shown = False
        self.overview_route = None
        self.stats_vars = {
            "cpu": tk.StringVar(value="—"),
            "memory": tk.StringVar(value="—"),
            "load": tk.StringVar(value="—"),
            "uptime": tk.StringVar(value="—"),
            "disk": tk.StringVar(value="—"),
        }

        try:
            self.subscriptions = SubscriptionVault.load()
        except Exception as exc:
            self.subscription_load_error = str(exc)
        try:
            saved_password = RouterPasswordVault.load()
            if saved_password:
                self.password_var.set(saved_password)
                self.remember_password_var.set(True)
        except Exception as exc:
            self.password_load_error = str(exc)

        self.auto_cancel = None
        self.auto_current = None
        self.auto_profile = None
        self.pinned = None
        self.pinned_watch = None
        self.pinned_deadline = None
        appdata = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Roaming")
        self.event_history = EventHistory(os.path.join(appdata, "FlintProxyManager", "events.json"))
        self.vpn_expiry_seen = {row['id'] for row in self.event_history.items
                                if row['code'] == 'rollback_timeout' and row.get('id')}
        self._build_ui()
        self.refresh_subscription_list()
        if self.subscription_load_error:
            self.log(tr("Не удалось открыть зашифрованные подписки: {0}", self.subscription_load_error))
        if self.password_load_error:
            self.log(tr("Не удалось открыть сохранённый пароль: {0}", self.password_load_error))
        if self.startup_error:
            self.log(tr("Не удалось прочитать параметры автозапуска: {0}", self.startup_error))
        self.tray = None
        if os.name == "nt":
            try:
                from windows_tray import WindowsTray
                self.tray = WindowsTray(root, APP_NAME, self.restore_window, self.close)
            except (OSError, tk.TclError) as exc:
                self.log(tr("Значок в области уведомлений недоступен: {0}", exc))
        self.root.protocol("WM_DELETE_WINDOW", self.hide_window if self.tray else self.close)

    def _build_ui(self) -> None:
        shell = ttk.Frame(self.root, style="Page.TFrame")
        shell.pack(fill="both", expand=True)
        workspace = ttk.Frame(shell, padding=(14, 12, 14, 0), style="Page.TFrame")
        workspace.pack(side="right", fill="both", expand=True)
        heading = ttk.Frame(workspace, style="Page.TFrame")
        heading.pack(fill="x", pady=(0, 9))
        self.page_title = ttk.Label(heading, style="Title.TLabel")
        self.page_title.pack(side="left")
        self.status_badge = tk.Label(heading, textvariable=self.status_var, padx=10, pady=4,
                                     bg="#E2E9F3", fg="#344C68", font=("Segoe UI", 10, "bold"))
        self.status_badge.pack(side="right")

        notebook = ttk.Notebook(workspace, style="Pages.TNotebook")
        notebook.pack(fill="both", expand=True)

        self._build_connection_overview(notebook)

        proxy_tab = ttk.Frame(notebook, padding=10)
        notebook.add(proxy_tab, text=tr("Серверы"))
        ttk.Label(proxy_tab, text=tr("Вставь ссылку/подписку Happ (VLESS, VMess, Trojan, Shadowsocks, SOCKS, Hysteria 2) или Xray JSON:")).pack(anchor="w")
        self.profile_text = tk.Text(proxy_tab, height=5, width=1, wrap="word")
        self.profile_text.pack(fill="x", pady=6)
        buttons = ttk.Frame(proxy_tab)
        buttons.pack(fill="x")
        ttk.Button(buttons, text=tr("Вставить из буфера"),
                   command=desktop_ui.bind_link_paste(self.profile_text)).pack(side="left", padx=(0, 6))
        ttk.Button(buttons, text=tr("Загрузить профили / подписку"), command=self.load_profiles).pack(side="left")
        ttk.Button(buttons, text=tr("Проверить задержку и выбрать лучший"), command=self.ping_profiles).pack(side="left", padx=(6, 0))
        selected = ttk.Frame(proxy_tab)
        selected.pack(fill="x", pady=(10, 0))
        ttk.Label(selected, text=tr("Профиль:")).pack(side="left", padx=(0, 8))
        self.profile_combo = ttk.Combobox(selected, textvariable=self.profile_var, state="readonly", width=28)
        self.profile_combo.pack(side="left", fill="x", expand=True)
        self.ping_var = tk.StringVar(value=tr("Пинг ещё не измерялся"))
        ttk.Label(proxy_tab, textvariable=self.ping_var).pack(anchor="w", pady=(5, 0))
        ttk.Label(proxy_tab, textvariable=self.engine_var).pack(anchor="w", pady=(12, 2))
        action_frame = ttk.LabelFrame(proxy_tab, text=tr("Куда применить выбранный профиль"), padding=8)
        action_frame.pack(fill="x", pady=6)
        ttk.Button(action_frame, text=tr("Только Discord Voice"), command=self.apply_discord).pack(side="left", padx=4)
        ttk.Button(action_frame, text=tr("Применить выбранный профиль"), command=self.apply_general).pack(side="left", padx=4)
        ttk.Button(action_frame, text=tr("Включить текущую Hysteria"), command=self.use_hysteria).pack(side="left", padx=4)
        ttk.Label(proxy_tab, text=tr("Импортируй поддерживаемый Happ-профиль, Xray JSON или выбери сервер из подписок. Кнопка Discord Voice принимает только VLESS; остальные профили можно применить как основной прокси."), wraplength=760).pack(anchor="w", pady=6)

        automatic = ttk.Frame(notebook, padding=12)
        notebook.add(automatic, text=tr("Автовыбор"))
        options = self.startup_preferences or {}
        self.auto_minutes = tk.StringVar(value=str(options.get("minutes", 15)))
        modes = ttk.Frame(automatic)
        modes.pack(fill="x", pady=(0, 7))
        self.auto_mode = tk.StringVar(value=options.get("mode", "latency"))
        self.auto_mode_buttons = []
        for label, value in (("По задержке", "latency"), ("По качеству связи", "quality")):
            button = ttk.Radiobutton(modes, text=tr(label), value=value, variable=self.auto_mode)
            button.pack(side="left", padx=(0, 14))
            self.auto_mode_buttons.append(button)
        self.auto_follow_voice = tk.BooleanVar(value=options.get("follow_voice", True))
        voice_button = ttk.Checkbutton(automatic, text=tr("Переключать Discord Voice вместе с основным сервером"),
                                       variable=self.auto_follow_voice)
        voice_button.pack(anchor="w", pady=(0, 7))
        self.auto_mode_buttons.append(voice_button)
        self.auto_keep_awake = tk.BooleanVar(value=options.get("keep_awake", False))
        if os.name == "nt":
            awake_button = ttk.Checkbutton(automatic, text=tr("Не переводить ПК в сон во время автовыбора"),
                                           variable=self.auto_keep_awake)
            awake_button.pack(anchor="w", pady=(0, 7))
            self.auto_mode_buttons.append(awake_button)
        ttk.Label(automatic, wraplength=680, justify="left", text=tr(
            "Режим качества проверяет скорость и сбои. До 10 МБ тестовых загрузок за цикл."
        )).pack(anchor="w", pady=(0, 7))

        ttk.Label(automatic, text=tr("Проверка туннеля каждые {0} с. При сбое резерв подбирается сразу.",
                                     auto_failover.CHECK_SECONDS), wraplength=680).pack(anchor="w", pady=(0, 7))
        timing = ttk.Frame(automatic)
        timing.pack(fill="x")
        ttk.Label(timing, text=tr("Интервал после окончания замера, минут")).pack(side="left")
        ttk.Spinbox(timing, from_=1, to=1440, textvariable=self.auto_minutes, width=8).pack(side="left", padx=8)
        controls = ttk.Frame(automatic)
        controls.pack(fill="x", pady=6)
        self.auto_button = ttk.Button(controls, text=tr("Запустить автовыбор"), command=self.toggle_auto)
        self.auto_button.pack(side="left")
        ttk.Button(controls, text=tr("Свернуть в фон"), command=self.hide_window).pack(side="left", padx=8)
        self.auto_status = tk.StringVar(value=tr("Перед каждым замером обновляются все сохранённые подписки."))
        ttk.Label(automatic, textvariable=self.auto_status, wraplength=720, justify="left").pack(anchor="w")
        fixed = ttk.LabelFrame(automatic, text=tr("Постоянный сервер для приложений"), padding=8)
        fixed.pack(fill="x", pady=12)
        ttk.Button(fixed, text=tr("Закрепить выбранный во вкладке «Серверы»"), command=self.start_pinned).pack(anchor="w")
        self.fixed_label = tk.StringVar(value=tr("Для приложений с поддержкой SOCKS5."))
        ttk.Label(fixed, textvariable=self.fixed_label).pack(anchor="w", pady=4)
        lifetime = ttk.Frame(fixed)
        lifetime.pack(fill="x", pady=4)
        self.pinned_minutes = tk.StringVar(value="0")
        ttk.Label(lifetime, text=tr("Отключить через (мин., 0 — без таймера)")).pack(side="left")
        ttk.Spinbox(lifetime, from_=0, to=10080, textvariable=self.pinned_minutes, width=6).pack(side="left", padx=6)
        self.pinned_timer_button = ttk.Button(lifetime, text=tr("Применить таймер"),
                                            command=self.update_pinned_timer, state="disabled")
        self.pinned_timer_button.pack(side="left")
        self.pinned_activity = tk.StringVar()
        ttk.Label(fixed, textvariable=self.pinned_activity, wraplength=650).pack(anchor="w", pady=(0, 4))

        ttk.Button(fixed, text=tr("Открыть Chrome или Edge через постоянный сервер"), command=self.open_pinned_browser).pack(anchor="w")
        ttk.Button(fixed, text=tr("Открыть программу (.exe)…"), command=self.open_pinned_exe).pack(anchor="w")
        ttk.Button(fixed, text=tr("Экспорт туннеля для виртуальной машины…"), command=self.export_guest_tunnel).pack(anchor="w")
        pinned_actions = ttk.Frame(fixed)
        pinned_actions.pack(fill="x", pady=4)
        self.pinned_speed_button = ttk.Button(pinned_actions, text=tr("Проверить скорость постоянного сервера"),
                                             command=self.check_pinned_speed, state="disabled")
        self.pinned_speed_button.pack(side="left")
        ttk.Button(pinned_actions, text=tr("Отключить постоянный сервер"), command=self.stop_pinned).pack(side="left", padx=8)
        self.pinned_speed_result = tk.StringVar()
        ttk.Label(fixed, textvariable=self.pinned_speed_result, wraplength=680, justify="left").pack(anchor="w")

        sites_tab = ttk.Frame(notebook, padding=10)
        notebook.add(sites_tab, text=tr("Сайты"))
        ttk.Label(sites_tab, text=tr("Домены из этого списка идут через текущий основной прокси (ai_proxy). Можно вставить домен или полный URL. Поддомены googlevideo.com автоматически объединяются в googlevideo.com для YouTube-видео."), wraplength=760).pack(anchor="w")
        add_row = ttk.Frame(sites_tab)
        add_row.pack(fill="x", pady=7)
        self.domain_entry = ttk.Entry(add_row, textvariable=self.domain_var)
        self.domain_entry.pack(side="left", fill="x", expand=True)
        self.domain_entry.bind("<<Paste>>", self.paste_domains)
        self.domain_entry.bind("<Return>", lambda _: self.add_domain())
        ttk.Button(add_row, text=tr("Вставить из буфера"), command=self.paste_domains).pack(side="left", padx=(5, 0))
        ttk.Button(add_row, text=tr("Добавить"), command=self.add_domain).pack(side="left", padx=5)
        self.domain_feedback = tk.StringVar()
        ttk.Label(sites_tab, textvariable=self.domain_feedback, wraplength=760).pack(anchor="w")
        self.domain_list = tk.Listbox(sites_tab, height=12, selectmode=tk.EXTENDED)
        self.domain_list.pack(fill="both", expand=True, pady=4)
        domain_buttons = ttk.Frame(sites_tab)
        domain_buttons.pack(fill="x")
        ttk.Button(domain_buttons, text=tr("Удалить выбранные"), command=self.remove_domains).pack(side="left")
        ttk.Button(domain_buttons, text=tr("Добавить домены YouTube"), command=self.add_youtube_domains).pack(side="left", padx=(6, 0))
        ttk.Button(domain_buttons, text=tr("Добавить зону .jp"), command=self.add_japan_zone).pack(
            side="left", padx=(6, 0))
        presets = ttk.LabelFrame(sites_tab, text=tr("Готовые наборы доменов"), padding=6)
        presets.pack(fill="x", pady=(6, 0))
        for service, domains in SERVICE_DOMAIN_PRESETS.items():
            ttk.Button(presets, text=service, command=lambda domains=domains: self.add_domain_preset(domains)).pack(
                side="left", padx=(0, 5))
        all_preset_domains = tuple(domain for domains in SERVICE_DOMAIN_PRESETS.values() for domain in domains)
        ttk.Button(presets, text=tr("Добавить все наборы"),
                   command=lambda: self.add_domain_preset(all_preset_domains)).pack(side="left")
        site_checks = ttk.Frame(sites_tab)
        site_checks.pack(fill="x", pady=(5, 0))
        self.video_check_button = ttk.Button(site_checks, text=tr("Проверить видеосервер"), command=self.check_video_host)
        self.video_check_button.pack(side="left", padx=5)
        ttk.Button(site_checks, text=tr("Применить список к роутеру"), command=self.apply_domains).pack(side="right")
        ttk.Label(sites_tab, text=tr("После добавления устройства должны использовать Flint 2 как DNS; иногда нужно переподключить сайт, чтобы он запросил DNS заново."), wraplength=760).pack(anchor="w", pady=(8, 0))

        stats_tab = ttk.Frame(notebook, padding=10)
        notebook.add(stats_tab, text=tr("Статистика"))
        proxy_actions = ttk.LabelFrame(stats_tab, text=tr("Прокси на роутере"), padding=6)
        proxy_actions.pack(fill="x", pady=(0, 8))
        ttk.Label(proxy_actions, textvariable=self.proxy_status_var, wraplength=740).pack(anchor="w", pady=(0, 5))
        ttk.Button(proxy_actions, text=tr("Проверить статус"), command=self.check_proxy_status).pack(side="left", padx=(0, 5))
        ttk.Button(proxy_actions, text=tr("Перезапустить активный прокси"), command=self.restart_active_proxy).pack(side="left", padx=5)
        stats_actions = ttk.Frame(stats_tab)
        stats_actions.pack(fill="x", pady=(0, 8))
        ttk.Button(stats_actions, text=tr("Обновить сейчас"), command=self.refresh_stats).pack(side="left")
        ttk.Checkbutton(stats_actions, text=tr("Обновлять автоматически каждые 5 секунд"), variable=self.stats_auto_var, command=self.toggle_stats_auto).pack(side="left", padx=10)
        ttk.Label(stats_tab, textvariable=self.stats_status_var).pack(anchor="w", pady=(0, 8))
        stats_grid = ttk.Frame(stats_tab)
        stats_grid.pack(fill="x")
        stat_rows = [("CPU", "cpu"), (tr("Память"), "memory"), (tr("Средняя нагрузка (1 / 5 / 15 мин)"), "load"), (tr("Время работы"), "uptime"), (tr("Хранилище /overlay"), "disk")]
        for row, (label, key) in enumerate(stat_rows):
            ttk.Label(stats_grid, text=label + ":", width=38).grid(row=row, column=0, sticky="w", pady=3)
            ttk.Label(stats_grid, textvariable=self.stats_vars[key]).grid(row=row, column=1, sticky="w", pady=3)
        ttk.Label(stats_tab, text=tr("Скорость интерфейсов")).pack(anchor="w", pady=(12, 4))
        self.stats_network = ttk.Treeview(stats_tab, columns=("interface", "rx", "tx"), show="headings", height=5)
        self.stats_network.heading("interface", text=tr("Интерфейс"))
        self.stats_network.heading("rx", text=tr("Получение"))
        self.stats_network.heading("tx", text=tr("Передача"))
        self.stats_network.column("interface", width=240, anchor="w")
        self.stats_network.column("rx", width=180, anchor="e")
        self.stats_network.column("tx", width=180, anchor="e")
        self.stats_network.pack(fill="x")
        ttk.Label(stats_tab, text=tr("Скорость рассчитывается по счётчикам интерфейсов; WAN определяется по маршруту до интернета, LAN — br-lan."), wraplength=760).pack(anchor="w", pady=(8, 0))

        subscriptions_tab = ttk.Frame(notebook, padding=10)
        notebook.add(subscriptions_tab, text=tr("Подписки"))
        ttk.Label(subscriptions_tab, text=tr("Добавляй ссылки подписок Happ или других провайдеров. Список и кэш серверов хранятся локально в зашифрованном виде."), wraplength=760).pack(anchor="w")
        sub_form = ttk.Frame(subscriptions_tab)
        sub_form.pack(fill="x", pady=(8, 5))
        ttk.Label(sub_form, text=tr("Название")).grid(row=0, column=0, sticky="w")
        ttk.Entry(sub_form, textvariable=self.subscription_name_var).grid(row=0, column=1, padx=6, pady=4, sticky="ew")
        ttk.Label(sub_form, text=tr("URL подписки")).grid(row=1, column=0, sticky="w")
        self.subscription_url_entry = ttk.Entry(sub_form, textvariable=self.subscription_url_var)
        self.subscription_url_entry.grid(row=1, column=1, padx=6, sticky="ew")
        ttk.Button(sub_form, text=tr("Вставить из буфера"),
                   command=desktop_ui.bind_link_paste(self.subscription_url_entry)).grid(row=1, column=2)
        ttk.Button(sub_form, text=tr("Добавить"), command=self.add_subscription).grid(row=1, column=3, padx=(5, 0))
        sub_form.columnconfigure(1, weight=1)
        self.subscription_list = tk.Listbox(subscriptions_tab, height=12, selectmode=tk.EXTENDED, exportselection=False)
        self.subscription_list.pack(fill="both", expand=True, pady=4)
        sub_buttons = ttk.Frame(subscriptions_tab)
        sub_buttons.pack(fill="x", pady=4)
        ttk.Button(sub_buttons, text=tr("Обновить выбранные"), command=self.update_selected_subscriptions).pack(side="left", padx=(0, 5))
        ttk.Button(sub_buttons, text=tr("Обновить все"), command=self.update_all_subscriptions).pack(side="left", padx=5)
        ttk.Button(sub_buttons, text=tr("Показать серверы выбранных"), command=self.use_selected_subscriptions).pack(side="left", padx=5)
        ttk.Button(sub_buttons, text=tr("Удалить"), command=self.remove_subscriptions).pack(side="right")
        ttk.Label(subscriptions_tab, textvariable=self.subscription_status_var).pack(anchor="w", pady=(5, 0))

        console_tab = ttk.Frame(notebook, padding=10)
        notebook.add(console_tab, text=tr("Консоль"))
        ttk.Label(console_tab, text=tr("Команды выполняются на роутере от имени подключённого пользователя SSH. Каждая команда запускается отдельно; интерактивные программы вроде vi не поддерживаются."), wraplength=950).pack(anchor="w", pady=(0, 6))
        self.console_output = tk.Text(console_tab, wrap="word", state="disabled", font=("Consolas", 10))
        self.console_output.pack(fill="both", expand=True)
        console_input = ttk.Frame(console_tab)
        console_input.pack(fill="x", pady=(7, 0))
        ttk.Label(console_input, text="$", font=("Consolas", 10)).pack(side="left", padx=(0, 5))
        self.console_command_var = tk.StringVar()
        self.console_entry = ttk.Entry(console_input, textvariable=self.console_command_var, font=("Consolas", 10))
        self.console_entry.pack(side="left", fill="x", expand=True)
        self.console_entry.bind("<Return>", self.run_console_command)
        ttk.Button(console_input, text=tr("Выполнить"), command=self.run_console_command).pack(side="left", padx=(6, 0))

        files_tab = ttk.Frame(notebook, padding=10)
        notebook.add(files_tab, text=tr("Файлы роутера"))
        ttk.Label(files_tab, text=tr("Просмотр каталогов и редактирование UTF-8 текстовых файлов. Для сохранения нужны права SSH-пользователя."), wraplength=950).pack(anchor="w", pady=(0, 6))
        location = ttk.Frame(files_tab)
        location.pack(fill="x", pady=(0, 6))
        self.back_button = ttk.Button(location, text=tr("← Назад"), command=lambda: self.visit_previous_folder(-1), state="disabled")
        self.back_button.pack(side="left")
        self.forward_button = ttk.Button(location, text=tr("Вперёд →"), command=lambda: self.visit_previous_folder(1), state="disabled")
        self.forward_button.pack(side="left")
        self.file_path_entry = ttk.Entry(location, textvariable=self.file_path_var)
        self.file_path_entry.pack(side="left", fill="x", expand=True, padx=5)
        self.file_path_entry.bind("<Return>", lambda _event: self.load_router_directory())
        ttk.Button(location, text=tr("Открыть каталог"), command=self.load_router_directory).pack(side="left")
        ttk.Button(location, text=tr("Вверх"), command=self.router_directory_up).pack(side="left", padx=(5, 0))
        ttk.Button(location, text=tr("Обновить"), command=self.load_router_directory).pack(side="left", padx=(5, 0))
        file_body = ttk.Panedwindow(files_tab, orient="horizontal")
        file_body.pack(fill="both", expand=True)
        directory_frame = ttk.Frame(file_body)
        file_body.add(directory_frame, weight=1)
        self.router_file_list = ttk.Treeview(directory_frame, columns=("name", "kind", "size"), show="headings", selectmode="browse")
        for column, title, width in [("name", tr("Имя"), 195), ("kind", tr("Тип"), 75), ("size", tr("Размер"), 95)]:
            self.router_file_list.heading(column, text=title)
            self.router_file_list.column(column, width=width, minwidth=55, anchor="e" if column == "size" else "w")
        self.router_file_list.pack(side="left", fill="both", expand=True)
        file_scroll = ttk.Scrollbar(directory_frame, orient="vertical", command=self.router_file_list.yview)
        file_scroll.pack(side="right", fill="y")
        self.router_file_list.configure(yscrollcommand=file_scroll.set)
        self.router_file_list.bind("<Double-Button-1>", self.open_selected_router_file)
        self.router_file_list.bind("<Return>", self.open_selected_router_file)
        self.router_file_list.bind("<BackSpace>", lambda _: self.router_directory_up())
        self.router_file_list.bind("<F5>", lambda _: self.load_router_directory())
        editor_frame = ttk.Frame(file_body)
        file_body.add(editor_frame, weight=3)
        self.editor_title = ttk.Label(editor_frame, text=tr("Текстовый редактор"))
        self.editor_title.pack(anchor="w")
        self.file_editor = tk.Text(editor_frame, width=36, wrap="none", undo=True, font=("Consolas", 10))
        self.file_editor.bind("<Control-s>", lambda _: self.save_router_file() or "break")
        self.file_editor.pack(side="left", fill="both", expand=True)
        editor_scroll = ttk.Scrollbar(editor_frame, orient="vertical", command=self.file_editor.yview)
        editor_scroll.pack(side="right", fill="y")
        self.file_editor.configure(yscrollcommand=editor_scroll.set)
        file_actions = ttk.Frame(files_tab)
        file_actions.pack(fill="x", pady=(6, 0))
        self.open_file_status_var = tk.StringVar(value=tr("Дважды щёлкни по текстовому файлу, чтобы открыть его"))
        ttk.Label(file_actions, textvariable=self.open_file_status_var).pack(side="left", fill="x", expand=True)
        ttk.Button(file_actions, text=tr("Сохранить файл"), command=self.save_router_file).pack(side="right")

        self._build_event_history(notebook)

        settings = ttk.Frame(notebook, padding=14)
        notebook.add(settings, text=tr("Настройки"))
        ttk.Label(settings, text=tr("Язык интерфейса")).pack(anchor="w")
        language_codes = tuple(LANGUAGES)
        language_picker = ttk.Combobox(settings, values=tuple(LANGUAGES.values()), state="readonly", width=22)
        language_picker.current(language_codes.index(self.language))
        language_picker.pack(anchor="w", pady=6)
        ttk.Label(settings, text=tr("Язык изменится при следующем запуске программы.")).pack(anchor="w")
        feedback = tk.StringVar()

        def save_selected_language():
            selected = language_codes[language_picker.current()]
            try:
                save_language(selected)
            except OSError as exc:
                messagebox.showerror(tr("Настройки"), tr("Не удалось сохранить язык: {0}", exc))
                return
            feedback.set(tr("Выбор языка сохранён. Выйди из приложения через меню в трее и запусти его снова.")
                         if selected != self.language else "")

        ttk.Button(settings, text=tr("Сохранить"), command=save_selected_language).pack(anchor="w", pady=(10, 4))
        ttk.Label(settings, textvariable=feedback, wraplength=640).pack(anchor="w")

        if os.name == "nt":
            startup = ttk.LabelFrame(settings, text=tr("Автозапуск Windows"), padding=10)
            startup.pack(fill="x", pady=(16, 0))
            self.startup_var = tk.BooleanVar(value=self.startup_enabled)
            ttk.Checkbutton(startup, text=tr("Запускать приложение и автовыбор при входе в Windows"),
                            variable=self.startup_var).pack(anchor="w")
            ttk.Label(startup, wraplength=640, text=tr(
                "Используются текущий адрес роутера и параметры вкладки «Автовыбор». Нужны подписка и сохранённый пароль."
            )).pack(anchor="w", pady=6)
            ttk.Button(startup, text=tr("Сохранить автозапуск"), command=self.save_startup).pack(anchor="w")
            self.startup_feedback = tk.StringVar()
            ttk.Label(startup, textvariable=self.startup_feedback, wraplength=640).pack(anchor="w")

        self.navigation = desktop_ui.Navigation(shell, notebook)
        footer = ttk.Frame(workspace, style="Page.TFrame")
        footer.pack(fill="x", pady=(6, 8))
        log_body = ttk.Frame(workspace)
        self.output = tk.Text(log_body, height=5, width=1, wrap="word", state="disabled")
        log_scroll = ttk.Scrollbar(log_body, orient="vertical", command=self.output.yview)
        log_scroll.pack(side="right", fill="y")
        self.output.configure(yscrollcommand=log_scroll.set)
        self.output.pack(side="left", fill="both", expand=True)

        def toggle_log():
            if log_body.winfo_manager():
                log_body.pack_forget()
                log_button.configure(text=tr("Показать вывод"))
            else:
                log_body.pack(fill="x", pady=(0, 8))
                log_button.configure(text=tr("Скрыть вывод"))

        log_button = ttk.Button(footer, text=tr("Показать вывод"), command=toggle_log)
        log_button.pack(side="right")
        self.page_widgets = notebook
        self.stats_tab = str(stats_tab)
        self.files_tab = str(files_tab)
        notebook.bind("<<NotebookTabChanged>>", self.on_page_changed, add=True)
        self.root.bind("<Map>", self.on_window_map, add=True)
        self.root.bind("<Unmap>", self.on_window_unmap, add=True)
        self.on_page_changed()

    def _build_connection_overview(self, notebook):
        tab = ttk.Frame(notebook, padding=12)
        notebook.add(tab, text=tr("Подключение"))
        connection = ttk.LabelFrame(tab, text=tr("Подключение к Flint 2"), padding=10)
        connection.pack(fill="x", pady=(0, 12))
        for column, (label, variable, show, width) in enumerate((
            ("Адрес", self.host_var, "", 18),
            ("Пользователь", self.user_var, "", 10),
            ("Пароль", self.password_var, "•", 15),
        )):
            ttk.Label(connection, text=tr(label), style="Muted.TLabel").grid(row=0, column=column, sticky="w")
            entry = ttk.Entry(connection, textvariable=variable, show=show, width=width)
            entry.grid(row=1, column=column, sticky="ew", padx=(0, 8), pady=(3, 0))
            entry.bind("<Return>", lambda _: self.connect_router())
            connection.columnconfigure(column, weight=1)
        self.connect_button = ttk.Button(connection, text=tr("Подключить"), style="Accent.TButton",
                                         command=self.connect_router)
        self.connect_button.grid(row=1, column=3, sticky="ew")
        self.remember_password_button = ttk.Checkbutton(
            connection, text=tr("Запомнить пароль"), variable=self.remember_password_var,
            command=self.remember_password_changed)
        self.remember_password_button.grid(row=2, column=0, columnspan=4, sticky="w", pady=(6, 0))
        self.region_panel = ttk.Frame(connection)
        self.region_panel.grid(row=3, column=0, columnspan=4, sticky="ew", pady=(6, 0))
        self.region_label = ttk.Label(self.region_panel, style="Muted.TLabel")
        self.region_label.pack(side="left")
        self.region_button = ttk.Button(self.region_panel, text=tr("Сменить регион CN → US…"),
                                        command=self.change_factory_region)
        self.region_panel.grid_remove()
        summary = ttk.LabelFrame(tab, text=tr("Состояние Flint 2"), padding=11)
        summary.pack(fill="x")
        self.overview_fields = {}

        def add_row(parent, row, label, key):
            value = self.overview_fields[key] = tk.StringVar(value="—")
            ttk.Label(parent, text=tr(label)).grid(row=row, column=0, sticky="nw", padx=(0, 18), pady=4)
            ttk.Label(parent, textvariable=value, wraplength=500, justify="left").grid(
                row=row, column=1, sticky="w", pady=4)

        for column, (label, key) in enumerate((
                ("Режим маршрутизации", "mode"), ("Прокси на роутере", "proxy"), ("DNS на роутере", "dns_mode"))):
            value = self.overview_fields[key] = tk.StringVar(value="—")
            card = ttk.Frame(summary, padding=(6, 3))
            card.grid(row=0, column=column, sticky="nsew", padx=3)
            summary.columnconfigure(column, weight=1, uniform="metrics")
            ttk.Label(card, text=tr(label), style="Caption.TLabel", wraplength=165).pack(anchor="w")
            ttk.Label(card, textvariable=value, style="Metric.TLabel", wraplength=205,
                      justify="left").pack(anchor="w", pady=(5, 0))

        check = ttk.LabelFrame(tab, text=tr("Проверка с этого ПК"), padding=12)
        check.pack(fill="x", pady=(10, 0))
        add_row(check, 0, "Внешний IPv4", "ipv4")
        add_row(check, 1, "Внешний IPv6", "ipv6")
        add_row(check, 2, "Ответ на запрос DNS", "dns")
        self.overview_hint = tk.StringVar(value=tr("Проверка отправит запросы Cloudflare. Результат относится к этому ПК и контрольным адресам."))
        ttk.Label(check, textvariable=self.overview_hint, wraplength=650, justify="left").grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(7, 4))
        actions = ttk.Frame(tab)
        actions.pack(fill="x", pady=10)
        ttk.Button(actions, text=tr("Обновить"), command=self.refresh_overview).pack(side="left", padx=(0, 8))
        self.overview_probe = ttk.Button(actions, text=tr("Проверить интернет и DNS"),
                                         state="disabled", command=lambda: self.refresh_overview(probe=True))
        self.overview_probe.pack(side="left")
        controls = ttk.Frame(tab)
        controls.pack(fill="x")
        ttk.Button(controls, text=tr("Полный VPN…"), style="Accent.TButton",
                   command=self.full_vpn_dialog).pack(side="left")
        ttk.Button(controls, text=tr("Настройка маршрутизации"), command=self.routing_setup).pack(side="left", padx=6)
        ttk.Button(controls, text=tr("Резервные копии…"), command=self.router_backups).pack(side="left")

        def tab_changed(_event):
            self.overview_shown = notebook.select() == str(tab)
            if self.overview_shown and self.window_visible():
                self.refresh_overview()
            else:
                self.cancel_overview_timer()

        notebook.bind("<<NotebookTabChanged>>", tab_changed, add=True)

    def window_visible(self):
        return self.root.state() == "normal" or self.root.state() == "zoomed"

    def on_page_changed(self, _event=None):
        page = self.page_widgets.select()
        if not page:
            return
        self.page_title.configure(text=self.page_widgets.tab(page, "text"))
        self.stats_visible = page == self.stats_tab
        if self.stats_visible and self.stats_auto_var.get() and self.window_visible() and self.ssh:
            self.schedule_stats(0)
        else:
            self.cancel_stats_timer()
        if page == self.files_tab and self.ssh and not self.files_loaded:
            self.files_loaded = True
            self.load_router_directory()

    def on_window_map(self, event):
        if event.widget is self.root:
            self.on_page_changed()
            if self.overview_shown:
                self.refresh_overview()

    def on_window_unmap(self, event):
        if event.widget is self.root:
            self.cancel_stats_timer()
            self.cancel_overview_timer()

    def cancel_overview_timer(self):
        if self.overview_after is not None:
            self.root.after_cancel(self.overview_after)
            self.overview_after = None

    def reset_overview(self):
        self.cancel_overview_timer()
        self.overview_request += 1
        self.overview_busy = False
        self.overview_route = None
        self.overview_probe.state(["disabled"])
        for value in self.overview_fields.values():
            value.set("—")
        self.overview_hint.set(tr("Проверка отправит запросы Cloudflare. Результат относится к этому ПК и контрольным адресам."))

    def refresh_overview(self, probe=False):
        self.cancel_overview_timer()
        if self.overview_busy or self.connecting:
            return
        try:
            ssh = self.require_connection()
        except RuntimeError:
            self.reset_overview()
            if self.ssh is not None:
                self.status_var.set(tr("Не подключено"))
                self.status_badge.configure(bg="#E2E9F3", fg="#344C68")
            return
        self.overview_busy = True
        self.overview_probe.state(["disabled"])
        request = self.overview_request

        if probe:
            for field in ("ipv4", "ipv6", "dns"):
                self.overview_fields[field].set("—")
            self.overview_hint.set(tr("Проверяю подключение…"))

        def worker():
            try:
                state = connection_status.read_router_state(ssh)
            except Exception:
                state = None
            checks = None
            if probe and state is not None:
                checks = connection_status.check_internet(ssh.host)
            self.root.after(0, self.finish_overview, request, state, checks, probe)

        threading.Thread(target=worker, daemon=True).start()

    def finish_overview(self, request, state, checks, probe):
        if request != self.overview_request:
            return
        self.overview_busy = False
        self.overview_probe.state(["!disabled"] if state is not None else ["disabled"])
        fields = self.overview_fields
        if state is None:
            for value in fields.values():
                value.set("—")
            fields["mode"].set(tr("Не удалось прочитать состояние роутера."))
            self.overview_route = None
            self.overview_hint.set(tr("Проверка не завершилась. Переподключись к роутеру."))
        else:
            route = (state.mode, state.tunnel, state.exit_ip, state.engine, state.selective, state.doh)
            if route != self.overview_route and not probe:
                for field in ("ipv4", "ipv6", "dns"):
                    fields[field].set("—")
                self.overview_hint.set(tr("Проверка отправит запросы Cloudflare. Результат относится к этому ПК и контрольным адресам."))
            self.overview_route = route
            modes = {
                "pending": "Полный VPN ждёт подтверждения",
                "active": "Полный VPN включён",
                "degraded": "Полный VPN: часть правил недоступна. Проверь режим или верни прежнюю маршрутизацию.",
                "incomplete": "Полный VPN: включение не завершилось",
            }
            if state.mode == "off":
                mode = tr("Выборочная маршрутизация" if state.selective else "Полный VPN выключен")
            else:
                mode = tr(modes.get(state.mode, "Состояние полного VPN неизвестно."))
            fields["mode"].set(mode)
            engines = {"wireguard": "WireGuard", "hysteria": "Hysteria 2", "xray": "Xray"}
            if state.mode in ("active", "pending"):
                fields["proxy"].set(engines.get(state.tunnel, "—"))
                fields["dns_mode"].set(tr("DNS клиентов направляется в туннель"))
            else:
                engine = engines.get(state.engine)
                fields["proxy"].set(f"{engine} · " + tr("порт отвечает" if state.proxy_listening else "порт не слушает")
                                    if engine else "—")
                if state.mode == "off":
                    fields["dns_mode"].set(tr("Настроен DNS over HTTPS" if state.doh else "DNS over HTTPS не подтверждён"))
                else:
                    fields["dns_mode"].set("—")

            if checks is not None:
                ipv4, ipv6, dns_ok = checks.ipv4, checks.ipv6, checks.dns
                fields["ipv4"].set(ipv4 or tr("Нет ответа от контрольного адреса"))
                fields["ipv6"].set(ipv6 or tr("Нет ответа от контрольного адреса"))
                fields["dns"].set(tr("Flint 2 вернул DNS-ответ" if dns_ok else "Flint 2 не вернул DNS-ответ"))
                if state.mode in ("active", "pending"):
                    if ipv4 is None:
                        hint = tr("Контрольный запрос через туннель не прошёл. Прямой выход доступен только для заданных исключений.")
                    elif not state.exit_ip or ipv4 != state.exit_ip or ipv6:
                        hint = tr("Выход через туннель не подтверждён. Проверь маршрут и IPv6.")
                    else:
                        hint = tr("IPv4 совпал с адресом туннеля при включении. Успешный DNS-ответ не подтверждает путь запроса.")
                else:
                    hint = tr("Показан IP контрольного запроса. Для других сайтов маршрут может отличаться.")
                stamp = datetime.now().strftime("%H:%M:%S")
                self.overview_hint.set(tr("Последняя проверка: {0}", stamp) + "\n" + hint)

        if self.overview_shown and self.window_visible():
            self.overview_after = self.root.after(8000, self.refresh_overview)

    def _build_event_history(self, notebook):
        tab = ttk.Frame(notebook, padding=12)
        notebook.add(tab, text=tr("Журнал событий"))
        self.event_view = ttk.Treeview(tab, columns=("time", "event"), show="headings", selectmode="browse")
        self.event_view.heading("time", text=tr("Время"))
        self.event_view.heading("event", text=tr("Событие"))
        self.event_view.column("time", width=160, stretch=False)
        self.event_view.column("event", width=625, minwidth=625, stretch=True)
        scroll = ttk.Scrollbar(tab, orient="vertical", command=self.event_view.yview)
        scroll.pack(side="right", fill="y")
        horizontal = ttk.Scrollbar(tab, orient="horizontal", command=self.event_view.xview)
        horizontal.pack(side="bottom", fill="x")
        self.event_view.configure(yscrollcommand=scroll.set, xscrollcommand=horizontal.set)
        self.event_view.pack(fill="both", expand=True)
        self.event_notice = tk.StringVar()
        ttk.Label(tab, textvariable=self.event_notice, wraplength=680).pack(anchor="w", pady=6)
        self.refresh_events()

    def refresh_events(self):
        for row in self.event_view.get_children():
            self.event_view.delete(row)
        for stamp, message in self.event_history.rows():
            self.event_view.insert("", "end", values=(stamp, message))
        if not self.event_history.saved:
            notice = "Локальный журнал недоступен. Новые события могут не сохраниться."
        elif not self.event_history.items:
            notice = "Событий пока нет."
        else:
            notice = "Последние 300 событий. Ссылки, имена профилей, пароли и ключи не записываются."
        self.event_notice.set(tr(notice))

    def record_event(self, code, event_id=None):
        if self.event_history.add(code, event_id):
            self.refresh_events()

    def log(self, text: str) -> None:
        # Errors may echo a URL or a value from a router configuration.
        text = re.sub(r"(?im)(\b(?:authorization|proxy-authorization)\s*[:=]\s*)[^\r\n]+", r"\1[redacted]", text)
        text = re.sub(r"(?i)\b(?:https?|vless|vmess|trojan|ss|socks5?|hysteria2|hy2)://[^\s<>\"']+", "[redacted]", text)
        text = re.sub(
            r"""(?ix)\b(password|passwd|private_?key|preshared_?key|token|secret|auth|uuid)\b["']?\s*[:=]\s*
                (?:"[^"\r\n]*"|'[^'\r\n]*'|[^\s,;}]+)""",
            r"\1=[redacted]", text,
        )
        self.output.configure(state="normal")
        self.output.insert("end", text.rstrip() + "\n")
        # Keep the transient output bounded even when the app runs for days.
        rows = int(self.output.index("end-1c").split(".")[0])
        if rows > 600:
            self.output.delete("1.0", f"{rows - 499}.0")
        self.output.see("end")
        self.output.configure(state="disabled")

    def require_connection(self) -> RouterSSH:
        if not self.ssh or not self.ssh.is_connected():
            raise RuntimeError(tr("Сначала подключись к Flint 2."))
        return self.ssh

    def run_console_command(self, _event=None):
        command = self.console_command_var.get().strip()
        if not command or self.console_busy:
            return "break"
        try:
            ssh = self.require_connection()
        except Exception as exc:
            self.append_console(tr("Ошибка: {0}\n", exc))
            return "break"
        self.console_command_var.set("")
        self.append_console(f"$ {command}\n")
        self.console_busy = True

        def worker():
            try:
                status, out, err = ssh.run(command, timeout=120)
                result = out + (f"\n[stderr]\n{err}" if err else "")
                if result and not result.endswith("\n"):
                    result += "\n"
                result += tr("[код завершения: {0}]\n", status)
                self.root.after(0, lambda value=result: self.finish_console_command(value))
            except Exception as exc:
                self.root.after(0, lambda error=str(exc): self.finish_console_command(tr("Ошибка: {0}\n", error)))

        threading.Thread(target=worker, daemon=True).start()
        return "break"

    def append_console(self, text: str) -> None:
        self.console_output.configure(state="normal")
        self.console_output.insert("end", text)
        self.console_output.see("end")
        self.console_output.configure(state="disabled")

    def finish_console_command(self, output: str) -> None:
        self.append_console(output)
        self.console_busy = False

    def visit_previous_folder(self, offset):
        index = self.folder_index + offset
        if 0 <= index < len(self.folder_history):
            self.file_path_var.set(self.folder_history[index])
            self.load_router_directory(index)

    def load_router_directory(self, history_index=None) -> None:
        try:
            ssh = self.require_connection()
            path = self.file_path_var.get().strip()
            if not path.startswith("/"):
                path = "/" + path
            path = posixpath.normpath(path)
        except Exception as exc:
            self.open_file_status_var.set(str(exc))
            return
        self.file_path_var.set(path)
        self.open_file_status_var.set(tr("Загружаю {0}…", path))
        self.folder_request += 1
        request = self.folder_request

        def finish(entries, error):
            if self.ssh is ssh and request == self.folder_request:
                self.finish_router_directory(path, entries, error, history_index)

        def worker():
            try:
                entries = ssh.list_directory(path)
                self.root.after(0, finish, entries, None)
            except Exception as exc:
                self.root.after(0, finish, [], str(exc))

        threading.Thread(target=worker, daemon=True).start()

    def finish_router_directory(self, path: str, entries: list, error: str | None, history_index=None) -> None:
        if error:
            self.open_file_status_var.set(tr("Не удалось открыть каталог: {0}", error))
            return
        self.router_directory_entries = entries
        if history_index is not None:
            self.folder_index = history_index
        elif self.folder_index < 0 or self.folder_history[self.folder_index] != path:
            self.folder_history[self.folder_index + 1:] = [path]
            self.folder_index += 1
        self.back_button.configure(state="normal" if self.folder_index > 0 else "disabled")
        self.forward_button.configure(state="normal" if self.folder_index + 1 < len(self.folder_history) else "disabled")
        self.router_file_list.delete(*self.router_file_list.get_children())
        for index, entry in enumerate(entries):
            directory = stat.S_ISDIR(entry.st_mode)
            kind = tr("Папка") if directory else tr("Файл")
            if stat.S_ISLNK(entry.st_mode):
                kind = tr("Ссылка")
            size = "" if directory else tr("  {0} байт", format(entry.st_size, ","))
            self.router_file_list.insert("", "end", iid=str(index), values=(entry.filename, kind, size))
        self.open_file_status_var.set(tr("{0} — объектов: {1}", path, len(entries)))

    def router_directory_up(self) -> None:
        current = posixpath.normpath(self.file_path_var.get().strip() or "/")
        self.file_path_var.set(posixpath.dirname(current) or "/")
        self.load_router_directory()

    def open_selected_router_file(self, _event=None):
        selection = self.router_file_list.selection()
        if _event is not None and _event.num == 1:
            row = self.router_file_list.identify_row(_event.y)
            selection = (row,) if row else ()
        if not selection:
            return
        entry = self.router_directory_entries[int(selection[0])]
        path = posixpath.join(self.folder_history[self.folder_index], entry.filename)
        if stat.S_ISDIR(entry.st_mode):
            self.file_path_var.set(path)
            self.load_router_directory()
            return
        if not stat.S_ISREG(entry.st_mode):
            self.open_file_status_var.set(tr("Открывать можно только обычные файлы и каталоги."))
            return
        try:
            ssh = self.require_connection()
        except Exception as exc:
            self.open_file_status_var.set(str(exc))
            return
        self.open_file_status_var.set(tr("Открываю {0}…", path))

        def worker():
            try:
                resolved_path = ssh.resolve_file_path(path)
                content, mode = ssh.read_text_file(resolved_path)
                self.root.after(0, lambda: self.finish_open_router_file(resolved_path, content, mode, None))
            except Exception as exc:
                self.root.after(0, lambda error=str(exc): self.finish_open_router_file(path, "", None, error))

        threading.Thread(target=worker, daemon=True).start()
        return "break"

    def finish_open_router_file(self, path: str, content: str, mode: int | None, error: str | None) -> None:
        if error:
            self.open_file_status_var.set(tr("Не удалось открыть файл: {0}", error))
            return
        self.file_editor.delete("1.0", "end")
        self.file_editor.insert("1.0", content)
        self.open_file_path = path
        self.editor_title.configure(text=path)
        self.open_file_mode = mode
        permissions = stat.filemode(mode) if mode is not None else ""
        self.open_file_status_var.set(tr("Открыт: {0}  {1}", path, permissions))

    def save_router_file(self) -> None:
        if not self.open_file_path:
            self.open_file_status_var.set(tr("Сначала открой текстовый файл из списка."))
            return
        try:
            ssh = self.require_connection()
            content = self.file_editor.get("1.0", "end-1c")
            path = self.open_file_path
            mode = self.open_file_mode
        except Exception as exc:
            self.open_file_status_var.set(str(exc))
            return
        self.open_file_status_var.set(tr("Сохраняю {0}…", path))

        def worker():
            try:
                ssh.write_text_file(path, content, mode)
                self.root.after(0, lambda: self.open_file_status_var.set(tr("Сохранено: {0}", path)))
            except Exception as exc:
                self.root.after(0, lambda error=str(exc): self.open_file_status_var.set(tr("Не удалось сохранить: {0}", error)))

        threading.Thread(target=worker, daemon=True).start()

    def check_proxy_status(self) -> None:
        if self.proxy_status_running:
            return
        try:
            ssh = self.require_connection()
        except Exception as exc:
            self.proxy_status_var.set(str(exc))
            return
        self.proxy_status_running = True
        self.proxy_status_var.set(tr("Проверяю процессы и порты…"))
        command = (
            "printf 'engine='; cat /opt/proxy-rules/current_engine; "
            "if netstat -lnp 2>/dev/null | grep -q ':10808 '; then echo xray=up; else echo xray=down; fi; "
            "if netstat -lnp 2>/dev/null | grep -q ':10810 '; then echo hysteria=up; else echo hysteria=down; fi; "
            "if pidof redsocks >/dev/null 2>&1; then echo redsocks=up; else echo redsocks=down; fi; "
            "if netstat -lnp 2>/dev/null | grep -q ':10054 '; then echo discord=up; else echo discord=down; fi; "
            "if [ -x /etc/init.d/zapret ]; then "
            "if /etc/init.d/zapret status >/dev/null 2>&1 || pgrep -f '[n]fqws|[t]pws|[d]esync' >/dev/null 2>&1; then echo zapret=up; else echo zapret=down; fi; "
            "elif pgrep -f '[n]fqws|[t]pws|[d]esync' >/dev/null 2>&1; then echo zapret=running-no-init-script; "
            "else echo zapret=not-installed; fi"
        )

        def worker():
            try:
                status, out, err = ssh.run(command, timeout=10)
                if status:
                    raise RuntimeError((err or out).strip() or tr("Не удалось определить состояние сервисов."))
                values = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)
                engine = values.get("engine", "unknown").strip()
                main_service = values.get(engine, "unknown")
                if main_service == "up":
                    health = tr("HTTPS через прокси работает") if routing_bootstrap.proxy_ready(ssh, engine) else tr("HTTPS через прокси не подтверждён")
                elif engine in routing_bootstrap.PROXY_PORTS:
                    health = tr("не отвечает на порту")
                else:
                    health = tr("Статус недоступен")
                result = (
                    tr("Основной: {0} ({1}); Xray: {2}; Hysteria: {3}; redsocks: {4}; Discord: {5}; zapret: {6}", engine, health, values.get('xray', 'unknown'), values.get('hysteria', 'unknown'), values.get('redsocks', 'unknown'), values.get('discord', 'unknown'), values.get('zapret', 'unknown'))
                )
                self.root.after(0, lambda: self.finish_proxy_status(result, None))
            except Exception as exc:
                self.root.after(0, lambda error=str(exc): self.finish_proxy_status(None, error))

        threading.Thread(target=worker, daemon=True).start()

    def finish_proxy_status(self, result: str | None, error: str | None) -> None:
        self.proxy_status_running = False
        self.proxy_status_var.set(tr("Ошибка проверки: {0}", error) if error else result or tr("Статус недоступен"))

    def restart_active_proxy(self) -> None:
        try:
            if self.auto_cancel is not None:
                raise RuntimeError(tr("Сначала останови автовыбор."))
            ssh = self.require_connection()
            engine = ssh.read_file("/opt/proxy-rules/current_engine").strip()
            if engine not in routing_bootstrap.PROXY_PORTS:
                raise RuntimeError(tr("Неизвестный активный прокси-движок: {0}", engine or tr("пусто")))
        except Exception as exc:
            self.proxy_status_var.set(tr("Не удалось подготовить перезапуск: {0}", exc))
            return
        self.proxy_status_var.set(tr("Перезапускаю {0}…", engine))

        def worker():
            try:
                command = f"""set -eu
exec 5>/tmp/flint-general-profile.lock
flock -n 5
test "$(cat /opt/proxy-rules/current_engine)" = {engine}
/etc/init.d/{engine}-manual restart 5>&- >&2
{self.wait_for_proxy(engine)}
/bin/sh -c {shlex.quote(routing_bootstrap.activate_proxy(engine))}
"""
                status, out, _ = ssh.run(command, timeout=50)
                self.check_proxy_switch_result(status, out, engine, tr("Не удалось перезапустить {0}.", engine))
                self.root.after(0, lambda: self.finish_proxy_restart(engine, None))
            except Exception as exc:
                self.root.after(0, lambda error=str(exc): self.finish_proxy_restart(engine, error))

        threading.Thread(target=worker, daemon=True).start()

    def finish_proxy_restart(self, engine: str, error: str | None) -> None:
        if error:
            self.proxy_status_var.set(tr("Перезапуск {0} не удался: {1}", engine, error))
            return
        self.proxy_status_var.set(tr("{0} перезапущен. Проверяю состояние…", engine))
        self.check_proxy_status()

    def full_vpn_dialog(self):
        title = tr("Полный VPN для Flint 2")
        try:
            ssh = self.require_connection()
        except Exception as exc:
            messagebox.showinfo(title, str(exc), parent=self.root)
            return
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.transient(self.root)
        dialog.grab_set()
        frame = ttk.Frame(dialog, padding=14)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, wraplength=560, justify="left", text=tr(
            "Для основной, гостевой и IoT-сетей. Импортируй WireGuard .conf или используй сервер, выбранный во вкладке «Серверы». "
            "IPv4 и DNS идут через туннель, внешний IPv6 блокируется. Режим действует до отката или перезагрузки роутера."
        )).pack(anchor="w")
        exceptions_frame = ttk.LabelFrame(frame, text=tr("Напрямую, в обход полного VPN"), padding=8)
        exceptions_frame.pack(fill="x", pady=(8, 0))
        exceptions_entry = ttk.Entry(exceptions_frame, textvariable=self.full_vpn_exceptions)
        exceptions_entry.pack(fill="x")
        ttk.Label(exceptions_frame, wraplength=540, text=tr(
            "Домены и зоны через пробел или запятую, например .ru. Исключения действуют для IPv4-адресов, "
            "которые Flint 2 получил через DNS. DNS-over-HTTPS и ранее сохранённые в кеше адреса могут обойти сопоставление."
        )).pack(anchor="w", pady=(4, 0))
        status = tk.StringVar()
        ttk.Label(frame, textvariable=status, wraplength=560, justify="left").pack(anchor="w", pady=10)
        actions = ttk.Frame(frame)
        actions.pack(fill="x")
        ttk.Label(frame, wraplength=560, justify="left", text=tr(
            "Hysteria 2 и Xray передают TCP и UDP, если их поддерживает сервер. Для остальных протоколов IP используй WireGuard."
        )).pack(anchor="w", pady=(8, 0))
        states = {
            "off": tr("Полный VPN выключен."),
            "pending": tr("Полный VPN ждёт подтверждения. Без подтверждения роутер сам вернёт прежний режим."),
            "active": tr("Полный VPN включён."),
            "degraded": tr("Часть правил полного VPN недоступна. Сделай откат и включи режим заново."),
            "incomplete": tr("Включение не завершилось. Сделай откат."),
        }

        timer_text = tk.StringVar()
        ttk.Label(frame, textvariable=timer_text).pack(anchor="w", pady=(6, 0))
        result_text = tk.StringVar()
        ttk.Label(frame, textvariable=result_text, wraplength=560, justify="left").pack(anchor="w")
        auto_selection_text = tk.StringVar()
        ttk.Label(frame, textvariable=auto_selection_text, wraplength=560, justify="left").pack(anchor="w")
        confirm_button = ttk.Button(frame, text=tr("Оставить VPN включённым"))
        auto_actions = ttk.Frame(frame)
        auto_actions.pack(fill="x")
        cancel_search_button = ttk.Button(auto_actions, text=tr("Отменить поиск"))
        timer_job = None

        def update_timer(deadline):
            nonlocal timer_job
            timer_job = None
            left = max(0, int(deadline - time.monotonic() + 0.999))
            if left:
                timer_text.set(tr("До автоотката: {0} сек.", left))
                timer_job = dialog.after(250, update_timer, deadline)
            else:
                timer_text.set(tr("Время вышло. Проверяю автоматический откат…"))
                timer_job = dialog.after(1000, run, "status")

        def clear_timer():
            nonlocal timer_job
            if timer_job is not None:
                dialog.after_cancel(timer_job)
                timer_job = None
            timer_text.set("")

        def close_dialog():
            clear_timer()
            dialog.destroy()

        def run(action, token=None):
            profile = None
            automatic = action == "auto"
            starting = automatic or action in ("wireguard", "server")
            search_cancel = threading.Event()
            exceptions = self.full_vpn_exceptions.get()
            if starting:
                if self.auto_cancel is not None or self.ping_running:
                    messagebox.showinfo(title, tr("Сначала останови автовыбор или дождись окончания замера."), parent=dialog)
                    return
                if self.pinned is not None:
                    messagebox.showinfo(title, tr("Сначала отключи прежний постоянный сервер."), parent=dialog)
                    return
                try:
                    full_vpn.parse_exceptions(exceptions)
                    if action == "wireguard":
                        filename = filedialog.askopenfilename(parent=dialog, filetypes=[("WireGuard", "*.conf")])
                        if not filename:
                            return
                        profile = full_vpn.read_profile(filename)
                        server_name = "WireGuard"
                    elif not automatic:
                        server = self.selected_profile()
                        profile = full_vpn.profile_from_server(server)
                        server_name = server["name"]
                    elif not self.subscriptions and not any(p.get("protocol") in full_vpn.AUTO_PROTOCOLS for p in self.profiles):
                        raise ValueError(tr("Добавь подписку или загрузи профиль для полного VPN."))
                except (OSError, ValueError, RuntimeError) as exc:
                    messagebox.showerror(title, str(exc), parent=dialog)
                    return
                prompt = tr(
                    "Обновить подписки, выбрать доступный сервер и включить полный VPN? "
                    "Если не подтвердить подключение в течение 90 секунд, роутер вернёт прежнюю маршрутизацию."
                ) if automatic else tr(
                    "Включить полный VPN для всех локальных сетей через {0}? "
                    "Если не подтвердить подключение в течение 90 секунд, роутер вернёт прежнюю маршрутизацию.", server_name
                )
                if not messagebox.askyesno(title, prompt, parent=dialog):
                    return
                auto_selection_text.set("")

            clear_timer()
            for button in buttons.values():
                button.state(["disabled"])
            exceptions_entry.state(["disabled"])
            confirm_button.pack_forget()
            result_text.set("")
            dialog.protocol("WM_DELETE_WINDOW", lambda: None)
            status.set(tr("Идёт операция. Дождись завершения…"))
            if automatic:
                cancel_search_button.configure(command=search_cancel.set)
                cancel_search_button.pack(anchor="w", pady=5)
            already_seen = set(self.vpn_expiry_seen)

            def search_servers():
                if self.subscriptions:
                    self.refresh_auto_subscriptions(search_cancel, status_var=status)
                servers = {}
                sources = [
                    *(profile for profile in self.profiles if not profile.get("subscription_id")),
                    *(profile for sub in self.subscriptions for profile in sub.get("profiles", [])),
                ]
                for server in sources:
                    if server.get("protocol") in full_vpn.AUTO_PROTOCOLS:
                        servers[self.profile_key(server)] = server
                ranked = []
                probes = auto_failover.parallel_results(servers.items(), self.latency_probe(ssh, search_cancel),
                                                        search_cancel, lambda: None)
                for index, (key, delay) in enumerate(probes, 1):
                    if search_cancel.is_set() or self.closing.is_set():
                        return []
                    self.root.after(0, status.set, tr("Замер {0}/{1}", index, len(servers)))
                    if delay is not None:
                        ranked.append((delay, servers[key]))
                return [server for _, server in sorted(ranked, key=lambda row: row[0])[:full_vpn.AUTO_ATTEMPTS]]

            def worker():
                activation = token
                deadline = None
                baseline = None
                checks = None
                router = None
                verdict = None
                error = ""
                note = ""
                selected_name = None
                pending_checks = False
                events = []
                try:
                    ranked = search_servers() if automatic else []
                    if self.closing.is_set():
                        return
                    if search_cancel.is_set():
                        note = tr("Поиск сервера отменён.")
                    elif automatic and not ranked:
                        raise RuntimeError(tr("Нет доступных серверов для полного VPN."))
                    if starting and not note:
                        previous = connection_status.read_router_state(ssh)
                        if previous.mode != "off":
                            raise RuntimeError(tr("Полный VPN уже запущен или переключается. Проверь состояние и при необходимости сделай откат."))
                        previous_checks = connection_status.check_internet(ssh.host)
                        if self.closing.is_set():
                            return
                        baseline = {
                            "route": connection_status.route_signature(previous),
                            "checks": previous_checks.availability(),
                        }
                        if search_cancel.is_set():
                            note = tr("Поиск сервера отменён.")
                        elif automatic:
                            self.root.after(0, cancel_search_button.pack_forget)
                            def show_attempt(server):
                                self.root.after(0, status.set, tr("Запускаю полный VPN через {0}…", server["name"]))

                            activation, server = full_vpn.start_ranked(ssh, ranked, baseline, exceptions, show_attempt)
                            selected_name = server["name"]
                        else:
                            activation, _ = full_vpn.start(ssh, profile, baseline, exceptions)
                        if activation:
                            events.append(("vpn_pending", activation))
                    elif action == "confirm":
                        full_vpn.confirm(ssh, token)
                        events.append(("vpn_enabled", token))
                    elif action in ("rollback", "rollback_checks"):
                        events.append(("rollback_manual" if action == "rollback" else "rollback_checks", token))
                        baseline = full_vpn.saved_baseline(ssh)
                        full_vpn.rollback(ssh)
                    router = connection_status.read_router_state(ssh)
                    remaining, router_token, expired = full_vpn.timers(ssh)
                    if expired != "-" and expired not in already_seen and router.mode == "off":
                        events.append(("rollback_timeout", expired))
                        baseline = full_vpn.saved_baseline(ssh, expired=True)
                        activation = expired
                        verdict = "rollback"
                    if router.mode == "pending":
                        deadline = time.monotonic() + remaining if remaining and remaining > 0 else None
                        activation = router_token
                        pending_checks = True
                    elif action in ("rollback", "rollback_checks"):
                        verdict = "rollback"
                    if (router.mode in ("active", "pending") and action != "confirm") or verdict == "rollback":
                        checks = connection_status.check_internet(ssh.host)
                    if verdict == "rollback":
                        if not full_vpn.rules_removed(ssh):
                            verdict = "rollback_failed"
                        elif (baseline and connection_status.route_signature(router) == baseline["route"]
                              and all(not before or after for before, after in zip(baseline["checks"], checks.availability()))
                              and any(baseline["checks"])):
                            verdict = "rollback_ok"
                        else:
                            verdict = "rollback_partial"
                        events.append((verdict, None))
                except Exception as exc:
                    error = str(exc)
                    if starting or action == "confirm":
                        events.append(("vpn_failed", activation))
                    elif action in ("rollback", "rollback_checks") or verdict == "rollback":
                        events.append(("rollback_failed", None))
                    try:
                        router = connection_status.read_router_state(ssh)
                    except Exception:
                        router = None
                if not self.closing.is_set():
                    self.root.after(0, finish, router, activation, deadline, checks, pending_checks, events, error, note, selected_name)

            threading.Thread(target=worker, daemon=True).start()

        def finish(router, token, deadline, checks, pending_checks, events, error, note, selected_name):
            cancel_search_button.pack_forget()
            for code, event_id in events:
                if code == "rollback_timeout":
                    self.vpn_expiry_seen.add(event_id)
                    if self.event_history.contains(code, event_id):
                        continue
                self.record_event(code, event_id)
            mode = router.mode if router else None
            if selected_name is not None and mode in ("pending", "active"):
                auto_selection_text.set(tr("Автовыбор полного VPN: {0}", selected_name))
            elif mode == "off":
                auto_selection_text.set("")
            state = states.get(mode, tr("Состояние полного VPN неизвестно."))
            status.set(f"{state}\n{error}" if error else state)
            results = [note] if note else []
            rollback_result = next((code for code, _ in reversed(events)
                                    if code in ("rollback_ok", "rollback_partial", "rollback_failed")), None)
            if rollback_result:
                results.append(tr(EVENT_MESSAGES[rollback_result]))
            if checks:
                equal = bool(router and router.exit_ip and checks.ipv4 == router.exit_ip)
                if mode in ("pending", "active"):
                    v4 = tr("совпал с IP туннеля") if equal else tr("туннель не подтверждён")
                    v6 = tr("обнаружен выход IPv6") if checks.ipv6 else tr("ответа нет")
                else:
                    v4 = tr("доступен") if checks.ipv4 else tr("ответа нет")
                    v6 = tr("доступен") if checks.ipv6 else tr("ответа нет")
                results.append(tr("IPv4: {0}   ·   IPv6: {1}   ·   DNS: {2}",
                                  v4, v6, tr("есть ответ" if checks.dns else "ответа нет")))
                if mode in ("pending", "active"):
                    results.append(tr("DNS проверен запросом к Flint 2. Отсутствие ответа IPv6 относится к контрольному адресу."))
                if pending_checks and deadline and deadline > time.monotonic():
                    if equal and not checks.ipv6 and checks.dns:
                        confirm_button.configure(command=lambda: run("confirm", token))
                        confirm_button.pack(anchor="w", pady=5)
                    else:
                        run("rollback_checks", token)
                        result_text.set("\n".join(results + [tr("Проверка VPN не пройдена. Возвращаю прежний режим…")]))
                        return
            if results:
                result_text.set("\n".join(results))
            for key, button in buttons.items():
                enabled = key == "status" or (mode == "off" if key != "rollback" else mode != "off")
                button.state(["!disabled" if enabled else "disabled"])
            exceptions_entry.state(["!disabled" if mode == "off" else "disabled"])
            if mode == "pending":
                if deadline and deadline > time.monotonic():
                    update_timer(deadline)
                else:
                    timer_text.set(tr("Роутер ещё не подтвердил завершение отката. Нажми «Проверить»."))
            dialog.protocol("WM_DELETE_WINDOW", close_dialog)
            if mode != dialog.previous_mode:
                self.reset_overview()
                if self.overview_shown:
                    self.refresh_overview()
            dialog.previous_mode = mode

        buttons = {}
        for label, action in (("Проверить", "status"), ("Из файла WireGuard…", "wireguard"),
                              ("Через выбранный сервер", "server"), ("Вернуть прежний режим", "rollback"),
                              ("Выбрать сервер автоматически", "auto")):
            button = ttk.Button(auto_actions if action == "auto" else actions, text=tr(label), command=lambda a=action: run(a))
            button.pack(side="left", padx=(0, 5))
            buttons[action] = button
        dialog.previous_mode = None
        run("status")

    def router_backups(self):
        try:
            ssh = self.require_connection()
            if self.ping_running or self.auto_cancel is not None or self.console_busy:
                raise RuntimeError(tr("Останови автовыбор и дождись завершения текущей команды."))
        except Exception as exc:
            messagebox.showinfo(tr("Резервные копии"), str(exc))
            return
        dialog = tk.Toplevel(self.root)
        dialog.title(tr("Резервные копии Flint 2"))
        dialog.transient(self.root)
        dialog.grab_set()
        frame = ttk.Frame(dialog, padding=14)
        frame.pack(fill="both", expand=True)
        status = tk.StringVar(value=tr("Сохраняются настройки роутера и файлы маршрутизации. Перед экспериментом отдельно скачай образ текущей прошивки. Для восстановления нужны тот же роутер, та же версия прошивки и эта учётная запись Windows на этом ПК."))
        ttk.Label(frame, textvariable=status, wraplength=540, justify="left").pack(anchor="w", pady=8)
        buttons = []

        def start(load):
            opts = dict(parent=dialog, filetypes=[(tr("Резервная копия Flint 2"), "*.flintbackup")])
            path = (filedialog.askopenfilename(**opts) if load else filedialog.asksaveasfilename(
                **opts, defaultextension=".flintbackup", initialfile=datetime.now().strftime("Flint2-%Y-%m-%d_%H-%M-%S.flintbackup")))
            if not path:
                return
            if load and not messagebox.askyesno(tr("Восстановить копию?"), tr("{0}\n\nТекущие настройки сети, Wi-Fi, пароли и файлы прокси будут заменены. Продолжить?", path), parent=dialog):
                return
            for b in buttons:
                b.state(["disabled"])
            dialog.protocol("WM_DELETE_WINDOW", lambda: None)
            status.set(tr("Восстанавливаю файлы…") if load else tr("Сохраняю резервную копию на ПК…"))

            def finish(result):
                status.set(result[:900] + (tr("… Полный список в журнале.") if len(result) > 900 else ""))
                self.log(result)
                for b in buttons:
                    b.state(["!disabled"])
                dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)

            def worker():
                try:
                    result = (router_backup.restore if load else router_backup.capture)(ssh, path, SubscriptionVault._crypt)
                except Exception as exc:
                    result = tr("Не удалось завершить операцию: ") + str(exc)
                self.root.after(0, finish, result)
            threading.Thread(target=worker, daemon=True).start()

        for title, load in [(tr("Сохранить на ПК…"), False), (tr("Восстановить из файла…"), True)]:
            b = ttk.Button(frame, text=title, command=lambda restore=load: start(restore))
            b.pack(side="left", padx=4)
            buttons.append(b)

    def routing_setup(self):
        try:
            ssh = self.require_connection()
        except Exception as exc:
            messagebox.showinfo(tr("Настройка маршрутизации"), str(exc))
            return
        if self.ping_running:
            messagebox.showinfo(tr("Настройка маршрутизации"), tr("Сначала останови автовыбор или дождись окончания замера."))
            return
        dialog = tk.Toplevel(self.root)
        dialog.title(tr("Маршрутизация Flint 2"))
        dialog.transient(self.root)
        dialog.grab_set()
        frame = ttk.Frame(dialog, padding=12)
        frame.pack(fill="both", expand=True)
        status = tk.StringVar()
        ttk.Label(frame, textvariable=status, wraplength=510, justify="left").pack(anchor="w", pady=8)
        routing_status = tk.StringVar()
        ttk.Label(frame, textvariable=routing_status, wraplength=510, justify="left").pack(anchor="w")
        kit_status = tk.StringVar()
        ttk.Label(frame, textvariable=kit_status, wraplength=510, justify="left").pack(anchor="w", pady=(4, 8))
        server_choices = [profile for profile in self.profiles]
        seen_profiles = {self.profile_key(profile) for profile in server_choices}
        for subscription in self.subscriptions:
            for profile in subscription.get("profiles", []):
                key = self.profile_key(profile)
                if key not in seen_profiles:
                    server_choices.append(profile)
                    seen_profiles.add(key)
        ttk.Label(frame, text=tr("Сервер для первичной настройки")).pack(anchor="w")
        initial_server = ttk.Combobox(frame, state="readonly",
                                      values=[tr("Выбрать позже"), *(self.profile_label(p) for p in server_choices)])
        selected_index = self.profile_combo.current()
        initial_server.current(selected_index + 1 if 0 <= selected_index < len(self.profiles) else 0)
        initial_server.pack(fill="x", pady=(2, 8))
        main_actions = ttk.Frame(frame)
        main_actions.pack(fill="x")
        buttons = []

        def verify():
            missing = routing_recovery.missing(ssh, allow_inactive=True, require_voice=False)
            code, out, _ = ssh.run("cat /opt/proxy-rules/current_engine 2>/dev/null")
            engine = out.strip() if code == 0 else ""
            dns_ok = routing_bootstrap.router_dns_ready(ssh)
            proxy_ok = routing_bootstrap.proxy_ready(ssh, engine)
            checks = " · ".join([
                tr("DNS отвечает") if dns_ok else tr("Flint 2 не ответил на контрольный DNS-запрос."),
                tr("HTTPS через прокси работает") if proxy_ok else tr("HTTPS через прокси не подтверждён"),
            ])
            rows = [
                (tr("Требуется настроить: ") + ", ".join(missing)) if missing else tr("Компоненты маршрутизации установлены."),
                tr("VPN-сервер выбран ({0}).", engine) if engine in {"xray", "hysteria"} else tr("Нужно добавить VPN-сервер."),
                tr("Маршрутизация проверена. {0}", checks) if not missing and dns_ok and proxy_ok
                else tr("Маршрутизация пока не подтверждена. {0}", checks),
            ]
            if engine in {"xray", "hysteria"}:
                status_code, _, _ = ssh.run("iptables -t mangle -S PREROUTING | grep -q 'br-lan .*DISCORD_TPROXY'")
                rows.append(tr("Правило Discord Voice установлено.") if status_code == 0
                            else tr("Discord Voice требует отдельной проверки."))
            return "\n".join(rows)

        def recovery_status():
            kit = routing_recovery.kit_path(routing_recovery.identity(ssh))
            if not kit.is_file():
                return tr("На этом ПК нет комплекта для этого Flint 2 и версии прошивки.")
            saved_at = datetime.fromtimestamp(kit.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
            try:
                saved = routing_recovery.kit_domains(kit, SubscriptionVault._crypt, domains_from_dnsmasq)
                current = set(domains_from_dnsmasq(ssh.read_file(DNSMASQ_PATH)))
            except (OSError, EOFError, ValueError, RuntimeError, tarfile.TarError):
                return tr("Не удалось прочитать комплект восстановления от {0}.", saved_at)
            details = tr("Комплект для этого роутера и прошивки сохранён: {0}.", saved_at)
            if count := len(saved - current):
                details += "\n" + tr("Можно вернуть домены из комплекта ({0}).", count)
            return details

        def start(action):
            profile = None
            if action == "bootstrap":
                index = initial_server.current() - 1
                if 0 <= index < len(server_choices):
                    profile = server_choices[index]
                if not messagebox.askyesno(dialog.title(), tr(
                    "Настроить службы и правила Flint 2? DNS будет кратковременно перезапущен, аппаратное ускорение будет отключено."
                ), parent=dialog):
                    return
            if action == "install" and not messagebox.askyesno(tr("Восстановить маршрутизацию?"),
                    tr("Восстановить недостающие файлы и домены из комплекта этого ПК? Может потребоваться запуск служб или перезапуск DNS."), parent=dialog):
                return
            if action == "install_clients" and not messagebox.askyesno(tr("Настройка маршрутизации"),
                    tr("Установить недостающие Xray и Hysteria 2 на роутер?"), parent=dialog):
                return
            for button in buttons:
                button.state(["disabled"])
            initial_server.state(["disabled"])
            dialog.protocol("WM_DELETE_WINDOW", lambda: None)
            status.set(tr("Идёт проверка…") if action == "check" else tr("Идёт операция. Дождись завершения…"))

            def worker():
                checks = None
                recovery = None
                try:
                    if action == "check":
                        result = ""
                    elif action == "prepare":
                        routing_bootstrap.prepare_clients(routing_bootstrap.cache_path())
                        result = tr("Проверенные файлы Xray и Hysteria 2 сохранены на ПК.")
                    elif action == "install_clients":
                        routing_bootstrap.install_clients(ssh)
                        result = tr("Xray и Hysteria 2 установлены. Чтобы запустить маршрутизацию, нужны настройки служб.")
                    elif action == "bootstrap":
                        preset_domains = {"jp", *YOUTUBE_DOMAINS, *(d for group in SERVICE_DOMAIN_PRESETS.values() for d in group)}
                        setup_state = routing_bootstrap.setup(ssh, {valid_domain(d) for d in preset_domains})
                        engine = ssh.read_file("/opt/proxy-rules/current_engine").strip()
                        domains = domains_from_dnsmasq(ssh.read_file(DNSMASQ_PATH))
                        if profile is not None and (setup_state == "ready" or engine == "off"):
                            try:
                                self.switch_general(ssh, profile)
                            except (OSError, EOFError, ValueError, RuntimeError, paramiko.SSHException):
                                result = tr("Компоненты и правила установлены. Выбранный сервер не прошёл проверку.")
                                if setup_state == "repaired":
                                    result = tr("Недостающие компоненты маршрутизации восстановлены.") + "\n" + result
                            else:
                                self.auto_current = self.profile_key(profile)
                                self.auto_profile = profile
                                engine = ssh.read_file("/opt/proxy-rules/current_engine").strip()
                                result = ""
                                if profile.get("protocol") != "http":
                                    try:
                                        self.switch_discord_voice(ssh, profile)
                                    except (OSError, EOFError, ValueError, RuntimeError, paramiko.SSHException):
                                        result += "\n" + tr("Discord Voice требует отдельной проверки.")
                        elif setup_state == "repaired":
                            result = tr("Недостающие компоненты маршрутизации восстановлены.")
                        elif engine == "off":
                            result = ""
                        else:
                            result = tr("Маршрутизация уже настроена. Текущий VPN-сервер сохранён.")
                        self.root.after(0, self.routing_restored, engine, domains)
                    elif action == "install":
                        result = routing_recovery.install(
                            ssh, SubscriptionVault._crypt, domains_from_dnsmasq,
                            repair_bootstrap=lambda: routing_bootstrap.setup(ssh, ()),
                        )
                        engine = ssh.read_file("/opt/proxy-rules/current_engine").strip()
                        domains = domains_from_dnsmasq(ssh.read_file(DNSMASQ_PATH))
                        self.root.after(0, self.routing_restored, engine, domains)
                    else:
                        result = routing_recovery.capture(ssh, SubscriptionVault._crypt)
                    if action in {"check", "bootstrap", "install"}:
                        checks = verify()
                    if action in {"check", "bootstrap", "install", "capture"}:
                        recovery = recovery_status()
                except Exception as exc:
                    result = str(exc)
                self.root.after(0, finish, result, checks, recovery)

            threading.Thread(target=worker, daemon=True).start()

        def finish(result, checks, recovery):
            status.set(result)
            if checks is not None:
                routing_status.set(checks)
            if recovery is not None:
                kit_status.set(recovery)
            initial_server.state(["!disabled", "readonly"])
            for button in buttons:
                button.state(["!disabled"])
            dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)

        for title, action in [(tr("Настроить роутер"), "bootstrap"), (tr("Проверить"), "check"), (tr("Сохранить комплект на ПК"), "capture"),
                              (tr("Восстановить из комплекта"), "install")]:
            button = ttk.Button(main_actions, text=title, command=lambda a=action: start(a))
            button.pack(side="left", padx=3)
            buttons.append(button)
        client_actions = ttk.Frame(frame)
        client_actions.pack(fill="x", pady=(8, 0))
        prepare_button = ttk.Button(client_actions, text=tr("Скачать Xray и Hysteria 2 на ПК"),
                                    command=lambda: start("prepare"))
        prepare_button.pack(side="left", padx=3)
        clients_button = ttk.Button(client_actions, text=tr("Установить Xray и Hysteria 2"),
                                    command=lambda: start("install_clients"))
        clients_button.pack(side="left", padx=3)
        buttons.extend((prepare_button, clients_button))
        start("check")

    def routing_restored(self, engine, domains):
        self.engine_var.set(tr("Основной прокси: {0}", engine))
        self.load_router_domains(domains)
        self.check_proxy_status()

    def change_factory_region(self):
        title = tr("Смена аппаратного региона")
        try:
            ssh = self.require_connection()
        except RuntimeError as exc:
            messagebox.showinfo(title, str(exc), parent=self.root)
            return
        if self.ping_running or self.auto_cancel is not None or self.console_busy:
            messagebox.showinfo(title, tr("Останови автовыбор и дождись завершения текущей команды."), parent=self.root)
            return
        filename = filedialog.asksaveasfilename(
            parent=self.root, title=tr("Сохранить копию заводского раздела"),
            initialfile=datetime.now().strftime("Flint2-factory-CN-%Y%m%d-%H%M%S.flintfactory"),
            defaultextension=".flintfactory", filetypes=[("Flint 2 Factory Backup", "*.flintfactory")])
        if not filename:
            return

        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.protocol("WM_DELETE_WINDOW", lambda: None)
        frame = ttk.Frame(dialog, padding=14)
        frame.pack(fill="both", expand=True)
        status = tk.StringVar(value=tr("Сохраняю копию заводского раздела…"))
        ttk.Label(frame, textvariable=status, wraplength=480, justify="left").pack(anchor="w")

        def finish(error, written=False, rebooting=False):
            dialog.destroy()
            if written:
                self.region_panel.grid_remove()
                self.stop_pinned()
                self.reset_overview()
            if rebooting:
                self.status_var.set(tr("Роутер перезагружается…"))
                messagebox.showinfo(title, tr("Регион US записан. После перезагрузки подключись к Flint 2 снова."), parent=self.root)
            elif error:
                messagebox.showerror(title, error, parent=self.root)

        def prepare():
            try:
                mode = full_vpn.status(ssh)
                if mode != "off":
                    raise RuntimeError(tr("Перед сменой региона отключи полный VPN."))
                sha = factory_region.save_backup(ssh, filename, SubscriptionVault._crypt)
            except Exception as exc:
                self.root.after(0, finish, str(exc))
            else:
                self.root.after(0, confirm, sha)

        def confirm(sha):
            if not messagebox.askyesno(title, tr(
                "Копия сохранена: {0}\n\nЗаписать US в заводской раздел и перезагрузить роутер? "
                "Подключённые устройства временно потеряют сеть.", filename), parent=dialog):
                finish(None)
                return
            status.set(tr("Меняю регион на US…"))

            def apply():
                written = False
                try:
                    factory_region.write_us(ssh, sha)
                    written = True
                    factory_region.reboot_router(ssh)
                except Exception as exc:
                    self.root.after(0, finish, str(exc), written)
                else:
                    self.root.after(0, finish, None, True, True)

            threading.Thread(target=apply, daemon=True).start()

        threading.Thread(target=prepare, daemon=True).start()

    def save_startup(self):
        import windows_startup
        enabled = self.startup_var.get()
        try:
            if enabled:
                if not self.remember_password_var.get() or not RouterPasswordVault.load():
                    raise ValueError(tr("Для автозапуска подключись к роутеру с включённым «Запомнить пароль»."))
                if not self.subscriptions:
                    raise ValueError(tr("Сначала добавь ссылку подписки."))
                host, user = self.host_var.get().strip(), self.user_var.get().strip()
                if not host or not user:
                    raise ValueError(tr("Укажи адрес и логин роутера."))
                options = {
                    "host": host, "user": user, "minutes": self.auto_interval(),
                    "mode": self.auto_mode.get(), "follow_voice": self.auto_follow_voice.get(),
                    "keep_awake": self.auto_keep_awake.get(),
                }
                windows_startup.enable(options)
                self.startup_preferences = options
            else:
                windows_startup.disable()
                self.cancel_startup_retry()
        except (OSError, ValueError, RuntimeError) as exc:
            self.startup_var.set(self.startup_enabled)
            self.startup_feedback.set("")
            messagebox.showerror(tr("Автозапуск Windows"), str(exc), parent=self.root)
            return
        self.startup_enabled = enabled
        self.startup_feedback.set(tr("Автозапуск включён.") if enabled else tr("Автозапуск отключён."))

    def start_on_sign_in(self):
        self.startup_retry = None
        if not self.startup_enabled or self.connecting or self.closing.is_set():
            return
        if not self.startup_preferences or not self.remember_password_var.get() or not self.subscriptions:
            message = tr("Автовыбор при входе в Windows не запущен. Проверь параметры автозапуска, подписку и сохранённый пароль.")
            self.status_var.set(message)
            self.auto_status.set(message)
            self.log(message)
            self.restore_window()
            return
        self.connect_router(startup=True)

    def cancel_startup_retry(self):
        if self.startup_retry is not None:
            self.root.after_cancel(self.startup_retry)
            self.startup_retry = None

    def connect_router(self, *, startup=False) -> None:
        self.cancel_startup_retry()
        if self.connecting:
            return
        if self.ping_running:
            messagebox.showinfo(tr("Идёт замер"), tr("Дождись завершения проверки серверов, затем переподключайся."))
            return
        if startup:
            host, user = self.startup_preferences["host"], self.startup_preferences["user"]
            password, remember = "", True
        else:
            host, user = self.host_var.get().strip(), self.user_var.get().strip()
            password, remember = self.password_var.get(), self.remember_password_var.get()
        self.connecting = True
        self.connect_button.state(["disabled"])
        self.remember_password_button.state(["disabled"])
        self.region_panel.grid_remove()
        self.reset_overview()
        self.cancel_stats_timer()
        self.folder_request += 1
        self.status_var.set(tr("Подключаюсь…"))
        self.status_badge.configure(bg="#E5EDFF", fg="#224A9B")
        old_ssh, self.ssh = self.ssh, None
        self.can_reconnect_router = False
        self.auto_current = None
        self.auto_profile = None
        self.stop_pinned()

        def trust(title, text):
            ready = threading.Event()
            answer = False

            def ask():
                nonlocal answer
                try:
                    if not self.closing.is_set():
                        self.restore_window()
                        answer = messagebox.askyesno(title, text, parent=self.root)
                finally:
                    ready.set()

            self.root.after(0, ask)
            while not ready.wait(0.2):
                if self.closing.is_set():
                    return False
            return answer

        def worker():
            ssh = None
            try:
                if old_ssh:
                    old_ssh.close()
                login_password = password
                if remember and not login_password:
                    login_password = RouterPasswordVault.load() or ""
                if startup and not login_password:
                    raise RuntimeError(tr("Для автозапуска подключись к роутеру с включённым «Запомнить пароль»."))
                ssh = RouterSSH(host, user, login_password, trust_prompt=(lambda *_: False) if startup else trust)
                if startup and full_vpn.status(ssh) != "off":
                    ssh.close()
                    if not self.closing.is_set():
                        self.root.after(0, finish, None, "", [],
                                        tr("Автозапуск ждёт отключения полного VPN…"), None, None, True)
                    return
                _, engine, _ = ssh.run("if [ -f /opt/proxy-rules/current_engine ]; then cat /opt/proxy-rules/current_engine; fi")
                _, dnsmasq, _ = ssh.run("if [ -f /etc/dnsmasq.conf ]; then cat /etc/dnsmasq.conf; fi")
                try:
                    region = factory_region.read_region(ssh)
                except (OSError, RuntimeError, paramiko.SSHException):
                    region = None
                error = None
                if remember and not startup and not self.closing.is_set():
                    try:
                        RouterPasswordVault.save(login_password)
                    except (OSError, RuntimeError) as exc:
                        error = str(exc)
                if self.closing.is_set():
                    ssh.close()
                else:
                    self.root.after(0, finish, ssh, engine.strip(), domains_from_dnsmasq(dnsmasq), None, error, region)
            except Exception as exc:
                if ssh:
                    ssh.close()
                if not self.closing.is_set():
                    try:
                        retry = (startup and paramiko is not None
                                 and isinstance(exc, (OSError, EOFError, paramiko.SSHException))
                                 and not isinstance(exc, paramiko.AuthenticationException))
                        error = tr("Автозапуск ждёт подключения к роутеру…") if retry else str(exc)
                        self.root.after(0, finish, None, "", [], error, None, None, retry)
                    except (RuntimeError, tk.TclError):
                        pass

        def finish(ssh, engine, domains, error, save_error, region, retry=False):
            self.connecting = False
            self.connect_button.state(["!disabled"])
            self.remember_password_button.state(["!disabled"])
            if error is not None:
                self.status_var.set(tr("Ошибка подключения"))
                self.status_badge.configure(bg="#F9E2E1", fg="#982D2B")
                self.log(error)
                if startup:
                    if not self.startup_enabled:
                        return
                    if retry:
                        self.auto_status.set(error)
                        self.startup_retry = self.root.after(AUTO_SSH_RETRY_SECONDS * 1000, self.start_on_sign_in)
                    else:
                        self.auto_status.set(error)
                        self.restore_window()
                        messagebox.showerror(tr("Ошибка подключения"), error, parent=self.root)
                    return
                messagebox.showerror(tr("Ошибка подключения"), error, parent=self.root)
                return
            self.ssh = ssh
            self.can_reconnect_router = remember and save_error is None
            self.region_button.pack_forget()
            if region is not None:
                parts = [tr("Регион прошивки: {0}", region.firmware or "—")]
                if region.hardware and region.hardware != region.firmware:
                    parts.append(tr("Заводской: {0}", region.hardware))
                if region.wifi:
                    parts.append(tr("Wi-Fi: {0}", region.wifi))
                self.region_label.configure(text="  ·  ".join(parts))
                if region.can_change:
                    self.region_button.pack(side="left", padx=8)
                self.region_panel.grid()
            self.password_var.set("")
            self.engine_var.set(tr("Основной прокси: {0}", engine or tr("не определён")))
            self.load_router_domains(domains)
            self.status_var.set(tr("Подключено к {0}", host))
            self.status_badge.configure(bg="#DDF5E9", fg="#146445")
            self.log(tr("Подключение установлено; домены загружены с роутера.") if engine else
                     tr("SSH подключён. Открой «Настройка маршрутизации» для установки компонентов."))
            if save_error:
                self.log(tr("Не удалось сохранить пароль: {0}", save_error))
                messagebox.showwarning(tr("Пароль не сохранён"),
                                       tr("Подключение работает, но сохранить пароль не удалось:\n{0}", save_error),
                                       parent=self.root)
            self.files_loaded = False
            self.router_directory_entries = []
            children = self.router_file_list.get_children()
            if children:
                self.router_file_list.delete(*children)
            self.open_file_path = None
            self.open_file_mode = None
            self.file_editor.delete("1.0", "end")
            self.open_file_status_var.set(tr("Дважды щёлкни по текстовому файлу, чтобы открыть его"))
            self.stats_previous = None
            self.stats_previous_time = None
            self.on_page_changed()
            if self.overview_shown and self.window_visible():
                self.refresh_overview()
            if startup and self.startup_enabled and self.auto_cancel is None:
                self.toggle_auto()

        threading.Thread(target=worker, daemon=True).start()

    def remember_password_changed(self) -> None:
        if self.remember_password_var.get():
            if not self.password_var.get():
                self.remember_password_var.set(False)
                messagebox.showinfo(tr("Введи пароль"), tr("Пароль сохранится после успешного подключения к роутеру."))
            else:
                self.status_var.set(tr("Пароль будет сохранён после успешного подключения"))
            return
        try:
            RouterPasswordVault.delete()
            self.cancel_startup_retry()
            self.can_reconnect_router = False
            self.log(tr("Сохранённый пароль удалён."))
        except Exception as exc:
            self.remember_password_var.set(True)
            self.log(tr("Не удалось удалить сохранённый пароль: {0}", exc))
            messagebox.showerror(tr("Не удалось удалить пароль"), str(exc))

    def cancel_stats_timer(self):
        if self.stats_after_id is not None:
            self.root.after_cancel(self.stats_after_id)
            self.stats_after_id = None

    def toggle_stats_auto(self) -> None:
        self.schedule_stats(0)

    def schedule_stats(self, delay_ms: int = 5000) -> None:
        self.cancel_stats_timer()
        if self.stats_auto_var.get() and self.stats_visible and self.window_visible():
            self.stats_after_id = self.root.after(delay_ms, self.refresh_stats)

    def refresh_stats(self) -> None:
        self.cancel_stats_timer()
        if self.stats_running:
            return
        try:
            ssh = self.require_connection()
        except Exception as exc:
            self.stats_status_var.set(str(exc))
            return
        self.stats_running = True
        self.stats_status_var.set(tr("Считываю метрики…"))
        command = (
            "printf '__CPU__\\n'; head -n 1 /proc/stat; "
            "printf '__MEM__\\n'; awk '/^(MemTotal|MemAvailable|MemFree|Buffers|Cached):/ {print}' /proc/meminfo; "
            "printf '__LOAD__\\n'; cat /proc/loadavg; "
            "printf '__UPTIME__\\n'; cat /proc/uptime; "
            "printf '__DISK__\\n'; df -Pk /overlay | tail -n 1; "
            "printf '__WAN__\\n'; ip route get 1.1.1.1 2>/dev/null; "
            "printf '__NET__\\n'; cat /proc/net/dev"
        )

        def finish_for_router(snapshot, error):
            if ssh is self.ssh:
                self.finish_stats(snapshot, error)
            else:
                self.stats_running = False
                self.schedule_stats()

        def read_stats():
            try:
                status, out, err = ssh.run(command, timeout=12)
                if status:
                    raise RuntimeError((err or out).strip() or tr("Роутер не вернул статистику."))
                snapshot = parse_router_stats(out)
                self.root.after(0, finish_for_router, snapshot, None)
            except Exception as exc:
                self.root.after(0, finish_for_router, None, str(exc))

        threading.Thread(target=read_stats, daemon=True).start()

    @staticmethod
    def format_bytes(value: float) -> str:
        units = (tr("Б"), tr("КиБ"), tr("МиБ"), tr("ГиБ"), tr("ТиБ"))
        size = float(value)
        for unit in units:
            if size < 1024 or unit == units[-1]:
                return f"{size:.1f} {unit}"
            size /= 1024
        return tr("{0} ТиБ", format(size, ".1f"))

    def finish_stats(self, snapshot: dict | None, error: str | None) -> None:
        self.stats_running = False
        if error:
            self.stats_status_var.set(tr("Ошибка чтения: {0}", error))
            self.schedule_stats()
            return
        now = time.monotonic()
        previous = self.stats_previous
        elapsed = now - self.stats_previous_time if previous and self.stats_previous_time else 0

        cpu_text = tr("— (ожидаю следующий замер)")
        if previous and elapsed > 0:
            total_delta = snapshot["cpu_total"] - previous["cpu_total"]
            idle_delta = snapshot["cpu_idle"] - previous["cpu_idle"]
            if total_delta > 0 and idle_delta >= 0:
                cpu_text = f"{max(0.0, min(100.0, 100 * (total_delta - idle_delta) / total_delta)):.1f}%"
        total_mem = snapshot["memory_total_kb"]
        available_mem = min(snapshot["memory_available_kb"], total_mem) if total_mem else 0
        used_mem = max(0, total_mem - available_mem)
        memory_text = tr("{0} / {1} ({2}%); свободно {3}", self.format_bytes(used_mem * 1024), self.format_bytes(total_mem * 1024), format(100 * used_mem / total_mem, ".1f"), self.format_bytes(available_mem * 1024)) if total_mem else "—"
        load_text = " / ".join(snapshot["load"]) if len(snapshot["load"]) >= 3 else "—"
        uptime = int(snapshot["uptime_seconds"])
        days, remainder = divmod(uptime, 86400)
        hours, remainder = divmod(remainder, 3600)
        minutes = remainder // 60
        uptime_text = tr("{0} д {1} ч {2} мин", days, hours, minutes) if days else tr("{0} ч {1} мин", hours, minutes)
        disk = snapshot["disk_parts"]
        disk_text = "—"
        if len(disk) >= 6:
            disk_text = tr("занято {0} / {1} ({2}); свободно {3}", self.format_bytes(int(disk[2]) * 1024), self.format_bytes(int(disk[1]) * 1024), disk[4], self.format_bytes(int(disk[3]) * 1024))

        self.stats_vars["cpu"].set(cpu_text)
        self.stats_vars["memory"].set(memory_text)
        self.stats_vars["load"].set(load_text)
        self.stats_vars["uptime"].set(uptime_text)
        self.stats_vars["disk"].set(disk_text)
        self.stats_network.delete(*self.stats_network.get_children())
        rates = {}
        if previous and elapsed > 0:
            for name, (rx, tx) in snapshot["network"].items():
                old = previous["network"].get(name)
                if old and rx >= old[0] and tx >= old[1]:
                    rates[name] = ((rx - old[0]) * 8 / elapsed / 1_000_000, (tx - old[1]) * 8 / elapsed / 1_000_000)
        interfaces = []
        wan = snapshot["wan_interface"]
        if wan:
            interfaces.append(("WAN", wan))
        interfaces.append(("LAN", "br-lan"))
        added = set()
        for label, interface in interfaces:
            if interface in added:
                continue
            added.add(interface)
            rx_rate, tx_rate = rates.get(interface, (None, None))
            rx_text = tr("{0} Мбит/с", format(rx_rate, ".2f")) if rx_rate is not None else "—"
            tx_text = tr("{0} Мбит/с", format(tx_rate, ".2f")) if tx_rate is not None else "—"
            self.stats_network.insert("", "end", values=(f"{label} ({interface})", rx_text, tx_text))
        self.stats_previous = snapshot
        self.stats_previous_time = now
        self.stats_status_var.set(tr("Последнее обновление: {0}; частота: 5 с", datetime.now().strftime('%H:%M:%S')))
        self.schedule_stats()

    def load_profiles(self) -> None:
        if self.ping_running:
            messagebox.showinfo(tr("Идёт замер"), tr("Дождись завершения проверки серверов перед загрузкой другой подписки."))
            return
        raw = self.profile_text.get("1.0", "end").strip()
        try:
            self.active_subscription_ids = []
            self.set_profiles(parse_profiles(raw))
            self.log(tr("Загружено профилей: {0}", len(self.profiles)))
        except Exception as exc:
            self.profiles = []
            self.profile_combo["values"] = []
            self.log(str(exc))
            messagebox.showerror(tr("Профиль не загружен"), str(exc))

    def set_profiles(self, profiles: list[dict]) -> None:
        self.profiles = profiles
        self.profile_combo["values"] = [self.profile_label(item) for item in self.profiles]
        if self.profiles:
            self.profile_combo.current(0)
        else:
            self.profile_combo.set("")

    def save_subscription_store(self) -> None:
        SubscriptionVault.save(self.subscriptions)
        self.subscription_load_error = None

    def refresh_subscription_list(self, selection_ids: list[str] | None = None) -> None:
        if not hasattr(self, "subscription_list"):
            return
        selection_ids = selection_ids or []
        self.subscription_list.delete(0, "end")
        for index, subscription in enumerate(self.subscriptions):
            count = len(subscription.get("profiles", []))
            updated = subscription.get("updated_at")
            when = updated.replace("T", " ")[:16] if updated else tr("ещё не обновлялась")
            failed = tr(" · ошибка обновления") if subscription.get("last_error") else ""
            self.subscription_list.insert("end", tr("{0} · {1} серверов · {2}{3}", subscription['name'], count, when, failed))
            if subscription.get("id") in selection_ids:
                self.subscription_list.selection_set(index)
        if not self.subscriptions:
            self.subscription_status_var.set(tr("Подписок пока нет"))
        elif not self.subscription_busy:
            self.subscription_status_var.set(tr("Сохранено подписок: {0}", len(self.subscriptions)))

    def selected_subscription_ids(self) -> list[str]:
        return [self.subscriptions[i]["id"] for i in self.subscription_list.curselection()]

    def add_subscription(self) -> None:
        if self.subscription_load_error:
            messagebox.showerror(tr("Хранилище недоступно"), tr("Не удалось открыть прежние подписки. Чтобы случайно не затереть их, сначала восстанови или удали файл хранилища вручную."))
            return
        if self.subscription_busy:
            messagebox.showinfo(tr("Идёт обновление"), tr("Подожди, пока завершится текущее обновление подписок."))
            return
        url = self.subscription_url_var.get().strip()
        name = self.subscription_name_var.get().strip()
        parsed = urlsplit(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            messagebox.showerror(tr("Проверь ссылку"), tr("Вставь полную ссылку подписки, начинающуюся с https:// или http://."))
            return
        if len(url) > 4096:
            messagebox.showerror(tr("Слишком длинная ссылка"), tr("Ссылка подписки превышает 4096 символов."))
            return
        if any(item.get("url") == url for item in self.subscriptions):
            messagebox.showinfo(tr("Уже добавлена"), tr("Такая ссылка уже есть в списке. Выбери её и нажми «Обновить выбранные»."))
            return
        if not name:
            name = parsed.hostname
        subscription = {"id": str(uuid.uuid4()), "name": name[:80], "url": url, "profiles": [], "updated_at": None}
        self.subscriptions.append(subscription)
        self.active_subscription_ids = [subscription["id"]]
        try:
            self.save_subscription_store()
        except Exception as exc:
            self.subscriptions.remove(subscription)
            messagebox.showerror(tr("Не удалось сохранить"), str(exc))
            return
        self.subscription_name_var.set("")
        self.subscription_url_var.set("")
        self.refresh_subscription_list([subscription["id"]])
        self.update_subscriptions([subscription["id"]])

    def update_selected_subscriptions(self) -> None:
        selected = self.selected_subscription_ids()
        if not selected:
            messagebox.showinfo(tr("Выбери подписку"), tr("Отметь одну или несколько подписок в списке."))
            return
        self.update_subscriptions(selected)

    def update_all_subscriptions(self) -> None:
        if not self.subscriptions:
            messagebox.showinfo(tr("Нет подписок"), tr("Сначала добавь ссылку подписки."))
            return
        self.update_subscriptions([item["id"] for item in self.subscriptions])

    def update_subscriptions(self, subscription_ids: list[str], *, cancel=None, on_complete=None) -> bool:
        if self.subscription_busy:
            return False
        selected = [item.copy() for item in self.subscriptions if item["id"] in subscription_ids]
        if not selected:
            return False
        self.subscription_busy = True
        self.subscription_status_var.set(tr("Обновляю {0} подписок…", len(selected)))

        def fetch_all():
            results = {}
            for index, item in enumerate(selected):
                if self.closing.is_set() or (cancel is not None and cancel.is_set()):
                    break
                self.root.after(0, lambda i=index, sub=item: self.subscription_status_var.set(tr("Обновляю {0}/{1}: {2}…", i + 1, len(selected), sub['name'])))
                try:
                    results[item["id"]] = parse_profiles(item["url"]) or None
                except Exception:
                    results[item["id"]] = None
            if not self.closing.is_set():
                self.root.after(0, complete, results)

        def complete(results):
            try:
                auto_refresh = on_complete is not None
                selection = self.selected_subscription_ids() if auto_refresh else subscription_ids
                self.finish_subscription_updates(results, selection, preserve_profile=auto_refresh)
            finally:
                if on_complete is not None:
                    on_complete()

        try:
            threading.Thread(target=fetch_all, daemon=True).start()
        except RuntimeError:
            self.subscription_busy = False
            raise
        return True

    def finish_subscription_updates(self, results: dict, requested_ids: list[str], *, preserve_profile=False) -> None:
        self.subscription_busy = False
        if not results:
            self.refresh_subscription_list(requested_ids)
            return
        successes = 0
        failures = 0
        for subscription in self.subscriptions:
            if subscription["id"] not in results:
                continue
            profiles = results[subscription["id"]]
            if profiles is None:
                subscription["last_error"] = True
                failures += 1
            else:
                subscription["profiles"] = profiles
                subscription["updated_at"] = datetime.now(timezone.utc).astimezone().isoformat(timespec="minutes")
                subscription.pop("last_error", None)
                successes += 1
        store_saved = True
        try:
            self.save_subscription_store()
        except Exception as exc:
            store_saved = False
            self.log(tr("Не удалось сохранить обновлённый кэш подписок: {0}", exc))
        self.refresh_subscription_list(requested_ids)
        saved_text = tr("Кэш сохранён локально.") if store_saved else tr("Кэш не удалось сохранить на диск.")
        self.subscription_status_var.set(tr("Обновлено: {0}; ошибок: {1}. {2}", successes, failures, saved_text))
        self.log(tr("Обновление подписок завершено: успешно {0}, с ошибкой {1}.", successes, failures))
        if any(item["id"] in self.active_subscription_ids for item in self.subscriptions):
            self.load_cached_subscriptions(self.active_subscription_ids, preserve_profile=preserve_profile)

    def refresh_auto_subscriptions(self, cancel, *, status_var=None, tick=None):
        complete = threading.Event()

        def begin():
            if cancel.is_set() or self.closing.is_set():
                complete.set()
            elif self.subscription_busy:
                self.root.after(150, begin)
            else:
                try:
                    ids = [item["id"] for item in self.subscriptions]
                    if self.update_subscriptions(ids, cancel=cancel, on_complete=complete.set):
                        return
                except RuntimeError:
                    self.log(tr("Не удалось запустить обновление подписок. Использую сохранённые серверы."))
                complete.set()

        self.root.after(0, (self.auto_status if status_var is None else status_var).set,
                        tr("Обновляю все подписки перед замером…"))
        self.root.after(0, begin)
        while not cancel.is_set() and not self.closing.is_set():
            if complete.wait(0.2):
                break
            if tick is not None:
                tick()

    def use_selected_subscriptions(self) -> None:
        selected = self.selected_subscription_ids()
        if not selected:
            messagebox.showinfo(tr("Выбери подписки"), tr("Отметь одну или несколько подписок, чтобы показать их серверы."))
            return
        self.load_cached_subscriptions(selected)

    def load_cached_subscriptions(self, subscription_ids: list[str], *, preserve_profile=False) -> None:
        current = self.profile_combo.current() if preserve_profile else -1
        selected = self.profiles[current] if 0 <= current < len(self.profiles) else None
        profiles = []
        for subscription in self.subscriptions:
            if subscription["id"] not in subscription_ids:
                continue
            for saved in subscription.get("profiles", []):
                profile = json.loads(json.dumps(saved))
                profile["subscription_id"] = subscription["id"]
                profile["name"] = f"{subscription['name']} / {profile['name']}"
                profiles.append(profile)
        if not profiles:
            self.subscription_status_var.set(tr("В выбранных подписках нет кэшированных серверов. Обнови их."))
            if preserve_profile:
                self.set_profiles([])
            return
        self.active_subscription_ids = list(subscription_ids)
        self.set_profiles(profiles)
        if selected is not None:
            key = self.profile_key(selected)
            for index, profile in enumerate(profiles):
                if profile["subscription_id"] == selected.get("subscription_id") and self.profile_key(profile) == key:
                    self.profile_combo.current(index)
                    break
        self.ping_var.set(tr("Профили загружены из локального кэша подписок"))
        self.log(tr("Показано серверов из подписок: {0}", len(profiles)))

    def remove_subscriptions(self) -> None:
        if self.subscription_busy:
            messagebox.showinfo(tr("Идёт обновление"), tr("Дождись завершения обновления перед удалением подписки."))
            return
        ids = set(self.selected_subscription_ids())
        if not ids:
            messagebox.showinfo(tr("Выбери подписку"), tr("Отметь подписки, которые нужно удалить."))
            return
        self.subscriptions = [item for item in self.subscriptions if item["id"] not in ids]
        self.active_subscription_ids = [item for item in self.active_subscription_ids if item not in ids]
        try:
            self.save_subscription_store()
        except Exception as exc:
            messagebox.showerror(tr("Не удалось сохранить"), str(exc))
            return
        self.refresh_subscription_list()
        if not self.active_subscription_ids:
            self.set_profiles([])
        self.log(tr("Удалено подписок: {0}", len(ids)))

    @staticmethod
    def profile_label(profile: dict) -> str:
        ping = profile.get("ping_ms")
        suffix = tr(" — {0} мс туннель", format(ping, ".0f")) if isinstance(ping, (int, float)) else ""
        kind = {
            "hysteria2": "Hysteria 2", "vless": "VLESS", "vmess": "VMess",
            "trojan": "Trojan", "shadowsocks": "Shadowsocks", "socks": "SOCKS", "http": "HTTP",
        }.get(profile.get("protocol"), str(profile.get("protocol", "proxy")).upper())
        return f"[{kind}] {profile['name']}{suffix}"

    @staticmethod
    def profile_key(profile):
        return json.dumps(profile.get("outbound") or profile.get("uri"), sort_keys=True)

    def auto_interval(self):
        try:
            interval = int(self.auto_minutes.get())
        except ValueError:
            interval = 0
        if not 1 <= interval <= 1440:
            raise ValueError(tr("Интервал должен быть от 1 до 1440 минут."))
        return interval

    def toggle_auto(self):
        if self.auto_cancel is not None:
            self.auto_cancel.set()
            self.auto_status.set(tr("Останавливаю после текущей операции…"))
            return
        try:
            ssh = self.ssh if self.can_reconnect_router and self.ssh else self.require_connection()
            interval = self.auto_interval()
            if self.ping_running:
                raise ValueError(tr("Дождись окончания ручного замера."))
            if not self.subscriptions:
                raise ValueError(tr("Сначала добавь ссылку подписки."))
        except Exception as exc:
            messagebox.showerror(tr("Автовыбор"), str(exc))
            return
        quality = quality_selection.QualitySelection() if self.auto_mode.get() == "quality" else None
        follow_voice = self.auto_follow_voice.get()
        keep_awake = os.name == "nt" and self.auto_keep_awake.get()
        cancel = self.auto_cancel = threading.Event()
        self.ping_running = True
        self.auto_button.configure(text=tr("Остановить автовыбор"))
        for button in self.auto_mode_buttons:
            button.state(["disabled"])

        def remember(key):
            if self.auto_current != key:
                self.auto_current = key
                self.auto_profile = self.auto_profiles(False).get(key)

        def notify(message):
            self.root.after(0, self.auto_status.set, message)
            self.root.after(0, self.log, message)

        def switch(key, profile, event):
            if cancel.is_set() or key not in self.auto_profiles(follow_voice):
                return False
            if ssh.run("test ! -e /tmp/flint-full-vpn", timeout=5)[0]:
                raise RuntimeError(tr("Полный VPN уже запущен или переключается. Проверь состояние и при необходимости сделай откат."))
            if cancel.is_set():
                return False
            try:
                self.switch_general(ssh, profile)
            except (OSError, EOFError, paramiko.SSHException):
                # The outcome of an interrupted SSH command can be unknown.
                self.auto_current = None
                self.auto_profile = None
                raise
            except (ValueError, RuntimeError) as exc:
                # The router reports failure after restoring the old profile.
                ssh.check_connection()
                if isinstance(exc, ProfileRollbackError):
                    self.auto_current = None
                    self.auto_profile = None
                    raise
                self.root.after(0, self.log, tr("Не удалось применить профиль {0}. Автовыбор продолжится.", profile["name"]))
                self.root.after(0, self.record_event, "proxy_failed")
                return False
            self.root.after(0, self.record_event, event)
            self.auto_current = key
            self.auto_profile = profile
            engine = "hysteria" if profile.get("protocol") == "hysteria2" else "xray"
            monitor.engine = engine
            self.root.after(0, self.engine_var.set, tr("Основной прокси: {0}", engine))
            return True

        def emergency_switch(key, profile):
            if not switch(key, profile, "proxy_failover"):
                return False
            if quality is not None:
                quality.reset_challenger()
            message = tr("Переключено на резервный сервер {0}.", profile["name"])
            notify(self.sync_auto_voice(ssh, cancel, follow_voice, message))
            return True

        monitor = auto_failover.Monitor(ssh, cancel, lambda: self.auto_profiles(follow_voice),
                                        lambda: self.auto_current, remember, emergency_switch, notify)

        def run():
            nonlocal ssh, quality
            connection_errors = (OSError, EOFError, paramiko.SSHException)
            awake_requested = False
            error = None
            try:
                if keep_awake:
                    awake_requested = set_auto_keep_awake(True)
                    if not awake_requested:
                        self.root.after(0, self.log, tr("Windows не удалось удержать от сна. Автовыбор запущен."))
                while not cancel.is_set():
                    try:
                        monitor.check(force=True)
                        self.refresh_auto_subscriptions(cancel, tick=monitor.check)
                        if cancel.is_set() or self.closing.is_set():
                            return
                        result = self.auto_round(ssh, quality, cancel, switch, follow_voice, monitor)
                        if cancel.is_set():
                            return
                        if not monitor.down:
                            self.root.after(0, self.auto_status.set, tr("{0} Следующий замер через {1} мин.", result, interval))
                        deadline = time.monotonic() + interval * 60
                        while (remaining := deadline - time.monotonic()) > 0:
                            if cancel.wait(min(max(0, monitor.next_check - time.monotonic()), remaining)):
                                return
                            if time.monotonic() < deadline:
                                monitor.check()
                    except connection_errors:
                        if cancel.is_set():
                            return
                        replacement = self.reconnect_auto_router(ssh, cancel)
                        if replacement is None:
                            return
                        ssh = replacement
                        monitor.ssh = replacement
                        monitor.engine = None
                        if quality is not None:
                            quality = quality_selection.QualitySelection()
            except Exception as exc:
                if not self.closing.is_set() and not cancel.is_set():
                    error = tr("Автовыбор остановлен: {0}", str(exc))
                    self.root.after(0, self.log, error)
                    self.root.after(0, self.record_event, "proxy_failed")
            finally:
                if awake_requested:
                    set_auto_keep_awake(False)
                if not self.closing.is_set():
                    self.root.after(0, finished, error)

        def finished(error):
            self.auto_cancel = None
            self.ping_running = False
            self.auto_button.configure(text=tr("Запустить автовыбор"))
            for button in self.auto_mode_buttons:
                button.state(["!disabled"])
            self.auto_status.set(error or tr("Автовыбор остановлен."))

        threading.Thread(target=run, daemon=True).start()

    def reconnect_auto_router(self, ssh, cancel):
        ssh.close()
        self.root.after(0, self.show_auto_reconnecting)
        while not cancel.is_set():
            password = RouterPasswordVault.load() if self.can_reconnect_router else None
            if not password:
                raise RuntimeError(tr("Подключись к Flint 2 снова с включённым «Запомнить пароль»."))
            replacement = None
            try:
                replacement = RouterSSH(ssh.host, ssh.username, password, ssh.port,
                                        trust_prompt=lambda *_: False)
                replacement.check_connection()
            except paramiko.AuthenticationException:
                raise RuntimeError(tr("Роутер не принял логин или пароль.")) from None
            except (OSError, EOFError, paramiko.SSHException):
                if replacement is not None:
                    replacement.close()
                cancel.wait(AUTO_SSH_RETRY_SECONDS)
                continue
            if cancel.is_set() or not self.can_reconnect_router:
                replacement.close()
                if cancel.is_set():
                    return None
                raise RuntimeError(tr("Подключись к Flint 2 снова с включённым «Запомнить пароль»."))
            self.ssh = replacement
            if self.closing.is_set():
                replacement.close()
                return None
            self.root.after(0, self.on_auto_reconnected, replacement)
            return replacement
        return None

    def show_auto_reconnecting(self):
        message = tr("Связь с Flint 2 потеряна. Переподключаюсь…")
        self.auto_status.set(message)
        self.status_var.set(tr("Не подключено"))
        self.status_badge.configure(bg="#E2E9F3", fg="#344C68")
        self.log(message)

    def on_auto_reconnected(self, ssh):
        if self.ssh is not ssh or self.closing.is_set():
            return
        self.status_var.set(tr("Подключено к {0}", ssh.host))
        self.status_badge.configure(bg="#DDF5E9", fg="#146445")
        self.log(tr("Связь с Flint 2 восстановлена. Автовыбор продолжается."))
        self.reset_overview()
        self.on_page_changed()

    def auto_profiles(self, follow_voice):
        # Mix providers so even the first recovery batch can use all subscriptions.
        groups = [sub.get("profiles", []) for sub in list(self.subscriptions)]
        return {self.profile_key(p): p for row in zip_longest(*groups) for p in row
                if p and (not follow_voice or p.get("protocol") != "http")}

    @staticmethod
    def latency_probe(ssh, cancel):
        def latency(profile):
            try:
                return ssh.measure_proxy_latency(profile)
            except (ValueError, RuntimeError):
                return None
            except (OSError, EOFError, paramiko.SSHException):
                if not cancel.is_set():
                    ssh.check_connection()
                return None

        return latency

    def auto_round(self, ssh, quality, cancel, switch, follow_voice, monitor):
        profiles = self.auto_profiles(follow_voice)
        if self.auto_current in profiles:
            self.auto_profile = profiles[self.auto_current]
        delays = {}
        monitor.failed_until = {key: deadline for key, deadline in monitor.failed_until.items()
                                if key in profiles and deadline > time.monotonic()}
        results = auto_failover.parallel_results(profiles.items(), self.latency_probe(ssh, cancel),
                                                 cancel, monitor.check)
        for index, (key, delay) in enumerate(results, 1):
            if not monitor.down:
                self.root.after(0, self.auto_status.set, tr("Замер {0}/{1}", index, len(profiles)))
            if delay is not None:
                delays[key] = delay
                if key not in monitor.ranked:
                    monitor.ranked.append(key)
                if monitor.down and key != self.auto_current and monitor.available(key):
                    monitor.ranked.remove(key)
                    monitor.ranked.insert(0, key)
        if cancel.is_set():
            return ""
        monitor.ranked = sorted(delays, key=delays.get)
        monitor.check(force=True)
        if monitor.down or cancel.is_set():
            return ""
        if time.monotonic() < monitor.hold_until and self.auto_profile and monitor.engine != "off":
            return tr("Переключено на резервный сервер {0}.", self.auto_profile["name"])
        delays = {key: value for key, value in delays.items() if monitor.available(key)}
        if quality is not None:
            result = self.quality_round(ssh, profiles, delays, quality, cancel, switch, follow_voice, monitor)
            if monitor.down or time.monotonic() < monitor.hold_until:
                return result
        elif delays:
            result = tr("Серверы ответили, но переключение не удалось. Повторю в следующем цикле.")
            for key in sorted(delays, key=delays.get):
                if cancel.is_set():
                    return ""
                profile = profiles[key]
                if key == self.auto_current or switch(key, profile, "proxy_auto"):
                    result = tr("{0} — {1} мс.", profile["name"], format(delays[key], ".0f"))
                    break
        else:
            result = tr("Нет доступных серверов.")
        return self.sync_auto_voice(ssh, cancel, follow_voice, result)

    def sync_auto_voice(self, ssh, cancel, follow_voice, result):
        if (not cancel.is_set() and follow_voice and self.auto_profile is not None
                and self.auto_profile.get("protocol") != "http"):
            try:
                if self.switch_discord_voice(ssh, self.auto_profile):
                    self.root.after(0, self.record_event, "proxy_discord")
                    self.root.after(0, self.log, tr("Discord Voice обновлён: {0}", self.auto_profile["name"]))
                result += " " + tr("Discord Voice настроен на выбранный сервер.")
            except (OSError, EOFError, ValueError, RuntimeError, paramiko.SSHException):
                if not cancel.is_set():
                    ssh.check_connection()
                    voice_error = tr("Discord Voice не переключился. Повторю в следующем цикле.")
                    self.root.after(0, self.log, voice_error)
                    self.root.after(0, self.record_event, "proxy_failed")
                    result += " " + voice_error
        return result

    def quality_round(self, ssh, profiles, delays, quality, cancel, switch, follow_voice, monitor):
        current = self.auto_current
        # A manually selected server may not belong to a saved subscription.
        # The quality loop can measure it when its profile is still loaded.
        if current is not None and current not in profiles:
            profile = self.auto_profile
            if profile is not None and (not follow_voice or profile.get("protocol") != "http"):
                profiles[current] = profile
        candidates = quality.shortlist(delays, current if current in profiles else None)
        samples = {}

        def download(profile):
            try:
                return quality_selection.measure(ssh, profile)
            except (OSError, EOFError, ValueError, RuntimeError, paramiko.SSHException):
                if not cancel.is_set():
                    ssh.check_connection()
                return None

        items = ((key, profiles[key]) for key in candidates)
        # A single transfer at a time avoids competing for the same bandwidth.
        for index, (key, sample) in enumerate(auto_failover.parallel_results(
                items, download, cancel, monitor.check, workers=1), 1):
            self.root.after(0, self.auto_status.set, tr("Проверяю загрузку {0}/{1}…", index, len(candidates)))
            samples[key] = sample
            if monitor.down or self.auto_current != current:
                break
        if cancel.is_set():
            return ""
        monitor.check()
        if monitor.down or self.auto_current != current:
            quality.reset_challenger()
            if monitor.down or self.auto_profile is None:
                return ""
            return tr("Переключено на резервный сервер {0}.", self.auto_profile["name"])
        challenger = quality.choose(current, samples)
        good = [key for key, sample in samples.items() if sample is not None]
        good.sort(key=lambda key: quality.metrics(key)[-1], reverse=True)
        monitor.ranked = list(dict.fromkeys(good + monitor.ranked))
        if challenger is None:
            if current in profiles and samples.get(current) is not None:
                name = profiles[current]["name"]
                return self.quality_summary(quality, current, name)
            return tr("Замер качества не удался. Текущий сервер сохранён.")
        name = profiles[challenger]["name"]
        summary = self.quality_summary(quality, challenger, name)
        if quality.rounds < quality_selection.REQUIRED_ROUNDS:
            return tr("{0} Жду повторного замера ({1}/{2}).",
                      summary, quality.rounds, quality_selection.REQUIRED_ROUNDS)
        event = "proxy_quality_recovery" if current in samples and samples[current] is None else "proxy_quality"
        for key in quality.confirmed(current, samples):
            if cancel.is_set():
                return ""
            if self.auto_current != current:
                # The previous switch may have left the active route unknown.
                break
            if switch(key, profiles[key], event):
                quality.reset_challenger()
                return tr("Переключено по качеству: {0}", self.quality_summary(quality, key, profiles[key]["name"]))
        quality.reset_challenger()
        return tr("Серверы ответили, но переключение не удалось. Повторю в следующем цикле.")

    @staticmethod
    def quality_summary(quality, key, name):
        speed, latency, failures, count, _ = quality.metrics(key)
        return tr("{0}: {1:.1f} Мбит/с, {2:.0f} мс, сбоев {3}/{4}.", name, speed, latency, failures, count)

    def pinned_timer_minutes(self):
        value = self.pinned_minutes.get().strip()
        if not value.isascii() or not value.isdecimal() or len(value) > 5 or int(value) > 10080:
            raise ValueError(tr("Укажи от 0 до 10 080 минут."))
        return int(value)

    def update_pinned_timer(self):
        if not self.pinned or not self.pinned.is_active():
            return
        try:
            minutes = self.pinned_timer_minutes()
        except ValueError as exc:
            messagebox.showerror(tr("Постоянный сервер"), str(exc), parent=self.root)
            return
        self.set_pinned_deadline(minutes)

    def set_pinned_deadline(self, minutes):
        self.pinned_deadline = time.monotonic() + minutes * 60 if minutes else None
        self.show_pinned_activity()

    def show_pinned_activity(self):
        count = self.pinned.connection_count()
        text = tr("Открытых TCP-соединений: {0}", count)
        if self.pinned_deadline is None:
            text += " · " + tr("Таймер выключен")
        else:
            seconds = max(0, int(self.pinned_deadline - time.monotonic() + 0.999))
            text += " · " + tr("Отключение через {0}", f"{seconds // 3600:02d}:{seconds // 60 % 60:02d}:{seconds % 60:02d}")
        self.pinned_activity.set(text)

    def start_pinned(self):
        try:
            from pinned_proxy import PinnedProxy

            ssh = self.require_connection()
            profile = self.selected_profile()
            if self.pinned:
                if self.pinned.is_active():
                    raise ValueError(tr("Сначала отключи прежний постоянный сервер."))
                self.stop_pinned()
            minutes = self.pinned_timer_minutes()
            self.pinned = PinnedProxy(ssh.transport, profile)
            self.set_pinned_deadline(minutes)
            self.pinned_timer_button.state(["!disabled"])
            self.fixed_label.set(tr("{0} · SOCKS5 для выбранных приложений: 127.0.0.1:19882", profile["name"]))
            self.pinned_speed_button.state(["!disabled"])
            self.pinned_watch = self.root.after(1500, self.watch_pinned)
        except Exception as exc:
            messagebox.showerror(tr("Постоянный сервер"), str(exc))

    def watch_pinned(self):
        self.pinned_watch = None
        if not self.pinned:
            return
        if self.pinned.is_active():
            if self.pinned_deadline is not None and time.monotonic() >= self.pinned_deadline:
                self.stop_pinned()
                self.fixed_label.set(tr("Постоянный сервер отключён по таймеру."))
                return
            self.show_pinned_activity()
            self.pinned_watch = self.root.after(1500, self.watch_pinned)
        else:
            self.stop_pinned()
            self.fixed_label.set(tr("Связь с постоянным сервером потеряна. Закрепи сервер снова."))

    def stop_pinned(self):
        if self.pinned_watch is not None:
            self.root.after_cancel(self.pinned_watch)
            self.pinned_watch = None
        if self.pinned:
            self.pinned.close()
            self.pinned = None
            self.pinned_deadline = None
            self.pinned_activity.set("")
            self.pinned_timer_button.state(["disabled"])
            self.fixed_label.set(tr("Постоянный сервер отключён."))
            self.pinned_speed_button.state(["disabled"])
            self.pinned_speed_result.set("")

    def check_pinned_speed(self):
        from pinned_proxy import measure_pc_download, measure_router_download

        proxy = self.pinned
        if proxy is None or not proxy.is_active():
            if proxy is not None:
                self.stop_pinned()
                self.fixed_label.set(tr("Связь с постоянным сервером потеряна. Закрепи сервер снова."))
            return
        ssh = self.require_connection()
        self.pinned_speed_button.state(["disabled"])
        self.pinned_speed_result.set(tr("Скачиваю тестовые данные по очереди с ПК и Flint 2…"))

        def worker():
            results = []
            for label, probe in ((tr("С ПК через SSH"), measure_pc_download),
                                 (tr("С Flint 2 без пересылки через SSH"), lambda: measure_router_download(ssh))):
                if not proxy.is_active():
                    break
                try:
                    speed, first_byte, partial = probe()
                    sample = tr("{0:.1f} Мбит/с, первый байт через {1:.0f} мс", speed, first_byte)
                    if partial:
                        sample += tr(" (неполная загрузка)")
                except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
                    sample = str(exc)
                results.append(f"{label}: {sample}")
            self.root.after(0, finish, "\n".join(results))

        def finish(report):
            if self.pinned is proxy and proxy.is_active():
                self.pinned_speed_result.set(report)
                self.pinned_speed_button.state(["!disabled"])

        threading.Thread(target=worker, daemon=True).start()

    def export_guest_tunnel(self):
        title = tr("Туннель для виртуальной машины")
        try:
            profile = self.selected_profile()
        except RuntimeError as exc:
            messagebox.showinfo(title, str(exc), parent=self.root)
            return

        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.transient(self.root)
        dialog.grab_set()
        frame = ttk.Frame(dialog, padding=14)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=tr("Выбранный сервер: {0}", profile["name"]), wraplength=480).pack(anchor="w")
        ttk.Label(frame, text=tr("Конфиг содержит пароль сервера. Храни его внутри своей виртуальной машины."),
                  wraplength=480).pack(anchor="w", pady=6)
        is_hysteria = profile["protocol"] == "hysteria2"
        ttk.Label(frame, text=tr("Гостевая система")).pack(anchor="w")
        guest = ttk.Combobox(frame, values=("Windows", "Linux (systemd-resolved)"), state="readonly", width=26)
        guest.current(0)
        guest.pack(anchor="w", pady=4)
        server_ip = tk.StringVar()
        if is_hysteria:
            ttk.Label(frame, text=tr("IP сервера Hysteria 2 (если указан домен)")).pack(anchor="w", pady=(6, 0))
            ttk.Entry(frame, textvariable=server_ip, width=35).pack(anchor="w", pady=4)
        result = tk.StringVar()
        ttk.Label(frame, textvariable=result, wraplength=480, justify="left").pack(anchor="w", pady=6)

        def export():
            try:
                config = build_guest_config(profile, ("windows", "linux")[guest.current()], server_ip.get())
                filename = filedialog.asksaveasfilename(
                    parent=dialog, defaultextension=".json",
                    initialfile="flint-guest-hysteria.json" if is_hysteria else "flint-guest-xray.json",
                    filetypes=[("JSON", "*.json")])
                if not filename:
                    return
                with open(filename, "w", encoding="utf-8") as file:
                    json.dump(config, file, ensure_ascii=False, indent=2)
                    file.write("\n")
            except (OSError, ValueError, KeyError) as exc:
                messagebox.showerror(title, str(exc), parent=dialog)
                return
            command = ("hysteria client -c " if is_hysteria else "xray run -c ") + json.dumps(os.path.basename(filename), ensure_ascii=False)
            result.set(tr("Скопируй файл в виртуальную машину и запусти там от администратора или root: {0}", command)
                       + ("\n" + tr("Для Hysteria 2 укажи в гостевой системе публичный DNS, например 1.1.1.1.") if is_hysteria else ""))

        ttk.Button(frame, text=tr("Сохранить"), command=export).pack(anchor="w")

    def open_pinned_exe(self):
        from pinned_proxy import LOCAL_PORT, LOOPBACK

        title = tr("Открыть программу (.exe)…")
        proxy = self.pinned
        if not proxy or not proxy.is_active():
            messagebox.showinfo(title, tr("Сначала закрепи сервер."), parent=self.root)
            return
        path = filedialog.askopenfilename(parent=self.root, title=title, filetypes=[("Windows EXE", "*.exe")])
        if not path:
            return

        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.transient(self.root)
        dialog.grab_set()
        frame = ttk.Frame(dialog, padding=14)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=path, wraplength=560).pack(anchor="w")
        ttk.Label(frame, wraplength=560, justify="left", text=tr(
            "Нужен Proxifier для Windows. Сохрани профиль, загрузи его в Proxifier через File → Load Profile "
            "и полностью закрой выбранную программу, если она уже работает. Правило направляет TCP выбранного "
            "файла через постоянный сервер. UDP и другие .exe этим правилом не покрываются."
        )).pack(anchor="w", pady=8)
        applied = tk.BooleanVar(value=False)

        def save_profile():
            destination = filedialog.asksaveasfilename(
                parent=dialog, initialfile="Flint-Pinned.ppx", defaultextension=".ppx",
                filetypes=[("Proxifier profile", "*.ppx")])
            if not destination:
                return
            try:
                proxifier_profile.write_profile(destination, path, LOOPBACK, LOCAL_PORT)
            except ValueError:
                messagebox.showerror(title, tr("Выбери .exe, путь к которому не содержит точки с запятой."), parent=dialog)
                return
            except OSError as exc:
                messagebox.showerror(title, str(exc), parent=dialog)
                return
            applied.set(False)
            confirm.state(["!disabled"])
            launch.state(["disabled"])
            messagebox.showinfo(title, tr("Профиль сохранён: {0}", destination), parent=dialog)

        def open_program():
            if not applied.get():
                return
            if self.pinned is not proxy or not proxy.is_active():
                messagebox.showerror(title, tr("Сначала закрепи сервер."), parent=dialog)
                return
            try:
                subprocess.Popen([path], cwd=os.path.dirname(path))
            except OSError as exc:
                if os.name != "nt" or getattr(exc, "winerror", None) != 740:
                    messagebox.showerror(title, str(exc), parent=dialog)
                    return
                if not messagebox.askyesno(title, tr(
                    "Эта программа требует прав администратора. Убедись, что Proxifier перехватывает "
                    "процессы с повышенными правами, и подтверди запуск через окно Windows (UAC). Продолжить?"
                ), parent=dialog):
                    return
                if self.pinned is not proxy or not proxy.is_active():
                    messagebox.showerror(title, tr("Сначала закрепи сервер."), parent=dialog)
                    return
                try:
                    os.startfile(path, "runas", cwd=os.path.dirname(path))
                except OSError as launch_error:
                    if getattr(launch_error, "winerror", None) != 1223:
                        messagebox.showerror(title, str(launch_error), parent=dialog)
                    return
            dialog.destroy()

        def load_in_proxifier():
            executable = proxifier_profile.find_proxifier()
            if executable is None:
                messagebox.showinfo(title, tr("Proxifier не найден. Установи его из локального комплекта."), parent=dialog)
                return
            if not messagebox.askyesno(title, tr(
                "Загрузить профиль Flint в Proxifier? Он заменит активный профиль Proxifier. "
                "При необходимости сохрани прежний профиль перед переключением."
            ), parent=dialog):
                return
            destination = os.path.join(os.path.dirname(SubscriptionVault.path()), "Flint-Pinned.ppx")
            try:
                proxifier_profile.write_profile(destination, path, LOOPBACK, LOCAL_PORT)
                proxifier_profile.load_profile(executable, destination)
            except ValueError:
                messagebox.showerror(title, tr("Выбери .exe, путь к которому не содержит точки с запятой."), parent=dialog)
                return
            except OSError as exc:
                messagebox.showerror(title, str(exc), parent=dialog)
                return
            applied.set(False)
            confirm.state(["!disabled"])
            launch.state(["disabled"])

        ttk.Button(frame, text=tr("Загрузить профиль в Proxifier…"), command=load_in_proxifier).pack(anchor="w")
        ttk.Button(frame, text=tr("Сохранить профиль Proxifier…"), command=save_profile).pack(anchor="w", pady=(5, 0))
        confirm = ttk.Checkbutton(frame, text=tr("Профиль загружен, Proxifier запущен"), variable=applied,
                                  state="disabled", command=lambda: launch.state(["!disabled" if applied.get() else "disabled"]))
        confirm.pack(anchor="w", pady=6)
        launch = ttk.Button(frame, text=tr("Запустить программу"), command=open_program,
                            style="Accent.TButton", state="disabled")
        launch.pack(anchor="w")

    def open_pinned_browser(self):
        if not self.pinned or not self.pinned.is_active():
            messagebox.showinfo(tr("Постоянный сервер"), tr("Сначала закрепи сервер."))
            return
        path = filedialog.askopenfilename(title=tr("Выбери chrome.exe или msedge.exe"),
                                          filetypes=[(tr("Браузер"), "*.exe")])
        if not path:
            return
        name = os.path.basename(path).lower()
        if name not in {"chrome.exe", "msedge.exe"}:
            messagebox.showerror(tr("Выбор браузера"), tr("Этот запуск поддерживает Chrome и Edge."))
            return
        directory = os.path.join(os.environ["LOCALAPPDATA"], "FlintProxyManager", name + "-profile")
        try:
            subprocess.Popen([path, "--user-data-dir=" + directory,
                              "--proxy-server=socks5://127.0.0.1:19882", "--new-window"])
        except OSError as exc:
            messagebox.showerror(tr("Запуск браузера"), str(exc))

    def ping_profiles(self) -> None:
        if not self.profiles:
            messagebox.showinfo(tr("Нет серверов"), tr("Сначала загрузи профили или подписку."))
            return
        if self.ping_running:
            return
        try:
            ssh = self.require_connection()
        except Exception as exc:
            messagebox.showerror(tr("Нужен роутер"), str(exc))
            return
        profiles = list(self.profiles)
        self.ping_running = True
        self.ping_var.set(tr("Проверяю {0} серверов через Flint 2 до 1.1.1.1…", len(profiles)))
        self.root.update_idletasks()

        def measure():
            results = {}
            for index, profile in enumerate(profiles):
                self.root.after(0, lambda i=index, p=profile: self.ping_var.set(tr("Проверяю {0}/{1}: {2}…", i + 1, len(profiles), p['name'])))
                key = self.profile_key(profile)
                if key in results:
                    continue
                try:
                    results[key] = ssh.measure_proxy_latency(profile)
                except Exception as exc:
                    results[key] = str(exc)
            self.root.after(0, lambda: self.finish_ping(results))

        threading.Thread(target=measure, daemon=True).start()

    def finish_ping(self, results: dict[str, float | str]) -> None:
        self.ping_running = False
        measured = []
        for index, profile in enumerate(self.profiles):
            key = self.profile_key(profile)
            if key not in results:
                continue
            result = results[key]
            measured.append(index)
            if isinstance(result, float):
                profile["ping_ms"] = result
                profile.pop("ping_error", None)
            else:
                profile.pop("ping_ms", None)
                profile["ping_error"] = result
        if not measured:
            self.ping_var.set(tr("Список серверов изменился. Запусти замер заново."))
            return
        self.profile_combo["values"] = [self.profile_label(item) for item in self.profiles]
        good = [(self.profiles[index]["ping_ms"], index) for index in measured if "ping_ms" in self.profiles[index]]
        if good:
            latency, index = min(good)
            self.profile_combo.current(index)
            self.ping_var.set(tr("Лучший доступный: {0} — {1} мс через туннель. Он выбран.", self.profiles[index]['name'], format(latency, ".0f")))
            failures = len(measured) - len(good)
            if failures:
                self.log(tr("Задержка: {0} ответили, {1} недоступны. Выбран профиль с минимальной задержкой туннеля.", len(good), failures))
            else:
                self.log(tr("Задержка измерена для {0} серверов; выбран минимум: {1} ({2} мс через туннель).", len(good), self.profiles[index]['name'], format(latency, ".0f")))
        else:
            self.ping_var.set(tr("Нет доступных серверов — проверь интернет или параметры профилей."))
            failures = []
            for index in measured:
                profile = self.profiles[index]
                lines = str(profile.get("ping_error") or tr("ошибка без подробностей")).splitlines()
                reason = lines[0] if lines else tr("ошибка без подробностей")
                failures.append(f"{profile['name']}: {reason[:220]}")
            detail = "\n".join(failures[:3])
            self.log(tr("Проверка задержки не прошла ни для одного профиля. Причины: ") + detail)
            self.ping_var.set(tr("Замер не удался. Подробная причина записана внизу окна."))

    def selected_profile(self) -> dict:
        index = self.profile_combo.current()
        if index < 0 or index >= len(self.profiles):
            raise RuntimeError(tr("Сначала загрузи профиль и выбери сервер."))
        return self.profiles[index]

    def apply_discord(self) -> None:
        try:
            ssh = self.require_connection()
            if self.auto_cancel is not None:
                raise RuntimeError(tr("Сначала останови автовыбор."))
            profile = self.selected_profile()
            if profile.get("protocol") != "vless":
                raise RuntimeError(tr("Для отдельного Discord Voice сейчас можно выбрать только VLESS."))
            self.switch_discord_voice(ssh, profile)
            self.log(tr("Discord Voice обновлён: {0}", profile['name']))
            self.record_event("proxy_discord")
            messagebox.showinfo(tr("Готово"), tr("Профиль Discord Voice применён. Остальной трафик не затронут."))
        except Exception as exc:
            self.record_event("proxy_failed")
            self.log(str(exc))
            messagebox.showerror(tr("Не удалось применить профиль"), str(exc))

    @staticmethod
    def switch_discord_voice(ssh, profile) -> bool:
        command = """set -eu
umask 077
exec 5>/tmp/flint-discord-profile.lock
flock -n 5
config=/etc/xray_discord/config.json
stage=$(mktemp /etc/xray_discord/.flint-discord.XXXXXX)
backup="$stage.backup"
changed=0
apply_rules() {
    if [ -f /opt/proxy-rules/fpm-bootstrap ]; then
        /bin/sh /opt/proxy-rules/apply.sh 5>&-
    fi
}
listening() {
    netstat -lnup 2>/dev/null | awk '$4 == "127.0.0.1:10054" && $NF ~ /\\/xray$/ {ok=1} END {exit !ok}'
}
cleanup() {
    code=$?
    trap - EXIT
    if [ "$code" -ne 0 ] && [ "$changed" -eq 1 ]; then
        if mv -f "$backup" "$config"; then
            /etc/init.d/xray-discord restart 5>&- >&2 || true
            apply_rules >&2 || echo ROLLBACK_RULES
        else
            echo ROLLBACK_FAILED
        fi
    fi
    rm -f "$stage"
    if [ "$changed" -eq 0 ] || [ "$code" -eq 0 ]; then rm -f "$backup"; fi
    return "$code"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
cat > "$stage"
if cmp -s "$config" "$stage" && listening; then
    if [ -f /opt/proxy-rules/fpm-bootstrap ] &&
        { ! iptables -w -t mangle -C PREROUTING -i br-lan -p udp -j DISCORD_TPROXY 2>/dev/null ||
          ! iptables -w -t mangle -C DISCORD_TPROXY -p udp -m multiport --dports 19294:19344,50000:50100 \\
              -j TPROXY --on-port 10054 --on-ip 127.0.0.1 --tproxy-mark 0x2/0xffffffff 2>/dev/null; }; then
        apply_rules >&2 || { echo RULES; exit 1; }
    fi
    exit 0
fi
/usr/bin/xray run -test -format json -c "$stage" >&2
cp -p "$config" "$backup"
changed=1
mv -f "$stage" "$config"
if /etc/init.d/xray-discord restart 5>&- >&2; then
    for attempt in 1 2 3 4 5; do
        if listening; then
            apply_rules >&2 || { echo RULES; exit 1; }
            echo discord-updated; exit 0
        fi
        sleep 1
    done
fi
exit 1
"""
        status, out, _ = ssh.run_with_input(command, discord_config(profile).encode("utf-8"), timeout=30)
        if status:
            markers = out.splitlines()
            if "ROLLBACK_FAILED" in markers:
                raise RuntimeError(tr("Не удалось вернуть предыдущий профиль Discord Voice. Копия осталась на роутере."))
            if "ROLLBACK_RULES" in markers:
                raise RuntimeError(tr("Профиль Discord Voice восстановлен. Проверь правила маршрутизации."))
            if "RULES" in markers:
                raise RuntimeError(tr("Не удалось применить правила Discord Voice."))
            raise RuntimeError(tr("Роутер не применил профиль Discord."))
        return "discord-updated" in out.splitlines()

    def apply_general(self) -> None:
        try:
            ssh = self.require_connection()
            profile = self.selected_profile()
            if self.auto_cancel is not None:
                raise RuntimeError(tr("Сначала останови автовыбор."))
            self.switch_general(ssh, profile)
            self.record_event("proxy_manual")
            self.auto_current = self.profile_key(profile)
            self.auto_profile = profile
            self.engine_var.set(tr("Основной прокси: ") + ("hysteria" if profile.get("protocol") == "hysteria2" else "xray"))
            label = self.profile_label(profile).split("]", 1)[0].lstrip("[")
            self.log(tr("Основной прокси переключён на {0}: {1}", label, profile['name']))
            messagebox.showinfo(tr("Готово"), tr("Основной прокси переведён на профиль {0}.", label))
            self.check_proxy_status()
        except Exception as exc:
            self.record_event("proxy_failed")
            self.log(str(exc))
            messagebox.showerror(tr("Не удалось применить профиль"), str(exc))

    def switch_general(self, ssh, profile):
        if profile.get("protocol") == "hysteria2":
            self.apply_hysteria_profile(ssh, profile)
            return
        bootstrapped = ssh.run("test -s /opt/proxy-rules/fpm-bootstrap")[0] == 0
        config = general_config(profile, listen="127.0.0.1" if bootstrapped else "0.0.0.0")
        self.apply_router_profile(ssh, "xray", config)

    def apply_hysteria_profile(self, ssh: RouterSSH, profile: dict) -> None:
        original = ssh.read_file("/etc/hysteria/config.yaml")
        updated = hysteria_config(original, profile)
        self.apply_router_profile(ssh, "hysteria", updated, original=original)

    @staticmethod
    def wait_for_proxy(engine):
        port = routing_bootstrap.PROXY_PORTS[engine]
        return f"""for attempt in 1 2 3 4 5 6; do
    if netstat -lnt | grep -q ':{port} '; then break; fi
    sleep 1
done"""

    @staticmethod
    def check_proxy_switch_result(status, out, engine, default_message):
        if not status:
            return
        markers = out.splitlines()
        if "ROUTE_ROLLBACK_FAILED" in markers:
            raise ProfileRollbackError(tr("Не удалось вернуть предыдущий маршрут. Резервная копия осталась на роутере."))
        if "PROFILE_ROLLBACK_FAILED" in markers:
            raise ProfileRollbackError(tr("Не удалось подтвердить восстановление предыдущего VPN-профиля."))
        if "PROFILE_STALE" in markers:
            raise RuntimeError(tr("VPN-профиль изменился на роутере. Повтори переключение."))
        if "PROXY_UNREACHABLE" in markers:
            name = {"xray": "Xray", "hysteria": "Hysteria 2"}[engine]
            raise RuntimeError(tr("Сервер {0} не прошёл контрольный HTTPS-запрос. Прежняя маршрутизация сохранена.", name))
        if "ROUTE_RESTORED" in markers:
            raise RuntimeError(tr("Переключение прокси не удалось. Предыдущий маршрут восстановлен."))
        raise RuntimeError(default_message)

    @staticmethod
    def apply_router_profile(ssh, engine, updated, *, original=None):
        config = {"xray": "/etc/xray_manual/config.json", "hysteria": "/etc/hysteria/config.yaml"}[engine]
        compare = ""
        if original is not None:
            digest = hashlib.sha256(original.encode("utf-8")).hexdigest()
            compare = f'test "$(sha256sum "$config" | cut -d " " -f1)" = {digest} || {{ echo PROFILE_STALE; exit 1; }}'
        command = f"""set -eu
umask 077
exec 5>/tmp/flint-general-profile.lock
flock -n 5
config={config}
service=/etc/init.d/{engine}-manual
{compare}
stage=$(mktemp "${{config}}.XXXXXX")
backup="$stage.backup"
changed=0
cleanup() {{
    code=$?
    trap - EXIT
    if [ "$code" -ne 0 ] && [ "$changed" -eq 1 ]; then
        if mv -f "$backup" "$config"; then
            "$service" restart 5>&- >&2 || echo PROFILE_ROLLBACK_FAILED
        else
            echo PROFILE_ROLLBACK_FAILED
            rm -f "$stage"
            return "$code"
        fi
    fi
    rm -f "$stage" "$backup"
    return "$code"
}}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
cat > "$stage"
test "$(wc -c < "$stage")" -eq {len(updated.encode("utf-8"))}
if [ {engine} = xray ]; then /usr/bin/xray run -test -format json -c "$stage" >&2; fi
cp -p "$config" "$backup"
changed=1
mv -f "$stage" "$config"
"$service" restart 5>&- >&2
{ManagerApp.wait_for_proxy(engine)}
/bin/sh -c {shlex.quote(routing_bootstrap.activate_proxy(engine))}
"""
        status, out, _ = ssh.run_with_input(command, updated.encode("utf-8"), timeout=50)
        message = {"xray": "Роутер не переключил основной прокси на Xray.",
                   "hysteria": "Не удалось применить профиль Hysteria 2. Проверь состояние прокси."}
        ManagerApp.check_proxy_switch_result(status, out, engine, tr(message[engine]))

    def use_hysteria(self) -> None:
        if self.auto_cancel is not None:
            messagebox.showinfo(tr("Автовыбор"), tr("Сначала останови автовыбор."))
            return
        try:
            ssh = self.require_connection()
            script = f"""set -eu
exec 5>/tmp/flint-general-profile.lock
flock -n 5
/bin/sh -c {shlex.quote(routing_bootstrap.activate_proxy("hysteria"))}
"""
            status, out, _ = ssh.run(script, timeout=40)
            self.check_proxy_switch_result(status, out, "hysteria", tr("Не удалось вернуть Hysteria."))
            self.auto_current = None
            self.auto_profile = None
            self.engine_var.set(tr("Основной прокси: hysteria"))
            self.record_event("proxy_hysteria")
            self.log(tr("Основной прокси возвращён на Hysteria."))
            self.check_proxy_status()
        except Exception as exc:
            self.record_event("proxy_failed")
            self.log(str(exc))
            messagebox.showerror(tr("Ошибка"), str(exc))

    def load_router_domains(self, domains) -> None:
        self.domains = sorted(set(domains))
        self.domain_baseline = set(self.domains)
        self.refresh_domains()

    def refresh_domains(self) -> None:
        self.domain_list.delete(0, "end")
        for domain in self.domains:
            self.domain_list.insert("end", ".jp" if domain == JAPAN_DOMAIN_SUFFIX else domain)

    def paste_domains(self, _event=None):
        try:
            value = " ".join(self.root.clipboard_get().splitlines()).strip()
        except tk.TclError:
            value = ""
        if not value:
            self.domain_feedback.set(tr("В буфере обмена нет текста."))
            return "break"
        entry = self.domain_entry
        if entry.selection_present():
            entry.delete("sel.first", "sel.last")
        entry.insert("insert", value)
        entry.focus_set()
        self.domain_feedback.set("")
        return "break"

    def add_domain(self) -> None:
        values = self.domain_var.get().split()
        if not values:
            self.domain_feedback.set(tr("Введи или вставь домен."))
            return
        known = set(self.domains)
        added = []
        duplicates = []
        for value in values:
            try:
                domain = valid_domain(value)
            except ValueError as exc:
                self.domain_feedback.set(tr("Проверь «{0}». {1}", value, exc))
                return
            if domain in known:
                if domain not in duplicates:
                    duplicates.append(domain)
            else:
                known.add(domain)
                added.append(domain)
        if added:
            self.domains = sorted(known)
            self.refresh_domains()
        parts = [tr("Добавлено доменов: {0}.", len(added))] if added else []
        if duplicates:
            parts.append(tr("Домен {0} уже добавлен.", duplicates[0]) if len(duplicates) == 1
                         else tr("Уже добавлены: ") + ", ".join(duplicates) + ".")
        self.domain_feedback.set(" ".join(parts))
        self.domain_var.set("")

    def check_video_host(self) -> None:
        try:
            ssh = self.require_connection()
        except Exception as exc:
            messagebox.showinfo(tr("Проверка видеосервера"), str(exc))
            return
        value = simpledialog.askstring(tr("Проверка видеосервера"), tr("Вставь имя видеосервера YouTube, ссылку или строку ошибки из Chrome:"), parent=self.root)
        if not value:
            return
        match = re.search(r"(?<![\w.-])(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:googlevideo\.com|youtube\.com)(?=[/:\s]|$)", value.lower())
        if not match:
            messagebox.showerror(tr("Проверка видеосервера"), tr("Нужно полное имя сервера под googlevideo.com или youtube.com."))
            return
        host = match.group()
        url = f"https://{host}/generate_204"
        self.video_check_button.state(["disabled"])
        self.log(tr("Проверяю {0}…", host))

        def worker():
            lines = [host]
            try:
                addresses = sorted({row[4][0] for row in socket.getaddrinfo(host, 443, socket.AF_INET, socket.SOCK_STREAM)})
            except OSError as exc:
                addresses = []
                lines.append(tr("DNS на ПК: {0}", exc))
            for address in addresses:
                try:
                    status, out, err = ssh.run(f"ipset test ai_proxy {ipaddress.IPv4Address(address)} 2>&1", timeout=6)
                    result = tr("есть в ai_proxy") if status == 0 else (out or err).strip() or tr("не удалось проверить ai_proxy")
                    lines.append(tr("IPv4 на ПК {0}: {1}", address, result))
                except Exception as exc:
                    lines.append(tr("Проверка ai_proxy: {0}", exc))
            try:
                with urlopen(url, timeout=8) as response:
                    lines.append(tr("HTTPS с ПК: HTTP {0}", response.status))
            except Exception as exc:
                lines.append(tr("HTTPS с ПК: {0}", exc))
            try:
                engine = ssh.read_file("/opt/proxy-rules/current_engine").strip()
                port = {"xray": 10808, "hysteria": 10810}.get(engine)
                if port is None:
                    raise ValueError(tr("Неизвестный основной прокси: {0}", engine))
                status, out, err = ssh.run(f"curl -sS --max-time 8 --socks5-hostname 127.0.0.1:{port} -o /dev/null -w '%{{http_code}}' {shlex.quote(url)}", timeout=12)
                lines.append(tr("Через {0}: ", engine) + ((err.strip() or tr("ошибка подключения")) if status else f"HTTP {out.strip()}"))
            except Exception as exc:
                lines.append(tr("Основной прокси: {0}", exc))
            self.root.after(0, finish, "\n".join(lines))

        def finish(report):
            self.video_check_button.state(["!disabled"])
            self.log(report)
            messagebox.showinfo(tr("Проверка видеосервера"), report)

        threading.Thread(target=worker, daemon=True).start()

    def add_japan_zone(self) -> None:
        if JAPAN_DOMAIN_SUFFIX in self.domains:
            self.domain_feedback.set(tr("Зона .jp уже добавлена."))
            return
        self.domains = sorted({*self.domains, JAPAN_DOMAIN_SUFFIX})
        self.refresh_domains()
        self.domain_feedback.set(tr("Зона .jp добавлена. Нажми «Применить список к роутеру»."))

    def add_domain_preset(self, domains: tuple[str, ...]) -> None:
        known = set(self.domains)
        added = {domain for domain in domains
                 if not any(domain == existing or domain.endswith("." + existing) for existing in known)}
        if not added:
            self.domain_feedback.set(tr("Все домены набора уже есть в списке."))
            return
        self.domains = sorted(known | added)
        self.refresh_domains()
        self.domain_feedback.set(tr("Добавлено доменов: {0}. Нажми «Применить список к роутеру».", len(added)))

    def add_youtube_domains(self) -> None:
        self.domains = sorted(set(self.domains) | YOUTUBE_DOMAINS)
        self.refresh_domains()
        self.log(tr("Добавлены домены YouTube. Нажми «Применить список к роутеру», чтобы обновить маршрут."))

    def remove_domains(self) -> None:
        selected = list(self.domain_list.curselection())
        for index in reversed(selected):
            del self.domains[index]
        self.refresh_domains()

    def apply_domains(self) -> None:
        try:
            ssh = self.require_connection()
            selected = {valid_domain(domain) for domain in self.domains}
            original = ssh.read_file(DNSMASQ_PATH)
            live = set(domains_from_dnsmasq(original))
            domains = sorted((live - (self.domain_baseline - selected)) | (selected - self.domain_baseline))
            if set(domains) == live:
                self.load_router_domains(domains)
                self.domain_feedback.set(tr("Список доменов на роутере уже актуален."))
                return
            updated = dnsmasq_with_domains(original, domains)
            routing_recovery.apply_dnsmasq(ssh, original, updated)
            self.load_router_domains(domains)
            self.log(tr("Список проксируемых сайтов обновлён: {0} доменов.", len(domains)))
            messagebox.showinfo(tr("Готово"), tr("Список применён: {0} доменов. DNS на роутере перезапущен.", len(domains)))
        except Exception as exc:
            self.log(str(exc))
            messagebox.showerror(tr("Не удалось обновить домены"), str(exc))

    def hide_window(self):
        if self.tray:
            self.root.withdraw()
        else:
            self.root.iconify()

    def restore_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def close(self) -> None:
        self.closing.set()
        self.cancel_startup_retry()
        self.can_reconnect_router = False
        self.cancel_overview_timer()
        if self.tray:
            self.tray.close()
            self.tray = None
        if self.auto_cancel is not None:
            self.auto_cancel.set()
        self.stop_pinned()
        self.cancel_stats_timer()
        if self.ssh:
            self.ssh.close()
        self.root.destroy()


def set_auto_keep_awake(enabled: bool) -> bool:
    # Windows tracks the request per thread. The auto-select worker sets and releases it.
    flags = ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if enabled else 0)
    return bool(ctypes.windll.kernel32.SetThreadExecutionState(ctypes.c_uint(flags)))


def main() -> None:
    instance = None
    startup = os.name == "nt" and sys.argv[1:] == ["--startup"]
    try:
        if os.name == "nt":
            from windows_instance import WindowsInstance
            instance = WindowsInstance()
            if not instance.primary:
                if not startup:
                    instance.request_restore()
                return
        language = load_language()
        root = tk.Tk()
        if startup:
            root.withdraw()
        app = ManagerApp(root, language)
        if startup:
            if not app.tray or not app.startup_enabled:
                root.deiconify()
            if app.startup_enabled:
                root.after(0, app.start_on_sign_in)
        if instance:
            def poll_restore():
                if instance.restore_requested():
                    app.restore_window()
                root.after(200, poll_restore)

            root.after(0, poll_restore)
        root.mainloop()
    finally:
        if instance:
            instance.close()


if __name__ == "__main__":
    if sys.argv[1:] == ["--check-ssh"]:
        if sys.stdout:
            print(paramiko.__version__ if paramiko else SSH_IMPORT_ERROR)
        sys.exit(0 if paramiko else 1)
    main()
