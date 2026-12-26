#!/bin/sh
set -eu
umask 077
workspace=$1
case "$workspace" in /tmp/flint-restore-*/*) exit 1 ;; /tmp/flint-restore-*) ;; *) exit 1 ;; esac
test -d "$workspace" && test ! -L "$workspace" || exit 1
snapshot=$workspace/previous
staged=$workspace/staged
planned=$workspace/files
applied=$workspace/applied
directories=$workspace/directories
temporary=
pending_missing=
saved=0
success=0

fail() { echo "$1"; exit 1; }

stage_file() {
    # Stage beside the destination so the final rename is on one filesystem.
    temporary=$(mktemp -d "${2%/*}/.flint-restore.XXXXXX") || return 1
    cp -a "$1" "$temporary/file"
}

replace_file() {
    destination=$2
    stage_file "$1" "$destination" || return 1
    # BusyBox mv has no -T. Remove a symlink explicitly so it cannot be
    # interpreted as a directory, and treat actual directories as conflicts.
    if [ -L "$destination" ]; then rm -f "$destination" || return 1; fi
    [ ! -d "$destination" ] && mv -f "$temporary/file" "$destination" || return 1
    rmdir "$temporary" || return 1
    temporary=
}

cleanup() {
    result=$?
    trap - EXIT
    set +e
    # A signal can arrive between installing a missing file and journaling it.
    if [ -n "$pending_missing" ] && [ -n "$temporary" ] && [ ! -L "$pending_missing" ] &&
        [ "$pending_missing" -ef "$temporary/file" ]; then
        rm -f "$pending_missing" || { echo ROLLBACK_FAILED; return "$result"; }
    fi
    if [ -n "$temporary" ]; then
        rm -f "$temporary/file"
        rmdir "$temporary"
    fi
    if [ "$success" -eq 0 ] && [ "$saved" -eq 1 ]; then
        if [ -s "$applied" ]; then
            restored=1
            while IFS= read -r path; do
                original=$snapshot/$path
                if [ -e "$original" ] || [ -L "$original" ]; then
                    replace_file "$original" "/$path" || restored=0
                else
                    rm -f "/$path" || restored=0
                fi
                if [ -n "$temporary" ]; then
                    rm -f "$temporary/file"
                    rmdir "$temporary"
                    temporary=
                fi
            done < "$applied"
            if [ "$restored" -eq 0 ]; then
                echo ROLLBACK_FAILED
                return "$result"
            fi
            echo ROLLED_BACK
        fi
        # Parents appear before children. Remove newly created directories in reverse order.
        awk '{lines[NR]=$0} END {for (i=NR; i>=1; i--) print lines[i]}' "$directories" |
            while IFS= read -r path; do rmdir "$path" 2>/dev/null || true; done
    fi
    # Keep the workspace only when rollback needs manual recovery.
    rm -rf "$staged" "$snapshot"
    rm -f "$workspace/settings.tgz" "$workspace/routing.tgz" "$planned" "$applied" "$directories" "$workspace/restore.sh"
    rmdir "$workspace"
    return "$result"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM

test "$(id -u)" = 0 || fail PREPARE_FAILED
exec 9>/tmp/flint-router-restore.lock
flock -n 9 || fail BUSY
exec 8>/tmp/flint-bootstrap.lock
flock -n 8 || fail BUSY
exec 7>/tmp/flint-general-profile.lock
flock -n 7 || fail BUSY
exec 6>/tmp/flint-full-vpn.lock
flock -n 6 || fail BUSY
test ! -e /tmp/flint-full-vpn || fail VPN_ACTIVE
if [ -f "$workspace/settings.tgz" ]; then
    exec 5>/tmp/flint-dnsmasq.lock
    flock -n 5 || fail BUSY
fi
mkdir "$staged" "$snapshot" || fail PREPARE_FAILED
test -s "$planned" || fail PREPARE_FAILED
if [ -f "$workspace/settings.tgz" ]; then
    tar -xzpf "$workspace/settings.tgz" -C "$staged" || fail PREPARE_FAILED
fi
tar -xzpf "$workspace/routing.tgz" -C "$staged" || fail PREPARE_FAILED
: > "$applied"
: > "$directories"

# Check parents and save every existing destination before any live file is changed.
while IFS=' ' read -r kind path; do
    source=$staged/$path
    destination=/$path
    case "$kind" in
        file) { [ -f "$source" ] || [ -L "$source" ]; } || fail PREPARE_FAILED ;;
        missing) [ -f "$source" ] && [ ! -L "$source" ] || fail PREPARE_FAILED ;;
        dir) [ -d "$source" ] && [ ! -L "$source" ] || fail PREPARE_FAILED ;;
        *) fail PREPARE_FAILED ;;
    esac
    parent=${destination%/*}
    while [ -n "$parent" ]; do
        if [ -L "$parent" ] || { [ -e "$parent" ] && [ ! -d "$parent" ]; }; then
            fail PATH_CONFLICT
        fi
        parent=${parent%/*}
    done
    if [ "$kind" = dir ]; then
        if [ -L "$destination" ] || { [ -e "$destination" ] && [ ! -d "$destination" ]; }; then
            fail PATH_CONFLICT
        fi
        continue
    fi
    if [ "$kind" = missing ] && { [ -e "$destination" ] || [ -L "$destination" ]; }; then
        fail FILE_CHANGED
    fi
    if [ -L "$destination" ] || [ -f "$destination" ]; then
        mkdir -p "${snapshot}/${path%/*}" || fail PREPARE_FAILED
        cp -a "$destination" "$snapshot/$path" || fail PREPARE_FAILED
    elif [ -e "$destination" ]; then
        fail PATH_CONFLICT
    fi
done < "$planned"

saved=1
while IFS=' ' read -r kind path; do
    destination=/$path
    parent=${destination%/*}
    if [ "$kind" = dir ]; then parent=$destination; fi
    missing=
    while [ -n "$parent" ] && [ ! -d "$parent" ]; do
        missing="$parent
$missing"
        parent=${parent%/*}
    done
    if [ -n "$missing" ]; then
        printf '%s' "$missing" >> "$directories"
        if [ "$kind" = dir ]; then
            parent=$destination
        else
            parent=${destination%/*}
        fi
        (umask 022; mkdir -p "$parent") || fail WRITE_FAILED
    fi
    if [ "$kind" = dir ]; then continue; fi
    if [ "$kind" = missing ]; then
        stage_file "$staged/$path" "$destination" || fail WRITE_FAILED
        pending_missing=$destination
        # A hard link installs the regular file without replacing a path created
        # since the preflight. It is on the same filesystem as its staged copy.
        if ! ln -T "$temporary/file" "$destination"; then
            if [ -e "$destination" ] || [ -L "$destination" ]; then fail FILE_CHANGED; fi
            fail WRITE_FAILED
        fi
        printf '%s\n' "$path" >> "$applied"
        pending_missing=
        rm -f "$temporary/file" && rmdir "$temporary" || fail WRITE_FAILED
        temporary=
    else
        printf '%s\n' "$path" >> "$applied"
        replace_file "$staged/$path" "$destination" || fail WRITE_FAILED
    fi
done < "$planned"
success=1
echo RESTORED
