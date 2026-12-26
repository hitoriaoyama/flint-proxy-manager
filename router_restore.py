"""Transfer and apply a validated file transaction on Flint 2."""

import hashlib
from pathlib import Path
import uuid

from localization import tr


SCRIPT = Path(__file__).with_name("router_restore.sh")


def checked(result):
    code, out, err = result
    if code:
        raise RuntimeError((err or out).strip() or tr("Команда на роутере завершилась с кодом {0}.", code))
    return out


def apply(ssh, archives, manifest, expanded_size):
    """Upload files before handing control of the private directory to the router."""
    transfer = {**archives, "files": manifest, "restore.sh": SCRIPT.read_text(encoding="utf-8").encode()}
    # Keep room for the archive, its extracted files, and a scratch/rollback reserve.
    for mount, needed in (("/tmp", sum(map(len, transfer.values())) + expanded_size),
                          ("/overlay", expanded_size)):
        free = int(checked(ssh.run(f"df -Pk {mount} | tail -1 | awk '{{print $4}}'")).strip()) * 1024
        if free < needed + 4 * 1024 * 1024:
            raise ValueError(tr("Недостаточно места в ") + mount)

    tmp = "/tmp/flint-restore-" + uuid.uuid4().hex
    checked(ssh.run(f"umask 077; mkdir {tmp}"))
    started = False
    try:
        for name, data in transfer.items():
            dest = tmp + "/" + name
            checksum = hashlib.sha256(data).hexdigest()
            checked(ssh.run_with_input(
                f"umask 077; cat > {dest} && echo '{checksum}  {dest}' | sha256sum -c -", data, timeout=240))
        started = True
        try:
            code, out, _ = ssh.run(f"/bin/sh {tmp}/restore.sh {tmp}", timeout=240)
        except Exception as exc:
            raise RuntimeError(tr("Не удалось получить результат восстановления. Рабочий каталог роутера находится по пути {0}.", tmp)) from exc
        if code or "RESTORED" not in out.splitlines():
            messages = {
                "BUSY": "На роутере уже выполняется восстановление резервной копии.",
                "VPN_ACTIVE": "Перед восстановлением резервной копии отключи полный VPN.",
                "PATH_CONFLICT": "Тип файла или каталога на роутере конфликтует с копией. Восстановление не началось.",
                "FILE_CHANGED": "Файлы маршрутизации изменились. Проверь состояние и повтори восстановление.",
                "PREPARE_FAILED": "Не удалось подготовить файлы и сохранить текущие настройки роутера.",
                "ROLLED_BACK": "Восстановление прервалось. Прежние файлы возвращены.",
                "ROLLBACK_FAILED": "Не удалось вернуть часть прежних файлов. Копия осталась на роутере в {0}.",
            }
            tag = out.strip().splitlines()[-1] if out.strip() else ""
            message = messages.get(tag, "Не удалось записать файлы резервной копии.")
            raise RuntimeError(tr(message, tmp) if tag == "ROLLBACK_FAILED" else tr(message))
    finally:
        # After handoff the router owns the directory, even if the SSH session drops.
        if not started:
            try:
                ssh.run(f"rm -rf {tmp}")
            except Exception:
                pass
