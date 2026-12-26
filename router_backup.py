"""Local, authenticated backup of GL settings and Flint Proxy Manager router files."""
import io
import os
import posixpath
import re
import tarfile
import tempfile
import uuid
import zipfile
from pathlib import Path

from localization import tr
import router_restore
from router_restore import checked

from routing_recovery import FILES, OPTIONAL_FILES, SERVICES, identity

MAGIC = b'FLINT-BACKUP-1\x00'
LIMIT = 160 * 1024 * 1024
EXTRA_ROUTING_FILES = ("etc/firewall.matepad-proxy",)
LIBEVENT_LINK = "usr/lib/libevent_core-2.1.so.7"
LIBEVENT_TARGET = re.compile(r"libevent_core-2\.1\.so\.7\.[0-9]+\.[0-9]+$")
SERVICE_LINK = re.compile(r"etc/rc\.d/[SK][0-9]{2}(" + "|".join(SERVICES) + r")$")
SYSTEM_LINKS = {"etc/samba/smb.conf": "/var/etc/smb.conf"}
REPEATED_SYSUPGRADE_FILES = {"etc/uhttpd.crt", "etc/uhttpd.key"}


def download(ssh, path):
    with ssh.transport.open_session(timeout=15) as ch:
        ch.settimeout(180)
        ch.exec_command('cat ' + path)
        with ch.makefile('rb') as stream:
            data = stream.read(LIMIT + 1)
        if len(data) > LIMIT or ch.recv_exit_status():
            raise ValueError(tr("Не удалось прочитать архив целиком (предел 160 МБ)."))
        return data


def inspect_archive(data, system, *, external_libevent=False):
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
        members = {}
        size = 0
        for member in archive:
            name = member.name.removeprefix('./')
            if (not name or name == "." or posixpath.normpath(name) != name or name.startswith('/')
                    or '..' in name.split('/') or any(ord(char) < 32 or ord(char) == 127 for char in name)):
                raise ValueError(tr("Небезопасный путь в архиве."))
            if name in members:
                # GL.iNet's sysupgrade lists these files twice. Accept identical
                # regular copies only.
                prior = members[name]
                if (system and name in REPEATED_SYSUPGRADE_FILES and prior.isfile() and member.isfile()
                        and prior.size == member.size <= 1024 * 1024
                        and archive.extractfile(prior).read() == archive.extractfile(member).read()):
                    size += member.size
                    if size > LIMIT:
                        raise ValueError(tr("Распакованная копия превышает предел 160 МБ."))
                    continue
                raise ValueError(tr("Архив содержит повторяющиеся записи или слишком много файлов."))
            if len(members) >= 10000:
                raise ValueError(tr("Архив содержит повторяющиеся записи или слишком много файлов."))
            if system:
                allowed = member.isfile() or member.isdir()
                if member.issym():
                    # Preserve known OpenWrt links and ordinary relative sysupgrade links.
                    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(name), member.linkname))
                    allowed = (SYSTEM_LINKS.get(name) == member.linkname or
                               (not resolved.startswith(('/', '../')) and resolved != '..' and bool(member.linkname)))
            else:
                service = SERVICE_LINK.fullmatch(name)
                allowed = member.isfile() and name in (*FILES, *OPTIONAL_FILES, *EXTRA_ROUTING_FILES)
                if name.startswith("usr/lib/") and LIBEVENT_TARGET.fullmatch(name.removeprefix("usr/lib/")):
                    allowed = member.isfile() and member.size > 0
                if name == LIBEVENT_LINK and member.issym():
                    allowed = LIBEVENT_TARGET.fullmatch(member.linkname) is not None
                if service:
                    allowed = member.issym() and member.linkname in {
                        f"../init.d/{service[1]}", f"/etc/init.d/{service[1]}",
                    }
            if not allowed:
                raise ValueError(tr("Архив содержит недопустимую запись: {0}.", name))
            members[name] = member
            size += member.size
            if size > LIMIT:
                raise ValueError(tr("Распакованная копия превышает предел 160 МБ."))
        for name in members:
            parent = posixpath.dirname(name)
            while parent:
                if parent in members and not members[parent].isdir():
                    raise ValueError(tr("Небезопасный путь в архиве."))
                parent = posixpath.dirname(parent)
        if system:
            for name in ('etc/config/network', 'etc/config/firewall'):
                member = members.get(name)
                if member is None or not member.isfile() or not member.size:
                    raise ValueError(tr("Архив не содержит обязательный файл: {0}.", name))
            for name, member in members.items():
                if (name.startswith('etc/config/wireguard') or name == 'etc/config/dhcp') and not member.isfile():
                    raise ValueError(tr("Архив не содержит обязательный файл: {0}.", name))
        else:
            library = members.get(LIBEVENT_LINK)
            if library and library.issym() and "usr/lib/" + library.linkname not in members and not external_libevent:
                raise ValueError(tr("В копии отсутствует библиотека libevent для redsocks."))
        return size, members


