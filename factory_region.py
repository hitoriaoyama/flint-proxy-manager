"""Read and update the factory region field on the stock Flint 2."""

from dataclasses import dataclass
import hashlib
import re
from pathlib import Path
import tempfile

from localization import tr
from router_backup import download

PARTITION = "/dev/mmcblk0p2"
SIZE = 4096 * 512
OFFSET = 136
MAGIC = b"FLINT-FACTORY-1\x00"
PREFLIGHT = f"""
test "$(id -u)" = 0
test "$(cat /tmp/sysinfo/board_name)" = glinet,gl-mt6000
test -f /etc/glversion
test -b {PARTITION}
grep -qxF PARTNAME=factory /sys/class/block/mmcblk0p2/uevent
test "$(cat /sys/class/block/mmcblk0p2/start)" = 9216
test "$(cat /sys/class/block/mmcblk0p2/size)" = 4096
test "$(cat /proc/gl-hw-info/country_code)" = CN
test "$(uci -q get board_special.hardware.country_code || cat /proc/gl-hw-info/country_code)" = CN
test "$(dd if={PARTITION} bs=1 skip={OFFSET} count=2 2>/dev/null)" = CN
"""



@dataclass(frozen=True)
class Region:
    firmware: str
    hardware: str
    wifi: str

    @property
    def can_change(self) -> bool:
        return self.firmware == self.hardware == "CN"


def read_region(ssh):
    code, output, _ = ssh.run(r"""
test "$(cat /tmp/sysinfo/board_name 2>/dev/null)" = glinet,gl-mt6000 || exit 1
test -f /etc/glversion || exit 1
hardware=$(cat /proc/gl-hw-info/country_code 2>/dev/null)
firmware=$(uci -q get board_special.hardware.country_code || printf '%s' "$hardware")
printf 'hardware=%s\nfirmware=%s\n' "$hardware" "$firmware"
uci -q show wireless | sed -n "s/^wireless\.[^.]*\.country='\([A-Z][A-Z]\)'$/wifi=\1/p"
""", timeout=5)
    if code != 0:
        return None
    codes = {}
    wifi = set()
    for line in output.splitlines():
        key, _, value = line.partition("=")
        if re.fullmatch(r"[A-Z]{2}", value):
            if key == "wifi":
                wifi.add(value)
            else:
                codes[key] = value
    if not codes:
        return None
    return Region(codes.get("firmware", ""), codes.get("hardware", ""), ", ".join(sorted(wifi)))


def save_backup(ssh, filename, crypt):
    code, _, _ = ssh.run("set -eu\n" + PREFLIGHT, timeout=8)
    if code != 0:
        raise RuntimeError(tr("Смена региона доступна только для Flint 2 с заводской разметкой, если аппаратный регион и регион прошивки — CN."))
    data = download(ssh, PARTITION)
    if len(data) != SIZE or data[OFFSET:OFFSET + 2] != b"CN":
        raise RuntimeError(tr("Не удалось получить полную копию заводского раздела."))
    path = Path(filename)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
    try:
        temporary.write_bytes(MAGIC + crypt(data, True))
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
    return hashlib.sha256(data).hexdigest()


def write_us(ssh, backup_sha):
    # The checksum binds the write to the exact partition saved on this PC.
    if len(backup_sha) != 64 or any(c not in "0123456789abcdef" for c in backup_sha):
        raise ValueError("Invalid backup checksum")
    command = f"""
set -eu
exec 9>/tmp/flint-factory-region.lock
flock -x 9
{PREFLIGHT}
test "$(sha256sum {PARTITION} | awk '{{print $1}}')" = {backup_sha}
echo WRITE
printf '%s' US | dd of={PARTITION} bs=1 seek={OFFSET} count=2 conv=notrunc
sync
test "$(dd if={PARTITION} bs=1 skip={OFFSET} count=2 2>/dev/null)" = US
"""
    code, out, _ = ssh.run(command, timeout=20)
    if code != 0:
        if "WRITE" in out.splitlines():
            raise RuntimeError(tr("Не удалось подтвердить запись US. Не повторяй операцию до проверки раздела."))
        raise RuntimeError(tr("Проверка раздела перед записью не прошла. Регион не изменён."))


def reboot_router(ssh):
    code, _, _ = ssh.run("(sleep 2; /sbin/reboot) </dev/null >/dev/null 2>&1 &", timeout=5)
    if code != 0:
        raise RuntimeError(tr("US записан. Перезагрузи Flint 2 вручную."))
