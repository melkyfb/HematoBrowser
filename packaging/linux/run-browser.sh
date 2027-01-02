#!/usr/bin/env bash
# Native browser launcher and portable package activation boundary.
# Package-managed installs never write their own installed files.
set -euo pipefail
umask 077
root=$(dirname -- "$(readlink -f -- "${BASH_SOURCE[0]}")")
arg=${1:-}
profile_args=(--persistent-bookmarks)
if [[ $arg == --session-only ]]; then
    arg=""
    profile_args=(--session-only-bookmarks)
fi
active=$root
managed=0
if [[ -f "$root/PORTABLE_MANAGED" && ! -L "$root/PORTABLE_MANAGED" && $(cat "$root/PORTABLE_MANAGED") == hemato-portable-v1 ]]; then
    # Never manage system directories or an installation owned by another user.
    [[ $EUID != 0 && $(/usr/bin/stat -c '%u:%a' -- "$root") == "$EUID:700" ]] || { echo 'Portable root is not private and user-owned' >&2; exit 1; }
    managed=1
fi

valid_tag() { [[ $1 =~ ^v(0|[1-9][0-9]{0,2})\.(0|[1-9][0-9]{0,2})\.(0|[1-9][0-9]{0,2})(-alpha\.(0|[1-9][0-9]{0,2}))?$ ]]; }
tag_rank() {
    valid_tag "$1" || return 1
    local raw=${1#v} core alpha=999 major minor patch
    if [[ $raw == *-alpha.* ]]; then alpha=${raw##*-alpha.}; core=${raw%-alpha.*}; [[ $alpha -le 998 ]] || return 1; else core=$raw; fi
    IFS=. read -r major minor patch <<< "$core"
    [[ $major -le 255 && $minor -le 255 && $patch -le 65 && $((patch*1000+alpha)) -le 65535 ]] || return 1
    printf '%s\n' "$((major*256000000+minor*1000000+patch*1000+alpha))"
}
valid_slot() { [[ $1 == base ]] || valid_tag "$1"; }
version_at() {
    local dir=$1 version=''
    [[ -d "$dir" && ! -L "$dir" && -f "$dir/INSTALLER_VERSION" && ! -L "$dir/INSTALLER_VERSION" ]] || return 1
    IFS= read -r version < "$dir/INSTALLER_VERSION" || return 1
    valid_tag "$version" || return 1
    printf '%s\n' "$version"
}
slot_dir() {
    local slot=$1 dir
    valid_slot "$slot" || return 1
    if [[ $slot == base ]]; then dir=$root; else
        dir="$root/versions/$slot"
        [[ $(version_at "$dir") == "$slot" ]] || return 1
    fi
    [[ -d "$dir" && ! -L "$dir" && -x "$dir/bin/hemato-browser" && ! -L "$dir/bin/hemato-browser" ]] || return 1
    printf '%s\n' "$dir"
}
read_state() {
    current=base previous=base highest=$(version_at "$root") || return 1
    if [[ -e "$root/.hemato-state" || -L "$root/.hemato-state" ]]; then
        [[ -f "$root/.hemato-state" && ! -L "$root/.hemato-state" ]] || return 1
        mapfile -t state < "$root/.hemato-state"
        [[ ${#state[@]} == 3 ]] || return 1
        current=${state[0]} previous=${state[1]} highest=${state[2]}
        valid_slot "$current" && valid_slot "$previous" && valid_tag "$highest" || return 1
    fi
    active=$(slot_dir "$current") || return 1
    slot_dir "$previous" >/dev/null || return 1
}
write_state() {
    local next=$1 prior=$2 watermark=$3 file
    valid_slot "$next" && valid_slot "$prior" && valid_tag "$watermark" || return 1
    file=$(/usr/bin/mktemp -- "$root/.state.XXXXXXXX") || return 1
    if ! printf '%s\n%s\n%s\n' "$next" "$prior" "$watermark" > "$file" || ! /usr/bin/sync -f "$file" || ! /usr/bin/mv -T -- "$file" "$root/.hemato-state"; then
        /usr/bin/rm -f -- "$file"
        return 1
    fi
    /usr/bin/sync -f "$root"
}
update_once() {
    local stage tag result=0 candidate dest
    [[ -x "$active/bin/hemato-updater" && ! -L "$active/bin/hemato-updater" ]] || { echo 'No supported native updater in this installation' >&2; return 1; }
    stage=$(/usr/bin/mktemp -d -- "$root/.update.XXXXXXXX") || return 1
    # The installed worker itself enforces the highest accepted version;
    # explicit rollback never lowers this watermark.
    tag=$("$active/bin/hemato-updater" --stage "$highest" "$stage") || result=$?
    if [[ $result != 0 ]]; then
        /usr/bin/rm -rf -- "$stage"
        [[ $result == 10 ]] && return 0
        echo 'No verified update activated; keeping the current release' >&2
        return 1
    fi
    local new_rank old_rank
    new_rank=$(tag_rank "$tag") || new_rank=-1
    old_rank=$(tag_rank "$highest") || old_rank=-1
    if [[ $old_rank -lt 0 || $new_rank -le $old_rank || ( $tag == *-alpha.* && $highest != *-alpha.* ) || ( $tag != *-alpha.* && $highest == *-alpha.* ) ]]; then
        /usr/bin/rm -rf -- "$stage"; return 1
    fi
    candidate="$stage/hemato-browser-linux-x86_64"
    dest="$root/versions/$tag"
    # The native worker validated and extracted the complete authenticated
    # tree and smoke-tested it. Never execute an archive itself or edit an
    # existing version. A single atomic state replacement commits activation.
    if [[ $(version_at "$candidate") != "$tag" || -e "$dest" || -L "$dest" ]] || ! /usr/bin/mv -T --no-clobber -- "$candidate" "$dest" || [[ -e "$candidate" || ! -d "$dest" ]]; then
        /usr/bin/rm -rf -- "$stage"; return 1
    fi
    /usr/bin/rm -rf -- "$stage"
    /usr/bin/sync -f "$root" || return 1
    write_state "$tag" "$current" "$tag" || return 1
    read_state || return 1
    echo "Verified update activated: $tag" >&2
}

if [[ $managed == 1 ]]; then
    if [[ ! -e "$root/versions" ]]; then /usr/bin/mkdir -m 700 -- "$root/versions"; fi
    [[ -d "$root/versions" && ! -L "$root/versions" && $(/usr/bin/stat -c '%u:%a' -- "$root/versions") == "$EUID:700" ]] || { echo 'Unsafe portable versions directory' >&2; exit 1; }
    [[ ! -L "$root/.hemato-lock" && ! -L "$root/.hemato-auto" && ! -L "$root/.hemato-state" ]] || { echo 'Unsafe portable state path' >&2; exit 1; }
    exec 9>"$root/.hemato-lock"
    /usr/bin/flock -x 9
    read_state || { echo 'Invalid or unavailable portable installation state' >&2; exit 1; }
    case "$arg" in
        --enable-auto-update)
            printf 'enabled\n' > "$root/.hemato-auto"
            echo 'Verified automatic portable updates enabled for future launches.'
            exit 0 ;;
        --disable-auto-update)
            /usr/bin/rm -f -- "$root/.hemato-auto"
            echo 'Automatic updates disabled.'
            exit 0 ;;
        --update-now)
            update_once
            exit $? ;;
        --rollback)
            [[ "$current" != "$previous" ]] || { echo 'No previous release available' >&2; exit 1; }
            /usr/bin/rm -f -- "$root/.hemato-auto"
            write_state "$previous" "$current" "$highest"
            echo 'Previous local release restored; automatic updates disabled.'
            exit 0 ;;
        --update-status)
            printf 'Current: %s\nPrevious: %s\nHighest: %s\nAuto: %s\n' "$current" "$previous" "$highest" "$([[ -f "$root/.hemato-auto" ]] && echo enabled || echo disabled)"
            exit 0 ;;
        '')
            if [[ -f "$root/.hemato-auto" && $(cat "$root/.hemato-auto") == enabled ]]; then
                update_once || true
            fi ;;
        *) echo 'Unknown portable launcher option' >&2; exit 2 ;;
    esac
    /usr/bin/flock -u 9
    exec 9>&-
    export HEMATO_PORTABLE_LAUNCHER="$root/run-browser.sh"
