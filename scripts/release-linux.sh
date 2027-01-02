#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$root"
out=$(realpath -m -- "${1:-dist}")
mkdir -p "$out"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
bundle="$work/hemato-browser-linux-x86_64"
mkdir -p "$bundle/bin"
export BLOOD_JOBS="${BLOOD_JOBS:-2}"
export BLOOD_DB="${BLOOD_DB:-$work/db}"
python3 -B tests/submodule_layout_test.py
python3 -B tests/build_changes_test.py
blood --version | grep -F 'blood 0.0.28 '
blood check --offline
blood test --offline
for target in headless embed_demo renderer session_renderer broker browser updater network extension_inspect extension_lab extension_registry_lab extension_profile_lab sandbox_probe; do
    bin=${target//_/-}
    blood build --offline --release "app.$target.main" -o "$bundle/bin/hemato-$bin"
done
export EMBED_DEMO="$bundle/bin/hemato-embed-demo" BIN="$bundle/bin/hemato-headless" RENDERER="$bundle/bin/hemato-renderer" SESSION_RENDERER="$bundle/bin/hemato-session-renderer" BROKER="$bundle/bin/hemato-broker" NETWORK="$bundle/bin/hemato-network" BROWSER="$bundle/bin/hemato-browser" INSPECTOR="$bundle/bin/hemato-extension-inspect" EXTENSION_LAB="$bundle/bin/hemato-extension-lab" REGISTRY_LAB="$bundle/bin/hemato-extension-registry-lab" PROFILE_LAB="$bundle/bin/hemato-extension-profile-lab" SANDBOX_PROBE="$bundle/bin/hemato-sandbox-probe"
python3 -B vendor/bloodium/tests/reference_bundle_test.py
UPDATER="$bundle/bin/hemato-updater" python3 -B tests/updater_integration.py
UPDATER="$bundle/bin/hemato-updater" python3 -B tests/deb_update_integration.py
for suite in integration ipc_integration sandbox_integration raster_integration object_fit_reference grid_percentage_reference grid_named_areas_reference session_integration dom_event_phases_reference dom_ready_lifecycle_reference dom_task_scheduler_reference checkable_controls_reference link_integration viewport_integration scroll_patch_integration embed_integration embed_multi_integration embed_pending_integration embed_input_integration embed_interleaved_integration embed_fleet_integration embed_suspend_integration embed_snapshot_integration embed_budget_integration embed_guarded_integration embed_disposal_integration embed_notice_integration embed_bundle_integration embed_target_viewport_integration embed_region_integration network_integration public_web_integration extensions_integration extension_realm_integration extension_registry_integration extension_profile_integration; do
    python3 "vendor/bloodium/tests/$suite.py"
done
if [[ ${RELEASE_GUI_TESTS:-1} == 1 ]]; then
    for suite in browser_integration navigation_integration session_gui_integration link_gui_integration link_policy_integration web_gui_integration viewport_gui_integration scroll_gui_integration address_gui_integration embedded_gui_integration bookmarks_gui_integration bookmarks_profile_gui_integration updates_gui_integration tab_history_gui_integration menu_gui_integration active_build_gui_integration deb_updates_gui_integration; do
        echo "=== $suite ==="
        REQUIRE_GUI_RESIZE=1 xvfb-run -a -s '-screen 0 1280x800x24' python3 -u "tests/$suite.py"
    done
else
    echo 'GUI validation skipped: local packaging check only, not eligible for publication.'
fi
cp -a vendor/bloodium/examples "$bundle/examples"
cp examples/embedded-local.html "$bundle/examples/embedded-local.html"
cp docs/RELEASES.md "$bundle/RELEASES.md"
change_args=()
if [[ ${GITHUB_REF_TYPE:-} == tag ]]; then
    change_args+=(--require-complete-history --release-tag "${GITHUB_REF_NAME:?missing tag}")
fi
python3 -B scripts/build-changes.py "$bundle/RELEASE_CHANGES" "${change_args[@]}"
cp -a vendor/bloodium/docs/licenses "$bundle/licenses"
# Tagged release archives and all derived installers share the exact tag.
if [[ ${GITHUB_REF_TYPE:-} == tag ]]; then
    tag=${GITHUB_REF_NAME:?missing tag}
    python3 scripts/installer-version.py "$tag" deb >/dev/null
    printf '%s\n' "$tag" > "$bundle/INSTALLER_VERSION"
fi
install -m 0755 packaging/linux/run-browser.sh "$bundle/run-browser.sh"
git rev-parse HEAD > "$bundle/SOURCE_COMMIT"
git -C vendor/bloodium rev-parse HEAD > "$bundle/SOURCE_BLOODIUM_COMMIT"
test "$(cat "$bundle/SOURCE_BLOODIUM_COMMIT")" = "$(git ls-tree HEAD vendor/bloodium | awk '{print $3}')"
cat > "$bundle/run-demo.sh" <<'RUN'
#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
exec "$root/bin/hemato-browser" --trusted-session-ui "$root/bin/hemato-session-renderer" --script < "$root/examples/interactive.html"
RUN
cat > "$bundle/run-embedded-demo.sh" <<'RUN'
#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
exec "$root/bin/hemato-browser" --embedded-local-ui "$root/bin/hemato-session-renderer" < "$root/examples/embedded-local.html"
RUN
chmod +x "$bundle/run-demo.sh" "$bundle/run-embedded-demo.sh"
archive=hemato-browser-linux-x86_64.tar.gz
tar -C "$work" -czf "$out/$archive" hemato-browser-linux-x86_64
(cd "$out" && sha256sum "$archive" > "$archive.sha256")
