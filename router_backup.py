"""Local, authenticated backup of GL settings and Flint Proxy Manager router files."""
import hashlib
import io
import os
import tarfile
import tempfile
import uuid
import zipfile
from pathlib import Path

from localization import tr

from routing_recovery import FILES, SERVICES, checked, identity

MAGIC = b'FLINT-BACKUP-1\x00'
LIMIT = 160 * 1024 * 1024


def download(ssh, path):
    with ssh.transport.open_session(timeout=15) as ch:
        ch.settimeout(180)
        ch.exec_command('cat ' + path)
        with ch.makefile('rb') as stream:
            data = stream.read(LIMIT + 1)
        if len(data) > LIMIT or ch.recv_exit_status():
            raise ValueError(tr("Не удалось прочитать архив целиком (предел 160 МБ)."))
        return data


def size_and_check(data, system):
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
        members = archive.getmembers()
        names = {m.name.removeprefix('./') for m in members}
        if any(n.startswith('/') or '..' in n.split('/') for n in names):
            raise ValueError(tr("Небезопасный путь в архиве."))
        if system and 'etc/config/network' not in names:
            raise ValueError(tr("В архиве отсутствуют настройки сети."))
        return sum(m.size for m in members)


def capture(ssh, filename, crypt):
    ident = identity(ssh)
    tmp = '/tmp/flint-backup-' + uuid.uuid4().hex
    configs = ' '.join(FILES)
    links = ' '.join('/etc/rc.d/[SK][0-9][0-9]' + s for s in SERVICES)
    try:
        checked(ssh.run(f'''set -e; umask 077; mkdir {tmp}; cd /
            sysupgrade -b {tmp}/settings.tgz
            set --
            for f in {configs} {links}; do
                if [ -f "$f" ] || [ -L "$f" ]; then set -- "$@" "${{f#/}}"; fi
            done
            tar -czf {tmp}/routing.tgz "$@"
            opkg list-installed > {tmp}/packages.txt
            ''', timeout=240))
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as z:
            z.writestr('device', ident)
            for name in ('settings.tgz', 'routing.tgz', 'packages.txt'):
                data = download(ssh, tmp + '/' + name)
                if name.endswith('.tgz'):
                    size_and_check(data, name == 'settings.tgz')
                z.writestr(name, data)
    finally:
        ssh.run(f'rm -f {tmp}/settings.tgz {tmp}/routing.tgz {tmp}/packages.txt; rmdir {tmp}')
    payload = buf.getvalue()
    if len(payload) > LIMIT:
        raise ValueError(tr("Копия превышает предел 160 МБ."))
    dest = Path(filename)
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as out:
        temp = Path(out.name)
    try:
        temp.write_bytes(MAGIC + crypt(payload, True))
        os.replace(temp, dest)
    finally:
        temp.unlink(missing_ok=True)
    return tr("Копия сохранена: ") + str(dest)


def restore(ssh, filename, crypt):
    path = Path(filename)
    if path.stat().st_size > LIMIT + 65536:
        raise ValueError(tr("Слишком большой файл копии."))
    raw = path.read_bytes()
    if not raw.startswith(MAGIC):
        raise ValueError(tr("Выбери копию .flintbackup, созданную этим приложением."))
    with zipfile.ZipFile(io.BytesIO(crypt(raw[len(MAGIC):], False))) as z:
        saved = z.read('device').decode()
        if identity(ssh) != saved:
            raise ValueError(tr("Нужен тот же Flint 2 с исходной прошивкой: ") + ' / '.join(saved.splitlines()[:3]))
        archives = {n: z.read(n) for n in ('settings.tgz', 'routing.tgz')}
        packages = z.read('packages.txt').decode().splitlines()
    needed = sum(size_and_check(d, n == 'settings.tgz') for n, d in archives.items())
    tmp = '/tmp/flint-restore-' + uuid.uuid4().hex
    checked(ssh.run(f'umask 077; mkdir {tmp}'))
    try:
        for mount, size in [('/tmp', sum(map(len, archives.values()))), ('/overlay', needed)]:
            free = int(checked(ssh.run(f"df -Pk {mount} | tail -1 | awk '{{print $4}}'")).strip()) * 1024
            if free < size + 4*1024*1024:
                raise ValueError(tr("Недостаточно места в ") + mount)
        current = set(checked(ssh.run('opkg list-installed')).splitlines())
        for name, data in archives.items():
            dest = tmp + '/' + name
            checked(ssh.run_with_input(f"umask 077; cat > {dest} && echo '{hashlib.sha256(data).hexdigest()}  {dest}' | sha256sum -c -", data, timeout=240))
        checked(ssh.run(f'cd / && sysupgrade -r {tmp}/settings.tgz && tar -xzpf {tmp}/routing.tgz', timeout=240))
    finally:
        ssh.run(f'rm -f {tmp}/settings.tgz {tmp}/routing.tgz; rmdir {tmp}')
    missing = [p for p in packages if p not in current]
    return (tr("Файлы восстановлены. Перезагрузи роутер и подключись по адресу и паролю из копии.") +
            (tr("\nПроверь отдельно пакеты (отсутствуют или другая версия): ") + ', '.join(missing) if missing else ''))
