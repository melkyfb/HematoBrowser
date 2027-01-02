# Native Favorites profile (Linux X11/XWayland)

The packaged Linux launcher enables a local favorites profile by default.
Only an explicit browser-owned **Save** or **Ctrl+D** action changes a
favorite. The menu, **List** or **Ctrl+Shift+B** opens the same bounded
picker; opening it or restoring the profile never requests a URL. Selecting
a row uses the existing validated acquisition path. Draft addresses,
pending destinations and unaccepted renderer suggestions cannot be saved.

The direct HTTPS laboratory remains process-local unless the command includes
`--persistent-bookmarks` after the absolute renderer and network paths.
Run the packaged launcher with `--session-only`, or pass
`--session-only-bookmarks` to the native browser, to disable profile reads
and writes for that invocation. The environment opt-out
`HEMATO_BOOKMARKS_SESSION_ONLY=1` also works with older managed BIN launchers.
Legacy managed BIN installations retain their original launcher when an
updated slot activates. A historical responsive three-argument launch enables
persistence only if the kernel-reported executable belongs to a valid
stamped active bundle, the launcher path agrees with that private managed
root, the no-follow marker is valid, and the bounded current state names
that exact slot (or a never-updated base). A spoofed environment alone,
unverified/mismatched slot, or unsafe path does not enable persistence.

The first successful explicit Save creates a new private
`$HOME/.hemato-browser-profile/` directory (mode 0700) and
`bookmarks-v1` record (mode 0600). Merely opening a browser does not create
the directory or file. There is no migration or reset of any existing
profile; invalid existing state is reported and not overwritten.
The versioned format permits at most eight unique canonical committed
favorites, each at most 2,048 bytes: the two registered local pages or
canonical HTTPS addresses. Query-bearing URLs are deliberately refused
in the persistent mode instead of storing possible query tokens; the
acquisition validator excludes URL credentials and strips fragments.
A path may still contain sensitive information: saved URLs are **plaintext
local data**, not encrypted storage or a secret detector. User-selected
URLs are not sent to a sync service. This stores no browsing history,
cookies, passwords, page bodies, titles, session data, or telemetry.

The Linux x86-64 native host walks the absolute HOME path one directory
descriptor at a time with no-follow and close-on-exec. It checks owner
and writable modes, including the final user-owned home and exact
private profile directory. A root-owned sticky ancestor such as /tmp
is supported. A symlink, unsafe owner or writable ancestor is refused.
Existing records are inspected via descriptor-relative no-follow statx
before opening and checked against the actual descriptor's mode, owner,
link count, inode, device and size. Special files, loose modes, hardlinks,
invalid UTF-8, duplicate/noncanonical records, oversized data and incorrect
format fail closed.

A nonblocking advisory lock on the private directory coordinates browser
instances. The host re-reads the persisted list under lock; if another
instance changed it, it refreshes the visible list and requires an explicit
retry rather than overwriting stale data. A Save writes a uniquely named
exclusive private temporary file, validates its length and identity,
fsyncs and closes it, renames it within the already-open directory,
then fsyncs the directory entry. Failed prepublication writes retain the
previous file. The UI reports a post-rename directory sync failure rather
than claiming crash durability. A crash may leave a private temporary
file; the browser never treats it as favorites or overwrites it on retry.
This is a local Linux filesystem and cooperating-process design, not a
defense against malicious code already running as the same OS user,
a privileged system administrator, unusual filesystems, or hostile mounts.

Native X11 tests use isolated temporary HOME directories and actual browser
entry points, including the current and historical packaged launcher,
real Save/picker/reopen/removal, no speculative acquisitions, query refusal,
nonblocking contention, stale list refresh and strict malformed/symlink/
hardlink/FIFO/mode/ancestor rejection with original bytes unchanged.
The Windows trusted-only preview does not implement this favorites profile.