else
    unset HEMATO_PORTABLE_LAUNCHER
    if [[ -n "$arg" ]]; then
    echo 'Automatic activation is only supported by a managed per-user BIN install; use the package manager or manual archive installation.' >&2
        exit 2
    fi
fi

# Metadata belongs to the selected, complete version; never guess it.
export HEMATO_INSTALLED_VERSION=""
if [[ -f "$active/INSTALLER_VERSION" ]]; then
    IFS= read -r HEMATO_INSTALLED_VERSION < "$active/INSTALLER_VERSION" || true
fi
# All About metadata belongs to the selected local archive, not a remote
# latest-release query. A missing or malformed stamp is unavailable.
export HEMATO_SOURCE_COMMIT="" HEMATO_SOURCE_BLOODIUM_COMMIT=""
export HEMATO_CHANGE_1="" HEMATO_CHANGE_2="" HEMATO_CHANGE_3=""
if [[ -f "$active/SOURCE_COMMIT" && ! -L "$active/SOURCE_COMMIT" ]]; then
    IFS= read -r -n 41 HEMATO_SOURCE_COMMIT < "$active/SOURCE_COMMIT" || true
fi
if [[ -f "$active/SOURCE_BLOODIUM_COMMIT" && ! -L "$active/SOURCE_BLOODIUM_COMMIT" ]]; then
    IFS= read -r -n 41 HEMATO_SOURCE_BLOODIUM_COMMIT < "$active/SOURCE_BLOODIUM_COMMIT" || true
fi
if [[ -f "$active/RELEASE_CHANGES" && ! -L "$active/RELEASE_CHANGES" ]]; then
    {
        IFS= read -r -n 181 HEMATO_CHANGE_1 || true
        IFS= read -r -n 181 HEMATO_CHANGE_2 || true
        IFS= read -r -n 181 HEMATO_CHANGE_3 || true
    } < "$active/RELEASE_CHANGES"
fi
# Only the actual system DEB package exposes the explicit administrator
# update action. RPM, archive and managed BIN installations stay separate.
export HEMATO_DEB_INSTALL=""
if [[ $managed == 0 && $root == /opt/hemato-browser && -x /usr/bin/dpkg-query ]] && valid_tag "$HEMATO_INSTALLED_VERSION"; then
    deb_version=${HEMATO_INSTALLED_VERSION#v}
    deb_version=${deb_version/-alpha./~alpha.}
    if [[ $(/usr/bin/dpkg-query -W -f='${db:Status-Abbrev} ${Version} ${Architecture}' hemato-browser:amd64 2>/dev/null || true) == "ii  $deb_version amd64" ]]; then
        HEMATO_DEB_INSTALL=1
    fi
fi
exec "$active/bin/hemato-browser" --responsive-web-ui "$active/bin/hemato-session-renderer" "$active/bin/hemato-network" "${profile_args[@]}"
