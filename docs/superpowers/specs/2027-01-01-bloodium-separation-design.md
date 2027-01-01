# ADR-003: Independent Bloodium and HematoBrowser repositories

**Accepted 2027-01-01.** Replaces the single-monorepo decision in ADR-001. Chromium's architecture is a reference, not an implementation dependency.

Bloodium owns the rendering and browser-platform packages, network/IPC/sandbox and extension platform, workers, headless CLI, engine fixtures/tests and independent distributions. HematoBrowser owns native browser chrome, host orchestration, user preferences/agent consent, GUI integration tests, installers and product releases. It embeds Bloodium at `vendor/bloodium` as a Git submodule pinned to an exact commit; HematoOS or other embedders may consume the same engine independently.

Alternatives: duplicated source/subtree makes independent engine updates harder to audit; an external package distribution would require a stabilized API and registry. A submodule gives reproducible source builds today without changing Blood APIs. Preserve original public Git ancestry; no rewriting main, production feature changes, relaxed capabilities or binary substitution. Current APIs remain experimental.

Migration gates: independent engine workspace compiles/tests and packages without browser UI; browser workspace consumes all engine packages from the pinned checkout while preserving package names, capabilities, locked dependencies and installed filenames. Linux GUI and Windows headless CI stay separate; pin the engine commit in browser artifacts, verify checksums, retain prior browser tags/releases. Engine updates require a new Bloodium PR and a subsequent reviewed submodule-pin PR in HematoBrowser.
