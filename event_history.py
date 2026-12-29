"""Bounded local history. Only known event codes are stored."""

from datetime import datetime
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

from localization import tr

MESSAGES = {
    "vpn_pending": "Полный VPN запущен. Ожидается подтверждение.",
    "vpn_enabled": "Полный VPN подтверждён.",
    "vpn_failed": "Не удалось включить или подтвердить полный VPN.",
    "rollback_manual": "Запрошен ручной откат полного VPN.",
    "rollback_checks": "Запрошен откат после неудачной проверки VPN.",
    "rollback_timeout": "Роутер запустил откат по таймеру.",
    "rollback_ok": "Откат проверен: прежняя маршрутизация и контрольные запросы восстановились.",
    "rollback_partial": "Полный VPN снят. Восстановление связи подтверждено не полностью.",
    "rollback_failed": "Не удалось подтвердить, что правила полного VPN сняты.",
    "proxy_manual": "Прокси переключён вручную.",
    "proxy_auto": "Автовыбор переключил прокси на сервер с меньшей задержкой.",
    "proxy_failover": "Автовыбор переключил прокси на резервный сервер после сбоя туннеля.",
    "proxy_quality": "Автовыбор подтвердил преимущество нового сервера по качеству связи.",
    "proxy_quality_recovery": "Автовыбор переключил сервер после сбоя загрузки и повторного замера.",
    "proxy_hysteria": "Восстановлен профиль Hysteria 2 на роутере.",
    "proxy_discord": "Обновлён прокси Discord.",
    "proxy_failed": "Не удалось переключить прокси.",
}

LIMIT = 300


class EventHistory:
    def __init__(self, path):
        self.path = Path(path)
        self.items = []
        self.saved = True
        try:
            if self.path.stat().st_size <= 200_000:
                payload = json.loads(self.path.read_text(encoding="utf-8"))
                if not isinstance(payload, list):
                    raise ValueError("Invalid history format")
                self.items = [{key: item[key] for key in ("time", "code", "id") if key in item}
                              for item in payload[-LIMIT:] if self.valid(item)]
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError, KeyError):
            self.saved = False

    @staticmethod
    def valid(item):
        return (
            isinstance(item, dict)
            and isinstance(item.get("code"), str)
            and item["code"] in MESSAGES
            and isinstance(item.get("time"), str)
            and re.fullmatch(r"[0-9T:+.Z-]{19,35}", item["time"])
            and (item.get("id") is None or
                 isinstance(item["id"], str) and re.fullmatch(r"[0-9a-f]{32}", item["id"]))
        )

    def contains(self, code, event_id):
        return any(row.get("id") == event_id and row["code"] == code for row in self.items)

    def add(self, code, event_id=None):
        if code not in MESSAGES or (event_id and self.contains(code, event_id)):
            return False
        item = {"time": datetime.now().astimezone().isoformat(timespec="seconds"), "code": code}
        if event_id and re.fullmatch(r"[0-9a-f]{32}", event_id):
            item["id"] = event_id
        self.items = (self.items + [item])[-LIMIT:]
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent, delete=False) as file:
                temp = Path(file.name)
                try:
                    json.dump(self.items, file, ensure_ascii=False)
                    file.close()
                    temp.replace(self.path)
                finally:
                    file.close()
                    temp.unlink(missing_ok=True)
            self.saved = True
        except OSError:
            self.saved = False
        return True

    def rows(self):
        for item in reversed(self.items):
            try:
                stamp = datetime.fromisoformat(item["time"]).astimezone().strftime("%Y-%m-%d %H:%M:%S")
            except ValueError:
                continue
            yield stamp, tr(MESSAGES[item["code"]])
