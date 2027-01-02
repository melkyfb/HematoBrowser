#!/usr/bin/env bash
# Derive all installer formats from the same checksummed, verified native archive.
set -euo pipefail
umask 022
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
out=$(realpath -- "${1:?distribution directory required}")
tag=${2:?version tag required}
version() { python3 "$root/scripts/installer-version.py" "$tag" "$1"; }
deb_ver=$(version deb)
rpm_ver=$(version rpm-version)
rpm_rel=$(version rpm-release)
prefix=hemato-browser-linux-x86_64
(cd "$out" && sha256sum -c "$prefix.tar.gz.sha256")
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
tar --no-same-owner --no-same-permissions -xzf "$out/$prefix.tar.gz" -C "$work"
bundle="$work/$prefix"
test "$(cat "$bundle/SOURCE_COMMIT")" = "$(git -C "$root" rev-parse HEAD)"
test -x "$bundle/bin/hemato-browser"
if [[ -f "$bundle/INSTALLER_VERSION" ]]; then
    test "$(cat "$bundle/INSTALLER_VERSION")" = "$tag"
fi
printf '%s\n' "$tag" > "$bundle/INSTALLER_VERSION"
install -m 0755 "$root/packaging/linux/run-browser.sh" "$bundle/run-browser.sh"
# Portable self-extracting shell installer: no privileges or package database.
payload="$work/payload.tar.gz"
tar -C "$bundle" -czf "$payload" .
hash=$(sha256sum "$payload" | cut -d' ' -f1)
sed "s/@SHA256@/$hash/g" "$root/packaging/linux/self-extract.sh.in" > "$out/$prefix.bin"
cat "$payload" >> "$out/$prefix.bin"
chmod 0755 "$out/$prefix.bin"
# Shared system payload, symlinks and desktop launcher for DEB/RPM.
stage="$work/stage"
install -d "$stage/opt/hemato-browser" "$stage/usr/bin" "$stage/usr/share/applications"
cp -a "$bundle/." "$stage/opt/hemato-browser/"
ln -s ../../opt/hemato-browser/run-browser.sh "$stage/usr/bin/hemato-browser"
ln -s ../../opt/hemato-browser/bin/hemato-headless "$stage/usr/bin/hemato-headless"
install -m 0644 "$root/packaging/linux/hemato-browser.desktop" "$stage/usr/share/applications/hemato-browser.desktop"
# Derive the minimum glibc ABI from the actual compiled executables.
readelf -V "$bundle"/bin/hemato-* > "$work/glibc-versions"
glibc=$(grep -oE 'GLIBC_[0-9]+(\.[0-9]+)+' "$work/glibc-versions" | sed 's/^GLIBC_//' | sort -V | tail -1)
# DT_RELR requires the glibc 2.36 loader even if imported symbols are older.
if grep -q GLIBC_ABI_DT_RELR "$work/glibc-versions"; then
    glibc=$(printf '%s\n' "$glibc" 2.36 | sort -V | tail -1)
fi
[[ $glibc =~ ^[0-9]+\.[0-9]+(\.[0-9]+)?$ ]]
deb="$work/deb"
cp -a "$stage" "$deb"
install -d "$deb/DEBIAN"
cat > "$deb/DEBIAN/control" <<EOF
Package: hemato-browser
Version: $deb_ver
Section: web
Priority: optional
Architecture: amd64
Maintainer: HematoBrowser contributors
Depends: bash, coreutils, curl, ca-certificates, gzip, util-linux, libc6 (>= $glibc), libx11-6
Homepage: https://github.com/melkyfb/HematoBrowser
Description: Bloodium experimental browser laboratory
 Native X11/XWayland browser and headless rendering engine.
 Pre-alpha; no credentials, untrusted browsing or production security claim.
EOF
# The privileged update preflight rejects group/world writable package
# members. Normalize private build-worktree modes, preserving executable bits.
chmod -R go-w "$deb"
chmod 0755 "$deb/opt/hemato-browser" "$deb/opt/hemato-browser/bin" "$deb/opt/hemato-browser/bin/hemato-updater"
dpkg-deb --root-owner-group --build "$deb" "$out/$prefix.deb"
# RPM uses its native ELF dependency generator; never strip or modify the
# prebuilt and tested executables, or generate extra build-ID symlinks.
rbuild="$work/rpmbuild"
mkdir -p "$rbuild"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS}
spec="$rbuild/SPECS/hemato-browser.spec"
cat > "$spec" <<EOF
Name: hemato-browser
Version: $rpm_ver
Release: $rpm_rel
Summary: Bloodium experimental browser laboratory
License: License not declared (laboratory distribution)
URL: https://github.com/melkyfb/HematoBrowser
BuildArch: x86_64
Requires: bash, coreutils, curl, ca-certificates, gzip, util-linux
%global _rpmformat 4
%global _build_id_links none
%global __os_install_post %{nil}
%description
Native X11/XWayland browser and headless rendering engine.
Pre-alpha; no credentials, untrusted browsing or production security claim.
%install
mkdir -p "%{buildroot}"
cp -a "%{_hemato_stage}/." "%{buildroot}/"
%files
/opt/hemato-browser
/usr/bin/hemato-browser
/usr/bin/hemato-headless
/usr/share/applications/hemato-browser.desktop
EOF
mkdir -p "$work/rpmdb" "$work/rpmtmp"
rpmbuild -bb --define "_topdir $rbuild" --define "_hemato_stage $stage" --define "_dbpath $work/rpmdb" --define "_tmppath $work/rpmtmp" "$spec"
rpm_path="$rbuild/RPMS/x86_64/hemato-browser-$rpm_ver-$rpm_rel.x86_64.rpm"
test -f "$rpm_path"
cp "$rpm_path" "$out/$prefix.rpm"
(cd "$out" && for ext in deb rpm bin; do sha256sum "$prefix.$ext" > "$prefix.$ext.sha256"; done)
