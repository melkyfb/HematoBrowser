# HematoBrowser

![HematoBrowser — Browse on your own terms.](docs/assets/readme-banner.svg)

[![Native Linux / Windows CI](https://github.com/melkyfb/HematoBrowser/actions/workflows/distributions.yml/badge.svg?branch=main)](https://github.com/melkyfb/HematoBrowser/actions/workflows/distributions.yml)

[Releases](https://github.com/melkyfb/HematoBrowser/releases) · [Bloodium engine](https://github.com/melkyfb/Bloodium) · [Browser-first gates](docs/BROWSER_FIRST.md)

HematoBrowser is an experimental browser built in Blood. **Bloodium** is its reusable web engine and, eventually, its standalone browser platform. [Bloodium](https://github.com/melkyfb/Bloodium) is an independent engine repository pinned at `vendor/bloodium` as a Git submodule. Neither embeds Chromium, Blink, V8 or WebKit. Chromium's architecture is a reference, while web standards and reproducible conformance suites define behavior.

**Status: pre-alpha laboratory software.** Trusted local fixtures and loopback HTTP are supported; an experimental headless HTTPS path now renders static public UTF-8 HTML with the pinned, unaudited Blood TLS 1.3 provider. Remote scripts are disabled. No production security or standards-conformance claim; do not enter credentials. Renderer children use preliminary Linux x86-64 seccomp and resource limits. The X11/XWayland laboratory supports bounded static public HTTPS pages with restricted same-origin resources, native navigation, keyboard shortcuts and up to four independent tabs. The legacy viewport is fixed at 800×600; an opt-in responsive mode supports bounded live reflow up to 1920×1200. Full CSS/JS conformance and general Internet navigation remain pending. A separately gated native Windows preview renders only a built-in trusted static fixture, with no navigation or Windows sandbox.

**Priority:** complete the five [browser-first acceptance gates](docs/BROWSER_FIRST.md) before resuming work on Chrome extensions.

## Bloodium browser preview

![Bloodium rendering melky.tech at 1600×900](docs/screenshots/melky-tech-responsive-desktop.png)

<details>
<summary>Narrow responsive viewport (480×800)</summary>

![Bloodium rendering melky.tech at 480×800](docs/screenshots/melky-tech-responsive-narrow.png)

</details>

Actual experimental HTTPS renderer frames from Pop!_OS, not mockups or
screenshots of another engine. These images show **post-alpha.7 development**,
not the binaries in the alpha.7 release. The engine remains written in Blood.

<details>
<summary>LendLoop case study: desktop and mobile</summary>

![Bloodium rendering the LendLoop case study at 1600×900](docs/screenshots/lendloop-desktop.png)

![Bloodium rendering the LendLoop case study at 480×800](docs/screenshots/lendloop-narrow.png)

</details>

<details>
<summary>Independent public site: IANA reserved domains, Bloodium vs Firefox</summary>

**Bloodium, 1600×900**

![Bloodium rendering IANA reserved domains](docs/screenshots/iana-reserved-domains.png)

**Firefox static reference, 1600×900**

![Firefox rendering the same bounded IANA resource bundle](docs/screenshots/iana-firefox-reference.png)

Both above use the same acquired HTML, CSS and font bundle; scripts and
out-of-bundle network resources are disabled for the comparison. Firefox
is an independent test reference, not part of the Bloodium runtime.
The captured IANA header boundary is now at y=87 (Firefox y=88), and
the table starts at y=477 (Firefox y=479). Table metrics, complex-script
glyphs and other standards remain incomplete.

![Bloodium rendering IANA at 480×800](docs/screenshots/iana-reserved-domains-narrow.png)

</details>

### W3C Web Standards: latest real-domain rendering

![Bloodium rendering W3C Web Standards at 1600×900](docs/screenshots/w3c-standards-desktop.png)

The engine now lays out the main hero and following section near the
independent static reference, draws the search and account SVG icons,
renders typographic dash characters using its portable fallback font,
and clips the account avatar and primary button to circular corners.
Japanese and Chinese labels now use real glyphs from the bounded portable
East Asian fallback subset. Advanced per-corner geometry, some navigation
spacing and complete SVG/HTML/CSS conformance remain missing.

<details>
<summary>W3C desktop and narrow comparisons with Firefox</summary>

**Bloodium, 480×800**

![Bloodium rendering the same W3C bundle at 480×800](docs/screenshots/w3c-standards-narrow.png)

**Firefox test reference, 1600×900 and 480×800**

![Firefox rendering the W3C bundle at 1600×900](docs/screenshots/w3c-firefox-reference.png)

![Firefox rendering the W3C bundle at 480×800](docs/screenshots/w3c-firefox-reference-narrow.png)

Both engines use the same static public HTML/CSS, font and SVG resource
bundle. The test harness serves localized, query-preserving asset URLs
over loopback and blocks out-of-bundle requests and scripts. Firefox is
a test-only reference; no Firefox or Chromium engine is embedded in
Bloodium. These captures are not a general compatibility claim.

</details>

### Implemented through alpha.7

- Measured letter spacing, bounded text balancing, improved font ascent/descent,
  final-font-size geometry and computed line-height inheritance.
- Author glyph masks at 64×96, nearest variable WOFF2 weight instances
  (400/550/700), static WOFF1/WOFF2 and original TrueType. Up to 32
  source-selected Latin extended, Greek and Cyrillic scalars supplement
  29 fixed punctuation candidates. Upright font sources are preferred on
  equal coverage. Raw TrueType is capped at 2 MiB each and 2.5 MiB total;
  compressed WOFF inputs/reconstruction remain capped at 512 KiB.
- Block auto margins and adjacent sibling margin collapse; mixed auto/fr grid
  tracks and bounded row spans; Flexbox basis, auto margins, cross-axis
  alignment, row-reverse and a bounded intrinsic minimum.
- Shared rectangular HTML table columns and row groups; literal pseudo-element
  strings, directional arrow fallback, leaf quarter-turn paint and inverse hit
  testing. CSS typed scalar multiplication/division, modern RGB and OKLCH
  (clipped sRGB, not perceptual gamut mapping), and missing-image alternatives.
- Inert external SVG decoding with bounded XML parsing, compound path
  scanline winding, smooth cubic/quadratic curves and rejection of active
  or external-reference constructs. No expanded SVG authority.
- Float-only row layout, formatting-context overflow containment, bounded
  single-word inline decorations and matching link hit targets.
- Horizontal LTR logical properties, relative visual position offsets,
  empty clipping that suppresses paint and hit-testing, and natural
  line-height from selected author font metrics.
- Portable fallback font assets now include 26 extra Unicode punctuation/
  symbol glyphs each, generated from the same pinned OFL font files.
  Original Latin-1 masks and advances are byte-identical.
- Static real-domain testing of melky.tech, its LendLoop case study,
  iana.org, example.com and W3C Web Standards. **270 Blood tests passed
  locally**, plus native renderer build and session, viewport, link and
  reference-bundle regressions. Six original IANA, portfolio and LendLoop
  desktop/mobile captures remained byte-identical in the last two steps.
  This does not imply general WPT, Test262, performance or security conformance.

### Development after alpha.7

- Uniform solid rounded borders and direct image masks; ordinary nested
  overflow clips at padding edges, with shared descendant hit testing
  and cumulative viewport bounds.
- Missing author glyphs fall back to the trusted bundled regular/bold
  face with matching advances and coverage in layout and paint. Explicit
  monospace and covered author glyphs retain their previous behavior.
- The W3C primary button and profile avatar now render rounded, and
  LendLoop arrows use genuine glyphs and advances. 275 tests passed
  locally, along with offline check, native renderer build and session,
  viewport and link integrations. General multi-face font resolution
  and complex-script shaping remain pending.

### East Asian author-font experiment

![Bloodium rendering a local synthetic Japanese and Chinese text sample with an author-supplied font](docs/screenshots/cjk-author-font-demo.png)

The engine now selects bounded BMP Han, kana, precomposed Hangul and
East Asian punctuation/form scalars from the document when an author
font supplies their actual glyphs. The 32 source-glyph ceiling remains
unchanged. The example uses a real, licensed Droid Sans Fallback font
subset supplied by the test page, not a system font or another engine.
A subsequent stage embeds a reproducible Apache-2.0 East Asian subset
(5,361 mapped scalars; GB2312/JIS X 0208 level 1 plus kana and forms).
Only selected glyphs are decoded into the portable sans atlases, preserving
existing author precedence, resource limits and sandbox boundaries.
277 Blood tests passed; W3C and IANA captures now display selected real
Chinese/Japanese labels. Four portfolio/LendLoop frames are byte-identical.
Korean fallback, remaining Han, complex shaping and bidi are still pending.

### Still required before a general-purpose browser

| Area | Remaining work |
| --- | --- |
| Rendering | Full HTML/CSS standards, mixed inline/float flow, table spans/borders, transform composition, full SVG/clip geometry and anti-aliasing, independent scroll containers and positioned overflow semantics, responsive images, multi-face fallback/shaping/bidi for Arabic/Indic/CJK, vertical writing and RTL, full paint/compositing and accessible semantics. |
| JavaScript and Wasm | Broad ECMAScript and DOM APIs, promises/modules, event loop, validated Wasm and standards suites; remote JavaScript stays disabled until isolation gates pass. |
| Navigation and state | Broader HTTP/PKI behavior, asynchronous rendering, origin-scoped storage/cookies, cache, downloads, persistent history/session, privacy and permission policy. |
| Security and platforms | Independent crypto/TLS review, robust site isolation and adversarial tests, network containment, native Windows GUI and sandbox, signed release/update chain. |
| Interface and performance | Modern polished native UI, accessible keyboard workflows, settings/history/bookmarks/downloads, high-DPI handling, reproducible startup/latency/frame/memory measurements. |
| Extensions | MV3 compatibility remains paused until the browser-first acceptance gates pass. |

See [rendering fidelity](docs/RENDERING_FIDELITY.md), [current status](docs/STATUS.md)
and the [browser-first gates](docs/BROWSER_FIRST.md).

## Pre-alpha distributions

The native distribution pipeline produces a Linux X11/XWayland laboratory
archive and a Windows x86-64 headless-only archive after their independent CI
checks pass. The installer pipeline adds Linux DEB/RPM/per-user BIN and Windows
headless MSI/offline EXE formats to subsequent verified releases. See [distribution instructions](docs/RELEASES.md). The separate Windows [trusted GUI preview ZIP](docs/WINDOWS_PREVIEW.md) is generated only after its native window regression passes. No package
is a production web browser; Windows has no general browsing GUI or renderer sandbox yet.
New managed per-user Linux BIN installs can explicitly opt in to authenticated
portable updates on the next launch, using validated GitHub build provenance,
private staging and rollback. Eligible package-managed Linux amd64 DEB installs
also offer **Update → Install DEB** when an eligible newer release and local
prerequisites are available. The native readiness check does not download or
install; the separate action authenticates the official package before an
explicit system administrator approval, reporting cancellation/denial and
verification/package-manager failure distinctly. This requires trusted system GitHub
CLI 2.102 or later and a graphical polkit agent; no automatic DEB activation,
APT enrollment or portable-style system rollback. RPM, older/unmanaged archives
and Windows remain manual/advisory. Historical releases without the exact
artifact's provenance are refused. See [update architecture](docs/UPDATES.md)
and [authenticated DEB updates](docs/DEB_UPDATES.md).

## Build and test

The verified compiler is Blood v0.0.28. The lock pins the first-party pure-Blood HTTP/TLS and Brotli packages to the v0.0.28 source commit and BLAKE3 hashes; the Linux preview links the system X11 client library.

```sh
git submodule update --init --recursive
mkdir -p build
blood pkg fetch # first checkout: retrieve dependencies already fixed in package.lock
blood pkg fetch --frozen # verify existing cache and provenance
blood check --offline
blood test --offline
mkdir -p build
blood build --offline app.headless.main -o build/hemato-headless
BIN="$PWD/build/hemato-headless" python3 vendor/bloodium/tests/integration.py
build/hemato-headless --dump-dom vendor/bloodium/examples/hello.html
# Experimental public static HTML only, no remote JS or credentials.
build/hemato-headless --dump-text https://example.com/
build/hemato-headless --no-js --screenshot /tmp/hemato.png vendor/bloodium/examples/hello.html
```

Always rebuild from source before testing: the initial repository included a historical executable. Python is only a fixture/test harness, not part of the browser implementation.

## Repository layout

| Path | Role |
| --- | --- |
| `vendor/bloodium/bloodium/` | Reusable engine facade, pure already-acquired HTML rendering API |
| `vendor/bloodium/engine/` | URL, DOM, HTML, CSS, JS subset, layout and paint |
| `vendor/bloodium/gfx/raster/` | Software RGBA raster and PNG encoding |
| `vendor/bloodium/net/http/` | Strict experimental loopback HTTP/1.1 client, separate from rendering |
| `vendor/bloodium/net/web/` | Bounded public HTTPS acquisition, static HTML only |
| `vendor/bloodium/app/headless/` | CLI and host resource acquisition/output |
| `vendor/bloodium/app/network/` | Bounded worker for explicitly registered loopback HTTP acquisition |
| `app/browser/` | Trusted X11/XWayland local navigation (Blood implementation; no HTML parser in the shell) |
| `vendor/bloodium/core/ipc/`, `vendor/bloodium/app/broker/`, `vendor/bloodium/app/renderer/` | Experimental one-shot subprocess protocol, trusted laboratory only |

See [repository architecture](docs/REPOSITORY_SPLIT.md), [technical specification v2 (historical monorepo)](docs/SPECIFICATION_V2.md) ([PDF](docs/Bloodium_HematoBrowser_Technical_Specification_v2.pdf)), [architecture](docs/BLOODIUM.md), and [current status](docs/STATUS.md). The [original specification v1](Blood_Browser_Especificacao_Tecnica_v1.pdf) is retained as historical context. All development and canonical technical documentation use English.

## Experimental process boundary

The new [IPC v1 protocol](docs/IPC_V1.md) launches a dedicated renderer for a trusted local HTML fixture. The renderer installs the preliminary [Linux seccomp sandbox](docs/SANDBOX_LINUX.md) before reading input; other platforms fail closed. See the protocol document for build and negative tests. It is not a complete browser safety boundary.


## Open the local GUI preview

On Linux x86-64 with an X11 or XWayland display and the system X11 development library installed:

```sh
mkdir -p build
blood build --offline --release app.renderer.main -o build/hemato-renderer
blood build --offline --release app.broker.main -o build/hemato-broker
blood build --offline --release app.browser.main -o build/hemato-browser
blood build --offline --release app.session_renderer.main -o build/hemato-session-renderer
build/hemato-browser --trusted-session-ui "$PWD/build/hemato-session-renderer" --script < vendor/bloodium/examples/interactive.html
```

Use Home/Demo, Back/Forward/Reload or type about:home / about:demo and press Enter. On Demo, click the button and use the mouse wheel; the count persists until reload or navigation. At the end of the demo use the internal Home link or try the blocked external link. Only these two addresses are allowed. The supplied fixture becomes about:demo; no arbitrary file or web access is enabled. The one-shot navigation mode --trusted-local-ui and direct preview --trusted-local-rgba remain available. The session mode accepts trusted fixtures up to 4,072 bytes; scripts require --script. See [session protocol](docs/SESSION_PROTOCOL.md). Only use trusted fixtures. The shared broker validates type, dimensions, size and request correlation before delivering pixels. The shell receives no HTML or renderer pointers. See [desktop preview](docs/DESKTOP_PREVIEW.md) for limits and tests.


## Trusted loopback HTTP laboratory

The default local GUI still has no arbitrary web URL navigation. An explicit operator-selected
IPv4 loopback origin can now be acquired by the separate network worker, via the
bounded broker, and then passed to the isolated renderer. Tests use synthetic
local servers; never use an arbitrary Internet page with this experimental mode.

```sh
blood build --offline --release app.network.main -o build/hemato-network
blood build --offline --release app.broker.main -o build/hemato-broker
# Replace the URL only with an authorized local server.
build/hemato-broker --trusted-loopback "$PWD/build/hemato-network" http://127.0.0.1:8000/index.html
```

See [network laboratory architecture and limits](docs/NETWORK_LAB.md).


## Experimental graphical HTTPS

```sh
build/hemato-browser --responsive-web-ui "$PWD/build/hemato-session-renderer" "$PWD/build/hemato-network"
# Fixed 800×600 compatibility mode: --experimental-web-ui
```

Type a public HTTPS URL (e.g. `https://example.com/`) or press Ctrl+L to select the current address (or the draft if editing). Click again to position the caret. Arrow keys and Home/End move it, Shift extends the selection, Ctrl+A selects everything, Delete/Backspace remove characters or the selection, Enter submits, and Escape restores the last committed address. Long addresses scroll within the field as the caret moves. Use Ctrl+T for a new tab, Ctrl+Tab to switch, Ctrl+W to close and Ctrl+R to reload. The separate network
worker supplies a bounded, verified final URL and HTML to the broker, and the
sandboxed renderer runs with scripts disabled. UTF-8 HTML is limited to 64 KiB; same-origin CSS, PNG/JPEG/WebP, restricted inert SVG and TrueType/WOFF resources have separate strict budgets and MIME/redirect checks. The four-tab laboratory reloads the selected document from its verified snapshot; responsive mode reflows the active document; full asynchronous renderer scheduling remains pending. Do not enter credentials or browse private data.

![Selected address in the native HematoBrowser chrome](docs/screenshots/address-editor.png)

Actual X11 chrome screenshot from the deterministic isolated GUI fixture (no live network). The highlighted selection and caret are browser-owned. Clipboard/paste, full Unicode input and mouse-drag selection are not implemented.

## Native bookmarks

In the experimental HTTPS window, Ctrl+D or the **Save** button toggles the currently displayed, committed page. **Saved** indicates membership in the favorites list. Ctrl+Shift+B or **List** opens up to eight favorites shared by all tabs. Use Up/Down and Enter, or click a row, to open a favorite through the same validated navigation path; Escape or a click outside dismisses the list. Draft addresses and pending destinations are never saved. The packaged Linux launcher saves explicit favorites in a private local profile, restored after restart; no persistent browsing history or sync is implemented. Direct laboratory launches are session-only unless opted in with `--persistent-bookmarks`. Use `run-browser.sh --session-only` (or `HEMATO_BOOKMARKS_SESSION_ONLY=1` for a legacy managed BIN launcher) to keep favorites in memory. Persistent saves refuse query-bearing addresses and unsafe or malformed profile state; saved URLs are plaintext local data. See [native Favorites profile](docs/BOOKMARKS_PROFILE.md) for exact limits, legacy launch support and safety behavior.

The native [main menu and About panel](docs/NATIVE_MENU.md) opens from the tab strip or Ctrl+Shift+M. The installed Linux title includes the validated active release version; About shows local build revisions and recent included changes without a network lookup. Favorites uses the bounded picker and the selected local profile mode; Downloads explicitly reports that download management is not implemented. The Windows trusted-only native preview also displays its adjacent release version in its title.

![Native About panel in the authenticated alpha.28 Linux portable build](docs/screenshots/about-alpha28-actual.png)

*Actual alpha.28 About panel after a verified private portable upgrade; the displayed source and engine revisions belong to that historical release.*

![Actual native favorites overlay](docs/screenshots/native-bookmarks.png)

![Actual native favorites restored after closing and restarting with an isolated local profile](docs/screenshots/persistent-bookmarks.png)

Actual X11 chrome from a deterministic isolated integration fixture, not a live website or mockup.

## Native tab history

In the experimental HTTPS window, Ctrl+H or **List → History** opens the active tab's existing committed history (up to 64 addresses, newest first). The cyan asterisk marks the current entry. Use Up/Down, Home/End, Enter or click a row to jump directly to a successful navigation entry; Escape dismisses. A successful jump preserves the Forward branch and a failed acquisition preserves the prior page and cursor. Opening history dismisses an unsubmitted address and cancels in-flight acquisition. The popup provides no additional tracking or persistent history: other tabs' entries are not collected or displayed.

![Actual native tab history picker](docs/screenshots/tab-history-picker.png)

Actual X11 chrome from a deterministic isolated integration fixture, without live network access.

## Pinned Bloodium rendering and embedding

The current standalone engine pin includes initial inter-word `text-align: justify` for horizontal left-to-right soft-wrapped text. Default final and explicit-break lines of justified text stay unstretched; inherited `text-align-last` now independently aligns or explicitly justifies them in horizontal left-to-right layout. Inherited CSS `word-spacing` now adjusts ASCII space advance for supported absolute and font-relative lengths, including signed lengths, without stretching glyph ink. Percentages and non-ASCII word separators are not yet supported. The current pin also distinguishes `white-space: break-spaces` from `pre`: preserved ASCII spaces can wrap, including leading, trailing and whitespace-only lines, with shared intrinsic measurement. The renderer also supports inherited display-only `text-transform: uppercase | lowercase | none` for simple Latin-1 case pairs, keeping the DOM source unchanged while measuring and painting the transformed strings. Locale-specific expansions, capitalize, general Unicode casing and full CSS Text conformance are not claimed. Combined CSS decoration keywords now render overline, underline and line-through together, preserving cascade resets. The simplified inherited decoration profile is unchanged; skip-ink, custom style/color/thickness and continuous whitespace painting remain unsupported. Explicitly sized decoded images now support the five basic CSS object-fit modes (fill, contain, cover, none and scale-down), plus bounded one/two-axis object-position keywords, lengths and percentages. Concrete image paint is clipped to the content box (including the existing uniform radius), without changing surrounding layout or resource acquisition. The native BLS2 PNG fixture checks 21 geometry samples; responsive srcset, full intrinsic sizing, complex positions and higher-quality resampling remain pending. The pin also resolves bounded fixed/percentage/fr/auto grid columns and percentage gaps against the content box, including concrete mixed-track and overflow cases. The native fixture verifies 31 color samples; the optional Firefox oracle is test-only. Bounded rectangular named template areas and single-name grid-area now support out-of-source-order placement, reserved positions, overlaps, empty cells and multi-row spans. The native named-area fixture checks 22 exact pixel samples; complex intrinsic sizing, named lines, mixed numeric overrides, definite row tracks and general CSS Grid conformance remain unsupported. In the explicitly trusted local script laboratory, document and element click listeners support bounded capture/target/bubble phases, once/passive, capture-keyed removal and deduplication, propagation stops and stable dispatch paths. Three observable paint states are compared against an optional isolated Firefox reference; full DOM/ECMAScript conformance and remote JavaScript remain unsupported. The trusted classic-script mode now emits bounded initial loading, interactive and complete readiness transitions, readystatechange, DOMContentLoaded, Window load and initial pageshow after the script list, with Window listeners and no replay for late or content-realm listeners. Native headless/session and optional isolated Firefox fixtures compare six initial/post-click pixels, including the script-disabled path; this is not streaming, asynchronous resource loading, unload or BFCache. The same trusted-local page VM now supports bounded FIFO microtask checkpoints and cancellable one-shot timers on an explicitly advanced virtual clock. Native headless/session pumps only already-due tasks after lifecycle or native click without accepted navigation, preserving default link selection before timer work. Six fixture pixels match optional isolated Firefox; no wall-clock timer delivery, intervals, Promise reactions, animation frames, full event loop or public JavaScript is enabled. Trusted-local checkboxes/radios maintain distinct live/default checkedness, dirty and indeterminate state, bounded same-root/named radio groups, cancelable click pre-activation and bubbling input/change. The native coordinates and optional isolated Firefox match 18 exact interior pixels; public activation, keyboard/text entry, label forwarding, full forms/submission and credentials/network authority remain disabled or unsupported.

Bloodium also exposes cooperative candidate loading for trusted-local embedded documents (begin, poll, cancel and close). The packaged engine integration suite exercises this API, including cancellation, timeout, malformed replies and independent committed sessions. HematoBrowser's native BEF preview now schedules cooperative trusted-fixture replacements in the X11 event loop. The pinned engine additionally supports cooperative click, absolute scroll and resize dispatch through begin/poll/cancel. HematoBrowser uses that API for native trusted-local input before and during a candidate load. The pinned engine also allows same-view input and replacement candidate operations to interleave, with a one-shot stale-input completion if the candidate wins. HematoBrowser now schedules both independently owned renderer transports in its native BEF X11 loop. Initial startup remains synchronously validated. The pinned engine additionally exposes a [bounded cooperative view fleet](https://github.com/melkyfb/Bloodium/blob/b929fbdc510ba2f394ab013efadf28017995fdb6/docs/BEF_FLEET.md) with fair polling across up to 16 trusted local views; the packaged standalone fleet regression checks routing, isolation and cleanup. The original native BEF window still uses one session directly; a separate bounded native Fleet preview now opens up to four independently owned views. The pin also exposes [explicit view suspension and cooperative resume](https://github.com/melkyfb/Bloodium/blob/b929fbdc510ba2f394ab013efadf28017995fdb6/docs/BEF_SUSPEND.md), which reaps workers and restores validated viewport/scroll geometry from a host-supplied trusted fixture. Standalone native regressions verify this API; the native host supports explicit background-tab sleep and selection-driven restoration, not automatic sleep. The pinned engine also exposes a [metadata-only view and fleet snapshot API](https://github.com/melkyfb/Bloodium/blob/b929fbdc510ba2f394ab013efadf28017995fdb6/docs/BEF_VIEW_SNAPSHOT.md) providing coherent bounded inventory of validated frame metadata, operation stages, owned worker counts and input readiness. It does not poll or expose pixels, DOM, credentials or handles; the native four-slot trusted-local host uses metadata observations and owned worker counts for its explicit lifecycle and budget UI. The Linux release gate runs its native inventory regression. The pinned engine also exposes [explicit per-call worker-budget admission](https://github.com/melkyfb/Bloodium/blob/b929fbdc510ba2f394ab013efadf28017995fdb6/docs/BEF_WORKER_BUDGET.md), preserving views and generations on denial and never automatically evicting. The native gate exercises typed zero/full/invalid budget outcomes, cancellation, parking and restoration. The four-slot host enforces a default four-handle ceiling (optional 1–8), without automatic eviction; this is not a global memory or PID limit. The pinned engine exposes optional [exact-token guarded replacement and parked resume](https://github.com/melkyfb/Bloodium/blob/b929fbdc510ba2f394ab013efadf28017995fdb6/docs/BEF_GUARDED_LOAD.md), rejecting stale or cross-view actions before admission and worker creation. The four-slot host uses exact guarded reload/resume starts. The engine also exposes optional [observation-guarded suspension and close](https://github.com/melkyfb/Bloodium/blob/b929fbdc510ba2f394ab013efadf28017995fdb6/docs/BEF_GUARDED_DISPOSAL.md): exact current metadata comparisons refuse stale, busy and cross-view disposal without mutation; the native gate verifies isolated retirement and PID reaping. The four-slot host uses guarded explicit suspension and quiescent close; busy close remains explicit cancellation of the selected identity. The engine also exposes optional [typed local navigation notices](https://github.com/melkyfb/Bloodium/blob/b929fbdc510ba2f394ab013efadf28017995fdb6/docs/BEF_NAVIGATION_NOTICE.md) for exact quiescent frames, reporting Home, Demo or Blocked without exposing arbitrary URLs; the single trusted-local host reports them only, and the four-slot fleet permits explicit guarded Ctrl+Enter follow of registered Home/Demo only, never arbitrary destinations. The engine also accepts optional [trusted static in-memory resource bundles](https://github.com/melkyfb/Bloodium/blob/b929fbdc510ba2f394ab013efadf28017995fdb6/docs/BEF_LOCAL_BUNDLES.md): bounded HTML, CSS, images and fonts using literal relative resource keys, validation before spawn, cooperative load/resume and explicit fleet worker admission. No arbitrary path, URI resolution, fetch, file access or scripting is enabled. The native host does not yet supply these bundle APIs. Optional [transactional initial viewport/scroll targets](https://github.com/melkyfb/Bloodium/blob/b929fbdc510ba2f394ab013efadf28017995fdb6/docs/BEF_TARGET_VIEWPORT.md) privately configure candidate geometry and clamp scroll before publishing the final validated frame. Failed/cancelled candidates preserve the old frame or parked state; existing suspend/resume reuses the mechanism. The native four-slot fleet adopts the target-load API for new views, reloads, and explicit Home/Demo replacement; the single-view host retains its separate interactive reload behavior. No display-refresh or wall-clock latency guarantee is claimed. Optional [committed frame region capture](https://github.com/melkyfb/Bloodium/blob/b929fbdc510ba2f394ab013efadf28017995fdb6/docs/BEF_REGION_CAPTURE.md) validates exact quiescent view token and geometry before a bounded 512x512 RGBA8 copy from host-supplied frame bytes. Stale, pending, malformed or out-of-bounds requests fail closed; no worker IPC, encoding, persistence, OS screenshot or content authentication. The native host does not yet adopt region capture. Dynamic general-purpose browser tabs and asynchronous public-browser renderer scheduling remain pending.

## Native BEF host preview

HematoBrowser is the first application consumer of the pinned, independent [Bloodium Embedded Framework](https://github.com/melkyfb/Bloodium/blob/b929fbdc510ba2f394ab013efadf28017995fdb6/docs/EMBEDDED_FRAMEWORK.md). Open the trusted local fixture in an embedded X11 window, without the address bar or browser navigation:

```sh
build/hemato-browser --embedded-local-ui "$PWD/build/hemato-session-renderer" < examples/embedded-local.html
# From the extracted Linux distribution:
./run-embedded-demo.sh
```

![Actual native BEF preview of the bundled local fixture](docs/screenshots/bef-embedded-preview.png)

This screenshot is captured from the actual X11 preview running the bundled local fixture, not a mock.

Resize, click a link and scroll. Native input is cooperatively polled; the last accepted surface stays visible during a pending reply. One positional click is accepted at a time, and busy clicks are deliberately dropped rather than replayed. Resize coalesces to the latest viewport; wheel intents coalesce to a bounded absolute offset and re-clamp after resize. **Escape** during pending input (with no replacement pending) retires the uncertain renderer, retaining old pixels; **Ctrl+R** explicitly recovers it. **Ctrl+R** starts a cooperative reload of the exact original trusted stdin HTML even while one old input is pending. While replacement is pending, the original document can still process cooperative input. **Escape** cancels only the candidate; **Shift+Escape** cancels only the pending old-document input, retaining the candidate. If the candidate wins, the host consumes the one-shot stale-input completion and discards queued old-generation wheel intents before accepting input on the new frame. The window title reports loading, failure or cancellation; a valid replacement commits a fresh frame and resets document state. Duplicate reloads are ignored while a candidate is pending. Closing the window reaps both active and pending renderers. The host allocates its single view through a linear BEF issuer and uses BEF's view-scoped correlated frame token, never opens link destinations, and retains the last verified frame if a renderer fails. Closing the window consumes its session. The Linux archive also includes the independent CLI example `bin/hemato-embed-demo`. This is a static trusted-local experiment, not a CEF-compatible ABI or general web embedder. Existing local interactive and experimental static HTTPS browser modes remain separate; no Windows GUI, credential input, remote resources or scripts in BEF.

### Native BEF fleet preview (up to four trusted local tabs)

```sh
build/hemato-browser --embedded-local-tabs "$PWD/build/hemato-session-renderer" < examples/embedded-local.html
# From the extracted Linux release:
./bin/hemato-browser --embedded-local-tabs "$PWD/bin/hemato-session-renderer" < examples/embedded-local.html
```

![Actual native trusted-local fleet with four allocated slots and a sleeping background view](docs/screenshots/bef-fleet-dynamic.png)

The preview starts with two independently owned renderer views of the same supplied trusted HTML. **Ctrl+T** or the visible **+** opens a fresh view in the first vacant slot (maximum four allocated slots, including sleeping ones). Click a tab header, use **Ctrl+Tab / Ctrl+Shift+Tab** to cycle occupied slots, or **Ctrl+1–4** to select a numbered slot. **Ctrl+W** closes the selected view; the small **x** on a header closes that specific view, even while hidden. Vacant numbered slots may be reopened; each gets a new engine identity and fresh document state, never the state of the closed renderer. The tab strip compacts extra slots at narrower widths; keyboard controls remain available if the window clips chrome.

Each tab keeps its own validated surface and scroll offset. New tabs, reloads and registered Home/Demo replacements privately configure the current bounded client viewport (excluding native chrome) before publishing pixels. If the window size changes while such a candidate is pending, the host coalesces observed configure events, cancels only that candidate, and retries the already selected source at the latest target under the same worker budget. Prior validated pixels remain visible, clipped to the window when needed; non-covered new area uses native background. Escape cancels the selected retry. Parked views retain their exact saved viewport/scroll restore, and subsequently reflow when selected. The host checks the current scoped token, state, disposition and idle stages synchronously immediately before target admission, without yielding the exclusively owned fleet; this is not a new atomic engine guard API or latency guarantee. **Ctrl+R** reloads the selected view when idle; **Escape** cancels only its pending load or input. A bounded cooperative fleet polls hidden and visible views, so a stalled input in one does not block peers; hidden completion cannot replace selected pixels or reach a reused slot. The preview drops positional clicks or wheel actions during a pending operation and does not interleave reload/input within one tab (the original single-view mode continues to support both).

The **Sleep tab N** button (or **Ctrl+Shift+S**) targets the next occupied, inactive slot in tab order. It suspends the named target only if idle and validated, never silently skips a busy tab or discards the active one. The renderer is reaped, not merely hidden; its last verified pixmap is presentation-only. A purple numbered **Sleeping** header remains in its slot. Select it (or Ctrl+R when selected) to restore the original trusted HTML with a fresh generation, saved viewport and clamped scroll. Escape cancels a selected restoration; failure retains the sleeping snapshot. Closing the last view or the window consumes all workers.

The fleet enforces an explicit default **four owned-renderer worker budget** (not a memory limit). Start with an optional final integer `1`–`8` to choose a different ceiling, for example `./bin/hemato-browser --embedded-local-tabs "$PWD/bin/hemato-session-renderer" 2 < examples/embedded-local.html`. New tabs, replacements and restores each need one additional renderer handle. When the budget is full, the attempted tab is amber **Budget full**, the title explains how to sleep or close another tab and retry with **Ctrl+R**, and the live worker meter reflects actual engine-owned handles. The previous committed frame remains usable on denied replacement; historical parked pixels are inert. There is no automatic queue or eviction. Idle reload, resume, suspend and close use exact BEF frame/observation guards; explicit close of a busy tab deliberately cancels only that identity.

![Actual native four-worker fleet with a refused replacement and retained committed page](docs/screenshots/bef-worker-budget.png)

The single-view native host reports typed **Home**, **Demo** or **Blocked** navigation notices in its title; it never follows them. In the fleet, a validated click can show **Home intent** or **Demo intent** in the tab header and selected window title, without opening anything. **Ctrl+Enter** explicitly follows the exact selected current-frame suggestion: Home is the original trusted stdin HTML; Demo is a fixed static host-owned document. Blocked links do nothing, and stale, busy, parked or hidden peer notices cannot acquire navigation authority. The replacement uses the same worker ceiling and exact frame guard. If denied for budget, free a worker then retry with Ctrl+Enter. Reload and manual park/restore preserve the selected tab's committed Home/Demo source and geometry; cancellation or failed replacement does not select the new source. No arbitrary URL, filesystem lookup, remote script or automatic follow is supported.

![Actual native fleet displaying a typed local Demo suggestion without following it](docs/screenshots/bef-local-navigation-intent.png)

![Actual new native fleet tab at a bounded narrow viewport, with the responsive media rule applied](docs/screenshots/bef-native-target-viewport.png)

This is a Linux X11 trusted-local laboratory, not public-web product tabs, arbitrary URL or file navigation, remote scripts, credentials, persistent sessions, automatic tab eviction or Windows fleet UI.


## Chrome extension compatibility foundation

Manifest V3 compatibility is a future target; development is paused until the browser-first gates pass. The current Blood-only
laboratory inspects manifests and requested permissions, evaluates conservative
URL patterns and simulated explicit origin grants, and demonstrates a
sandboxed isolated one-shot content script changing a DOM snapshot. The trusted in-memory registry also models local package identity, explicit
origin/API consent, revocable document tickets, and isolated transactional JSON
storage. A trusted disposable profile lab persists synthetic package settings
across processes using validated snapshots and durable atomic replacement. It
also experiments with native `chrome.runtime.getManifest()` and callback-based
`chrome.storage.local.get/set/remove/clear` in a separate, permission-checked synthetic realm.
No real extension install, production profile management, background
workers, or store compatibility.
See [MV3 architecture, tests, and roadmap](docs/EXTENSIONS_MV3.md).
