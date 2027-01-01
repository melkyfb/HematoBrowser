# Independent engine repository implementation plan

> **For agentic workers:** Required: executing-plans; verify each gate.

**Goal:** Split Bloodium into a standalone repository and embed it in HematoBrowser with a pinned Git submodule.

**Architecture:** Preserve public ancestry from PR #21; remove host UI and installer sources from engine tip. Move engine packages and engine CLI/worker tests to the engine repository, and use explicit nested workspace members to integrate unchanged public package names.

**Tech Stack:** Blood 0.0.28, Git submodules, existing Linux/Windows CI, shell/PowerShell and Python test tooling.

**Spec:** docs/REPOSITORY_SPLIT.md

## Constraints
- No Chromium engine dependency or new language implementation.
- No changes to renderer security capabilities or public protocol.
- No existing tag or release modifications; no force pushes.
- Public engine history is retained, and the product main remains unchanged pending review.

## Steps
- [ ] Standalone: remove host-only sources, verify frozen lock, run Blood check/test and Linux engine package script with native integration suites.
- [ ] Publish new Bloodium repository, verify source ancestry and native CI.
- [ ] Host: replace engine sources with vendor/bloodium gitlink; validate all workspace member paths and no duplicate packages. Update checkout, integration scripts, README and artifact provenance.
- [ ] Run frozen-lock verification, Blood check/test, all Linux engine and GUI suites, and packaging with the pinned source. Existing Windows workflow validates native headless installers.
- [ ] Open a host PR against main, requiring PR #21 integration and both native CI jobs. Do not merge without user approval.
