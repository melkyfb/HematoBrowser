#!/usr/bin/env python3
"""Write meaningful, bounded history for the exact local build commit.

Tagged distributions require complete history and a tag pointing to HEAD.
Local shallow builds can summarize genuine retained commit messages; this
helper never fetches, consults a release API or invents changes.
"""
import argparse
from pathlib import Path
import re
import subprocess

MAX_LINES = 3
MAX_CHARS = 180
MAX_MAIN_COMMITS = 24
VERSION = re.compile(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-alpha\.(0|[1-9][0-9]*))?")
PR_MERGE = re.compile(r"Merge pull request #([0-9]+) from .+")


def git(*args, optional=False):
    result = subprocess.run(
        ["git", *args], capture_output=True, encoding="utf-8", errors="replace"
    )
    if result.returncode:
        if optional:
            return None
        raise ValueError(result.stderr.strip() or "Git history unavailable")
    return result.stdout


def version(tag):
    match = VERSION.fullmatch(tag)
    if match is None:
        raise ValueError("Expected vMAJOR.MINOR.PATCH[-alpha.N]")
    major, minor, patch = (int(part) for part in match.groups()[:3])
    alpha = match[4]
    # Stable of the same base version follows all alpha tags.
    return major, minor, patch, alpha is None, int(alpha or 0)


def previous_release(current):
    """Nearest earlier alpha on the first-parent path, not a side-branch tag."""
    current_version = version(current) if current is not None else None
    candidates = []
    for tag in git("for-each-ref", "--format=%(refname:strip=2)", "refs/tags").splitlines():
        match = VERSION.fullmatch(tag)
        if match is None or match[4] is None:
            continue
        if current_version is None or version(tag) < current_version:
            candidates.append(tag)
    if not candidates:
        return None
    if current is not None:
        # Retagging exactly the same commit has no new commit subjects.
        same_commit = set(git("tag", "--points-at", "HEAD").splitlines())
        earlier = same_commit.intersection(candidates)
        if earlier:
            return max(earlier, key=version)
    matches = [f"--match={tag}" for tag in candidates]
    found = git("describe", "--tags", "--abbrev=0", "--first-parent",
                *matches, "HEAD^", optional=True)
    return found.strip() if found else None


def clean_subject(subject):
    return "".join(c if 32 <= ord(c) <= 126 else "?" for c in subject.strip())[:MAX_CHARS]


def included_subjects(commit, shallow):
    """Yield PR title, direct subject, or bounded side commits of a generic merge."""
    subject, body, parents = git("show", "-s", "--format=%s%x00%b%x00%P", commit).split("\x00")
    merge = PR_MERGE.fullmatch(subject)
    if merge:
        title = next((line.strip() for line in body.splitlines() if line.strip()), "")
        if title:
            yield f"PR #{merge[1]}: {title}"
            return
    parent_ids = parents.split()
    if len(parent_ids) > 1:
        # Exclude everything already included before this merge. Do not
        # report synthetic merge subjects or main-sync housekeeping.
        side = git("log", "--topo-order", "--no-merges", f"--max-count={MAX_LINES}",
                   "--format=%s", "-z", *parent_ids[1:], "--not", parent_ids[0],
                   optional=True)
        if side:
            yield from side.split("\x00")
    elif not merge and not (shallow and subject.startswith("Merge ")):
        yield subject


def build_changes(require_complete=False, release_tag=None):
    shallow = git("rev-parse", "--is-shallow-repository").strip() == "true"
    if require_complete and shallow:
        raise ValueError("Tagged release requires complete Git history")
    if release_tag is not None:
        version(release_tag)
        tagged = git("rev-parse", "--verify", f"refs/tags/{release_tag}^{{commit}}").strip()
        if tagged != git("rev-parse", "HEAD").strip():
            raise ValueError("Release tag does not name the build commit")
    previous = previous_release(release_tag)
    revision = f"refs/tags/{previous}..HEAD" if previous else "HEAD"
    commits = git("log", "--first-parent", f"--max-count={MAX_MAIN_COMMITS}",
                  "--format=%H", revision).splitlines()
    subjects = []
    for commit in commits:
        for subject in included_subjects(commit, shallow):
            line = clean_subject(subject)
            if line and line not in subjects:
                subjects.append(line)
            if len(subjects) == MAX_LINES:
                return subjects
    return subjects


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--require-complete-history", action="store_true")
    parser.add_argument("--release-tag")
    args = parser.parse_args()
    try:
        subjects = build_changes(args.require_complete_history, args.release_tag)
        with args.output.open("x", encoding="ascii", newline="\n") as output:
            for subject in subjects:
                output.write(subject + "\n")
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