def restore_manifest(settings, routing):
    members = {**settings, **routing}
    for name in settings.keys() & routing.keys():
        if settings[name].type != routing[name].type:
            raise ValueError(tr("Архив содержит недопустимую запись: {0}.", name))
    for name in members:
        parent = posixpath.dirname(name)
        while parent:
            if parent in members and not members[parent].isdir():
                raise ValueError(tr("Небезопасный путь в архиве."))
            parent = posixpath.dirname(parent)
    return "".join(f'{"dir" if member.isdir() else "file"} {name}\n' for name, member in members.items()).encode()


def capture(ssh, filename, crypt):
    ident = identity(ssh)
    tmp = '/tmp/flint-backup-' + uuid.uuid4().hex
    configs = ' '.join((*FILES, *OPTIONAL_FILES, *EXTRA_ROUTING_FILES))
    links = ' '.join('/etc/rc.d/[SK][0-9][0-9]' + s for s in SERVICES)
    try:
        checked(ssh.run(f'''set -e; umask 077; mkdir {tmp}; cd /
            sysupgrade -b {tmp}/settings.tgz
            set --
            for f in {configs}; do
                if [ -f "$f" ] || [ -L "$f" ]; then set -- "$@" "${{f#/}}"; fi
            done
            for f in {links}; do
                if [ -L "$f" ]; then set -- "$@" "${{f#/}}"; fi
            done
            for f do
                case "$f" in
                    etc/rc.d/*) ;;
                    {LIBEVENT_LINK})
                        if [ -L "$f" ]; then
                            target=$(readlink "$f")
                            printf '%s\n' "$target" | grep -Eq '{LIBEVENT_TARGET.pattern}'
                            test -s "usr/lib/$target" && test ! -L "usr/lib/$target"
                            set -- "$@" "usr/lib/$target"
                        fi ;;
                    *) if [ -L "$f" ]; then echo "Unexpected symlink: $f" >&2; exit 1; fi ;;
                esac
            done
            tar -czf {tmp}/routing.tgz "$@"
            opkg list-installed > {tmp}/packages.txt
            ''', timeout=240))
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as z:
            z.writestr('device', ident)
            manifests = []
            for name in ('settings.tgz', 'routing.tgz', 'packages.txt'):
                data = download(ssh, tmp + '/' + name)
                if name.endswith('.tgz'):
                    _, members = inspect_archive(data, name == 'settings.tgz')
                    manifests.append(members)
                z.writestr(name, data)
            restore_manifest(*manifests)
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
        names = ('device', 'settings.tgz', 'routing.tgz', 'packages.txt')
        if sorted(z.namelist()) != sorted(names) or sum(z.getinfo(n).file_size for n in names) > LIMIT:
            raise ValueError(tr("Копия содержит неполный или слишком большой набор файлов."))
        if z.getinfo('device').file_size > 8192 or z.getinfo('packages.txt').file_size > 2 * 1024 * 1024:
            raise ValueError(tr("Копия содержит неполный или слишком большой набор файлов."))
        saved = z.read('device').decode()
        if identity(ssh) != saved:
            raise ValueError(tr("Нужен тот же Flint 2 с исходной прошивкой: ") + ' / '.join(saved.splitlines()[:3]))
        archives = {n: z.read(n) for n in ('settings.tgz', 'routing.tgz')}
        packages = z.read('packages.txt').decode().splitlines()
    settings_size, settings = inspect_archive(archives['settings.tgz'], True)
    routing_size, routing = inspect_archive(archives['routing.tgz'], False, external_libevent=True)
    library = routing.get(LIBEVENT_LINK)
    # Older backups stored just the link. They are usable when the target is already installed.
    if library and library.issym() and "usr/lib/" + library.linkname not in routing:
        target = f'/usr/lib/{library.linkname}'
        if ssh.run(f"test -s {target} && test ! -L {target}")[0]:
            raise ValueError(tr("В копии отсутствует библиотека libevent для redsocks."))
    current = set(checked(ssh.run('opkg list-installed')).splitlines())
    router_restore.apply(ssh, archives, restore_manifest(settings, routing), settings_size + routing_size)
    missing = [p for p in packages if p not in current]
    return (tr("Файлы восстановлены. Перезагрузи роутер и подключись по адресу и паролю из копии.") +
            (tr("\nПроверь отдельно пакеты (отсутствуют или другая версия): ") + ', '.join(missing) if missing else ''))
