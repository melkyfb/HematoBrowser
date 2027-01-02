#!/usr/bin/env bash
# The experimental Linux shell owns navigation; do not enable remote scripts.
set -euo pipefail
root=$(dirname -- "$(readlink -f -- "${BASH_SOURCE[0]}")")
# The version is supplied only by the matching local installer/archive metadata.
# Invalid or absent metadata disables discovery rather than guessing a version.
export HEMATO_INSTALLED_VERSION=""
if [[ -f "$root/INSTALLER_VERSION" ]]; then
    IFS= read -r HEMATO_INSTALLED_VERSION < "$root/INSTALLER_VERSION" || true
fi
exec "$root/bin/hemato-browser" --responsive-web-ui "$root/bin/hemato-session-renderer" "$root/bin/hemato-network"
