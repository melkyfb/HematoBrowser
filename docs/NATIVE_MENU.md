# Native main menu and build information

The installed Linux X11/XWayland public HTTPS laboratory has a three-line
menu at the right of the tab strip. Click it or press Ctrl+Shift+M; Up/Down
and Enter select a command, Escape dismisses. Menu input does not reach the
rendered page. Clicking outside dismisses without forwarding that click.

- **Downloads** explicitly reports that download management is not implemented.
  It does not create a file, open the network, or imply persisted downloads.
- **Favorites** opens the existing bounded picker using the configured [local profile mode](BOOKMARKS_PROFILE.md). Ctrl+D saves
  the currently displayed page; the existing keyboard and mouse picker
  controls remain available.
- **About HematoBrowser** displays the locally installed version, source
  revision, Bloodium revision, and up to three meaningful included change
  subjects. These are build metadata, not a remote changelog query or a
  claim that the installed version is the newest available release.
  The existing separate Update control remains explicit.

When launched via the packaged `run-browser.sh`, the title appends the
validated release tag of the selected installation. Metadata is read only
from that selected complete local version, including after managed BIN
activation or rollback. The tagged Linux package builder checks out complete
Git history and verifies that the release tag names the build commit. It
selects at most three newest meaningful subjects on the first-parent path
since the nearest earlier reachable alpha tag (excluding tags on side
branches). GitHub merge commits use their included PR titles; generic merges
fall back to included non-merge side subjects. Direct commits use their
original subject. Entries are sanitized to at most 180 printable ASCII
characters; old changes are never added merely to fill unused rows.
An identical-commit retag has no new subjects. Local non-tag shallow builds
may use the genuine retained PR title; official tagged builds reject shallow
history. The archive, DEB, RPM and BIN preserve the same metadata file.
A source/development binary launched
directly without metadata is unversioned; About marks unavailable fields.
No page controls this metadata. The parser shares the existing updater's
bounded MSI-compatible SemVer policy; moving it into a capability-free
package does not change update selection.

The Windows static native preview reads its adjacent bounded
`INSTALLER_VERSION` stamp using its executable's real Unicode path and
appends a validated tag to the native HWND title. It remains a trusted
built-in static fixture: it does not offer the public-web menu, downloads,
favorites, or remote navigation. Missing/malformed stamps are not guessed.

The native X11 regression covers exact title, mouse/keyboard menu, inert
About and Downloads states and Favorites delegation. The hosted Windows
regression checks the exact versioned HWND title alongside raster painting,
resize and close. These features do not relax existing pre-alpha
restrictions, and are not an independent authentication of a local file.


### Cross-release Linux activation

The native browser snapshots the installed version, source and engine stamps,
and three release-change lines at startup from exact sibling files beside the
kernel-reported running executable (not the launcher location, working
directory, or renderer). Reads are bounded, regular-file-only and reject
symbolic links at the companion file. An invalid installed slot does not
inherit unrelated launcher metadata. Development launches outside a stamped
bundle retain the existing bounded environment-based preview. This also
supports the already-distributed alpha.22 launcher, which exports only the
installed version, after it activates a newer authenticated payload. Local
metadata is informational; publisher authentication remains the updater's
separate provenance gate.
