#!/usr/bin/env bash
# Inspect and execute from extracted package roots; never install on the host.
set -euo pipefail
out=$(realpath -- "${1:?distribution directory required}")
version=${2:?release tag required}
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
deb="$out/hemato-browser-linux-x86_64.deb"
rpm="$out/hemato-browser-linux-x86_64.rpm"
bin="$out/hemato-browser-linux-x86_64.bin"
bundle="$work/archive/hemato-browser-linux-x86_64"
mkdir -p "$work/archive" "$work/deb" "$work/rpm" "$work/rpmdb"
mkdir -m 700 "$work/profile-home"
tar -xzf "$out/hemato-browser-linux-x86_64.tar.gz" -C "$work/archive"
change_args=()
if [[ ${GITHUB_REF_TYPE:-} == tag ]]; then
    change_args+=(--require-complete-history --release-tag "${GITHUB_REF_NAME:?missing tag}")
fi
(cd "$root" && python3 -B scripts/build-changes.py "$work/expected-release-changes" "${change_args[@]}")
cmp "$work/expected-release-changes" "$bundle/RELEASE_CHANGES"
test "$(dpkg-deb -f "$deb" Architecture)" = amd64
test "$(dpkg-deb -f "$deb" Version)" = "$(python3 "$root/scripts/installer-version.py" "$version" deb)"
dpkg-deb -x "$deb" "$work/deb"
"$work/deb/opt/hemato-browser/bin/hemato-updater" --inspect-deb "$deb" "$version" "$(cat "$bundle/SOURCE_COMMIT")"
test "$(rpm --dbpath "$work/rpmdb" -qp --queryformat '%{ARCH}' "$rpm")" = x86_64
test "$(rpm --dbpath "$work/rpmdb" -qp --queryformat '%{VERSION}-%{RELEASE}' "$rpm")" = "$(python3 "$root/scripts/installer-version.py" "$version" rpm-version)-$(python3 "$root/scripts/installer-version.py" "$version" rpm-release)"
(cd "$work/rpm" && rpm2cpio "$rpm" | cpio -idm --quiet)
"$bin" --help >/dev/null
target="$work/portable install"
"$bin" --install-dir "$target"
# Refuse an existing destination rather than overwriting data.
touch "$target/keep-me"
if "$bin" --install-dir "$target"; then echo 'Installer overwrote an existing destination'; exit 1; fi
test -f "$target/keep-me"
# A modified payload must be rejected without leaving an installation.
cp "$bin" "$work/corrupt.bin"
printf x >> "$work/corrupt.bin"
if "$work/corrupt.bin" --install-dir "$work/corrupt"; then echo 'Accepted altered installer'; exit 1; fi
test ! -e "$work/corrupt"
for path in "$work/deb/opt/hemato-browser" "$work/rpm/opt/hemato-browser" "$target"; do
    for file in SOURCE_COMMIT SOURCE_BLOODIUM_COMMIT RELEASES.md RELEASE_CHANGES licenses/Liberation-OFL-1.1.txt bin/hemato-browser bin/hemato-updater bin/hemato-headless bin/hemato-session-renderer bin/hemato-network bin/hemato-embed-demo examples/embedded-local.html run-embedded-demo.sh; do
        cmp "$bundle/$file" "$path/$file"
    done
    "$path/bin/hemato-headless" --dump-dom "$path/examples/hello.html" > "$work/dom"
    test -s "$work/dom"
    "$path/bin/hemato-headless" --no-js --screenshot "$work/preview.png" "$path/examples/hello.html"
    test -s "$work/preview.png"
    test -x "$path/run-browser.sh"
    test -x "$path/run-embedded-demo.sh"
    test "$(cat "$path/INSTALLER_VERSION")" = "$version"
done
test "$(cat "$target/PORTABLE_MANAGED")" = hemato-portable-v1
test "$(stat -c '%a' "$target")" = 700
"$target/run-browser.sh" --update-status | grep -F 'Auto: disabled'
for path in "$work/deb" "$work/rpm"; do
    test ! -e "$path/opt/hemato-browser/PORTABLE_MANAGED"
    if "$path/opt/hemato-browser/run-browser.sh" --enable-auto-update; then echo 'Package-managed install accepted portable activation'; exit 1; fi
    test -x "$path/usr/bin/hemato-browser"
    "$path/usr/bin/hemato-headless" --dump-dom "$path/opt/hemato-browser/examples/hello.html" > "$work/dom"
    desktop-file-validate "$path/usr/share/applications/hemato-browser.desktop"
    if [[ ${VALIDATE_INSTALLER_GUI:-0} == 1 ]]; then
        HOME="$work/profile-home" xvfb-run -a -s '-screen 0 1280x800x24' bash -euc '
            "$1" & app=$!
            trap "kill $app 2>/dev/null || true; wait $app 2>/dev/null || true" EXIT
            for _ in {1..100}; do
                if xwininfo -root -tree | grep -F "HematoBrowser - Bloodium HTTPS laboratory"; then exit 0; fi
                kill -0 "$app"
                sleep 0.1
            done
            echo "Installed browser launcher did not create its window" >&2
            exit 1
        ' bash "$path/usr/bin/hemato-browser"
    fi
done
(cd "$out" && sha256sum -c hemato-browser-linux-x86_64.{deb,rpm,bin}.sha256)
echo "DEB, RPM and portable BIN extraction, installed CLI and safety checks passed"
