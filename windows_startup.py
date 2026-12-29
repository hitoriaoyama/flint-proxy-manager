"""Per-user Windows sign-in launch and its saved Auto Select options."""

import json
from pathlib import Path
import subprocess
import sys
import winreg


RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_KEY = r"Software\FlintProxyManager"
RUN_NAME = "FlintProxyManager"
OPTIONS_NAME = "StartupOptions"
ARGUMENT = "--startup"


def enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            command, _ = winreg.QueryValueEx(key, RUN_NAME)
    except FileNotFoundError:
        return False
    return bool(command)


def load_options():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, APP_KEY) as key:
            raw, _ = winreg.QueryValueEx(key, OPTIONS_NAME)
        options = json.loads(raw)
    except (FileNotFoundError, ValueError, TypeError):
        return None
    if not isinstance(options, dict):
        return None
    if not all(isinstance(options.get(name), str) and options[name].strip() for name in ("host", "user")):
        return None
    if options.get("mode") not in ("latency", "quality"):
        return None
    if type(options.get("minutes")) is not int or not 1 <= options["minutes"] <= 1440:
        return None
    if not all(isinstance(options.get(name), bool) for name in ("follow_voice", "keep_awake")):
        return None
    return options


def save_options(options):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, APP_KEY) as key:
        winreg.SetValueEx(key, OPTIONS_NAME, 0, winreg.REG_SZ, json.dumps(options))


def enable(options):
    executable = Path(sys.executable).resolve()
    if getattr(sys, "frozen", False):
        arguments = [str(executable), ARGUMENT]
    else:
        executable = executable.with_name("pythonw.exe")
        if not executable.is_file():
            raise FileNotFoundError(executable)
        arguments = [str(executable), str(Path(__file__).with_name("app.py").resolve()), ARGUMENT]
    command = subprocess.list2cmdline(arguments)
    if len(command) > 260:
        raise ValueError("Windows Run command exceeds 260 characters")
    save_options(options)
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
        winreg.SetValueEx(key, RUN_NAME, 0, winreg.REG_SZ, command)


def disable():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, RUN_NAME)
    except FileNotFoundError:
        pass
