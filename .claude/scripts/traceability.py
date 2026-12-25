#!/usr/bin/env python3
"""traceability.py: does every acceptance criterion have a test case, and every automated test
case a test?

Called by .claude/scripts/quality-gate.sh (the `traceability` check, TRACEABILITY_CHECK in
hooks.env); `/qa` runs it with --spec-only before handing a test spec over. On its own:

  python3 .claude/scripts/traceability.py --unit <dir> [--unit <dir>]...
      [--test-glob <glob>]... [--source-glob <glob>]... [--spec-only] [--mode warn|fail]
      [--base <sha>]

  --unit       a folder holding user-stories.md and test-specs.md (.ai/features/<slug>, or a
               sub-feature's folder in an epic)
  --test-glob  what a test file's path looks like, one per TEST_FILE_PATTERNS entry. The files
               searched are the repo's tracked and untracked ones, .ai/ and .claude/ left out,
               and files over 5 MB. None given: the test files are not checked, and the output
               says so.
  --source-glob  one per SOURCE_GLOBS entry: when given, a test file must match one of these
               too, as in the gate (a note named notes.test.md is then not a test)
  --spec-only  check the two documents against each other only (before any test exists)
  --mode       fail (default): a gap exits 1. warn: gaps are listed, the exit status stays 0.
  --base       a commit: a spec file that differs now from its copy there is listed (from its
               first commit since, when it is newer than that commit)

What it reads:
  user-stories.md   a heading with US-<n> per story; each criterion a list item that starts
                    with its id, AC-<n>.<m> (criterion m of story n)
  test-specs.md     a `Test ID prefix:` line (2 to 10 of A-Z 0-9, a letter first, used by no
                    other test spec under .ai/features/); a table under a `Coverage matrix`
                    heading with one row per criterion, naming its test cases or
                    `none`, a dash and the reason; test case tables whose first cell is the id,
                    <PREFIX>-TC-<3+ digits>, with a Level column: unit, integration, component
                    (automated: some test file must hold the id as a whole token), e2e or
                    manual (proven by runtime verification, not looked for here)

A gap: a missing file; no numbered criteria; a criterion defined twice or under no story, or
only mentioned (in a paragraph, a table or a heading) and never written as a list item; no
prefix, or one another spec uses; a criterion with no matrix row, an empty one, or `none` with
no reason (an unfilled [placeholder] is none); a matrix row for a criterion the stories do not define; a test case the matrix names
that no table defines, one defined twice, one with no Level or an unknown one, one that does
not start with the prefix; an automated test case no test file names.

Listed, never a gap: `accepted:` (a `none` row and its reason), `orphan:` (an id with this
prefix in a test file that the spec does not define), `changed since base:`, and
`not committed:` (a spec file git has never held, so an edit to it cannot be seen).

It proves the links exist, not that a test checks what its case expects: that is the reviewer's.
Standard library only. Exit status: 0 = no gap, or --mode warn; 1 = a gap; 2 = usage error.
"""
import argparse
import fnmatch
import glob
import os
import re
import subprocess
import sys

AUTOMATED = ("unit", "integration", "component")
LEVELS = AUTOMATED + ("e2e", "manual")
STORIES_FILE = "user-stories.md"
SPEC_FILE = "test-specs.md"
MAX_TEST_FILE_BYTES = 5 * 1024 * 1024

TC = r"[A-Z][A-Z0-9]{1,9}-TC-[0-9]{3,}"
AC = r"AC-[0-9]+\.[0-9]+"
TC_TOKEN = re.compile(r"(?<![A-Za-z0-9])(" + TC + r")(?![A-Za-z0-9])")
TC_CELL = re.compile(TC + r"\Z")
AC_CELL = re.compile(AC + r"\Z")
AC_TOKEN = re.compile(r"(?<![A-Za-z0-9])(" + AC + r")(?![A-Za-z0-9])")
AC_DEFINED = re.compile(r"\s*(?:[-*+]|[0-9]+[.)])\s+(?:\[[ xX]\]\s+)?[*_`~]*(" + AC + r")(?![A-Za-z0-9])")
STORY_HEADING = re.compile(r"\s{0,3}#{1,6}\s.*?(?<![A-Za-z0-9])US-([0-9]+)(?![A-Za-z0-9])")
HEADING = re.compile(r"\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*\Z")
HEADING_NUMBER = re.compile(r"[0-9]+(?:\.[0-9]+)*[.)]?\s+")
LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
NONE_ROW = re.compile(r"none(?![A-Za-z0-9])\s*(?:[\u2014\u2013:-]+\s*(.*))?\Z", re.I | re.S)
PREFIX_LINE = re.compile(r"(?i:test id prefix)[\s*_`:]*([A-Za-z0-9_-]*)")
PREFIX_OK = re.compile(r"[A-Z][A-Z0-9]{1,9}\Z")
SEPARATOR_CELL = re.compile(r":?-+:?\Z")
PLACEHOLDER = re.compile(r"(\[[^\]]*\])?\Z")
FENCE = re.compile(r"\s*(```|~~~)")
CELL_SPLIT = re.compile(r"(?<!\\)\|")


def read_text(path):
    """The file's text with \\n line ends, or None when it cannot be read."""
    try:
        with open(path, encoding="utf-8-sig", errors="replace", newline=None) as fh:
            return fh.read()
    except OSError:
        return None


def clean(cell):
    """A cell's text without emphasis marks or link syntax."""
    return LINK.sub(r"\1", cell.strip()).strip().strip("*_`~").strip()


def prose_lines(text):
    """Lines outside fenced code blocks."""
    fenced = False
    for line in text.split("\n"):
        if FENCE.match(line):
            fenced = not fenced
            continue
        if not fenced:
            yield line


def ac_key(ac):
    n, m = ac[3:].split(".")
    return (int(n), int(m))


def parse_stories(text):
    """(story numbers, {criterion id: times defined}, every criterion id the text holds)"""
    stories, criteria, mentioned = set(), {}, set()
    for line in prose_lines(text):
        mentioned.update(AC_TOKEN.findall(line))
        m = STORY_HEADING.match(line)
        if m:
            stories.add(int(m.group(1)))
            continue
        m = AC_DEFINED.match(line)
        if m:
            criteria[m.group(1)] = criteria.get(m.group(1), 0) + 1
    return stories, criteria, mentioned


def spec_prefix(text):
    """The declared prefix; "" when the line is there with no usable value; None without the line."""
    for line in prose_lines(text):
        m = PREFIX_LINE.search(line)
        if m:
            return m.group(1) if PREFIX_OK.match(m.group(1)) else ""
    return None


def parse_spec(text):
    """(matrix, cases): matrix {criterion: {"cases": [...], "reason": str or None, "none": bool}},
    cases [(id, level or None)] in the order written."""
    matrix, cases = {}, []
    matrix_depth = 0  # the `Coverage matrix` heading's level while under it, else 0
    in_table = False
    level_at = None
    for line in prose_lines(text):
        m = HEADING.match(line)
        if m:
            depth = len(m.group(1))
            title = HEADING_NUMBER.sub("", clean(m.group(2)), count=1).lower()
            if title.startswith("coverage matrix"):
                matrix_depth = depth
            elif matrix_depth and depth <= matrix_depth:  # a deeper sub-heading stays inside it
                matrix_depth = 0
            in_table = False
            continue
        in_matrix = matrix_depth > 0
        if not line.strip().startswith("|"):
            in_table = False
            continue
        cells = CELL_SPLIT.split(line.strip())[1:]
        if cells and not cells[-1].strip():
            cells.pop()
        if not cells:
            continue
        if not in_table:  # a table's first row is its header
            in_table = True
            level_at = None
            for i, cell in enumerate(cells):
                if clean(cell).lower() == "level":
                    level_at = i
        if all(SEPARATOR_CELL.match(c.strip()) for c in cells):
            continue
        first = clean(cells[0])
        if in_matrix:
            if not AC_CELL.match(first):
                continue
            row = matrix.setdefault(first, {"cases": [], "reason": None, "none": False})
            rest = clean(cells[1]) if len(cells) > 1 else ""
            named = TC_TOKEN.findall(rest)
            if named:
                row["cases"].extend(c for c in named if c not in row["cases"])
            elif rest.lower().startswith("none"):
                row["none"] = True
                m = NONE_ROW.match(rest)  # `none`, a dash or a colon, then the reason
                reason = (m.group(1) or "").strip() if m else ""
                # the template's own "[the tester's reason ...]" left unfilled is not a reason
                row["reason"] = None if PLACEHOLDER.match(reason) else reason
        elif TC_CELL.match(first):
            level = None
            if level_at is not None and level_at < len(cells):
                level = clean(cells[level_at]).lower() or None
            cases.append((first, level))
    return matrix, cases


def run_git(root, *args):
    return subprocess.run(["git", "-c", "core.quotePath=false"] + list(args), cwd=root,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)


def repo_root():
    try:
        p = run_git(None, "rev-parse", "--show-toplevel")
    except OSError:
        return None
    if p.returncode != 0:
        return None
    return os.path.realpath(p.stdout.decode("utf-8", "replace").strip())


def rel_path(root, path):
    """<path> from the repo root, with forward slashes; None outside it (or with no repo)."""
    if not root:
        return None
    try:
        rel = os.path.relpath(os.path.realpath(path), root)
    except ValueError:  # another drive
        return None
    if rel == os.pardir or rel.startswith(os.pardir + os.sep):
        return None
    return rel.replace(os.sep, "/")


def ids_in_test_files(root, globs, source_globs):
    """Every test case id that a test file holds as a whole token."""
    p = run_git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if p.returncode != 0:
        return None
    found = set()
    for name in p.stdout.decode("utf-8", "replace").split("\0"):
        if not name or name.startswith((".ai/", ".claude/")):
            continue  # the harness's own files hold the ids too: they are not tests
        if not any(fnmatch.fnmatchcase(name, g) for g in globs):
            continue
        if source_globs and not any(fnmatch.fnmatchcase(name, g) for g in source_globs):
            continue
        path = os.path.join(root, name)
        try:
            if os.path.getsize(path) > MAX_TEST_FILE_BYTES:
                continue
        except OSError:
            continue
        text = read_text(path)
        if text:
            found.update(TC_TOKEN.findall(text))
    return found


def other_prefixes(root, spec_path):
    """{prefix: path} for every other test spec under .ai/features/."""
    taken = {}
    if not root:
        return taken
    here = os.path.normcase(os.path.realpath(spec_path))
    pattern = os.path.join(glob.escape(root), ".ai", "features", "**", SPEC_FILE)
    for path in sorted(glob.glob(pattern, recursive=True)):
        if os.path.normcase(os.path.realpath(path)) == here:
            continue
        text = read_text(path)
        prefix = spec_prefix(text) if text is not None else None
        if prefix:
            taken.setdefault(prefix, rel_path(root, path) or path)
    return taken


def changed_since(root, base, unit_rel):
    """(changed, uncommitted): spec files that differ from the base's copy, or, for one first
    committed after the base, from that first commit; and those git has never held."""
    changed, uncommitted = [], []
    for name in (STORIES_FILE, SPEC_FILE):
        rel = unit_rel + "/" + name
        if not os.path.isfile(os.path.join(root, rel)):
            continue
        since = base
        if run_git(root, "cat-file", "-e", "%s:%s" % (base, rel)).returncode != 0:
            p = run_git(root, "log", "--diff-filter=A", "--format=%H", "%s..HEAD" % base, "--", rel)
            added = p.stdout.decode("utf-8", "replace").split()
            if p.returncode != 0 or not added:
                uncommitted.append(name)
                continue
            since = added[-1]  # the oldest: where the file first appeared
        if run_git(root, "diff", "--no-ext-diff", "--quiet", since, "--", rel).returncode == 1:
            changed.append(name if since == base else "%s (since %s added it)" % (name, since[:10]))
    return changed, uncommitted


def check_unit(unit, root, test_ids, why_no_tests, base):
    """(gaps, notes, counts): what is wrong, what is only worth knowing, and the totals."""
    gaps, notes = [], []
    stories_text = read_text(os.path.join(unit, STORIES_FILE))
    spec_text = read_text(os.path.join(unit, SPEC_FILE))
    if stories_text is None:
        gaps.append("%s is missing" % STORIES_FILE)
    if spec_text is None:
        gaps.append("%s is missing" % SPEC_FILE)
    if gaps:
        return gaps, notes, None

    stories, defined, mentioned = parse_stories(stories_text)
    if not defined:
        gaps.append("%s has no numbered criteria (list items that start with AC-<n>.<m>)" % STORIES_FILE)
        return gaps, notes, None
    criteria = sorted(defined, key=ac_key)
    for ac in criteria:
        if defined[ac] > 1:
            gaps.append("%s is defined %d times in %s" % (ac, defined[ac], STORIES_FILE))
    for ac in sorted(mentioned - set(defined), key=ac_key):
        gaps.append("%s is in %s but not as a list item that starts with its id" % (ac, STORIES_FILE))
    if not stories:
        gaps.append("%s has no story heading with a US-<n> id" % STORIES_FILE)
    else:
        for ac in criteria:
            if ac_key(ac)[0] not in stories:
                gaps.append("%s belongs to no story: there is no US-%d heading" % (ac, ac_key(ac)[0]))

    prefix = spec_prefix(spec_text)
    if prefix is None:
        gaps.append("%s has no `Test ID prefix:` line" % SPEC_FILE)
    elif not prefix:
        gaps.append("the Test ID prefix must be 2 to 10 characters, A-Z and 0-9, starting with a letter")
        prefix = None
    else:
        clash = other_prefixes(root, os.path.join(unit, SPEC_FILE)).get(prefix)
        if clash:
            gaps.append("the Test ID prefix %s is also used by %s" % (prefix, clash))

    matrix, cases = parse_spec(spec_text)
    for ac in criteria:
        row = matrix.get(ac)
        if row is None:
            gaps.append("%s has no row in the coverage matrix" % ac)
        elif row["cases"]:
            continue
        elif row["none"] and row["reason"]:
            notes.append("accepted: %s none \u2014 %s" % (ac, row["reason"]))
        elif row["none"]:
            gaps.append("%s is marked none with no reason" % ac)
        else:
            gaps.append("%s's row in the coverage matrix names no test case" % ac)
    for ac in sorted(matrix, key=ac_key):
        if ac not in defined:
            gaps.append("%s is in the coverage matrix but not in %s" % (ac, STORIES_FILE))

    levels, times = {}, {}
    for case, level in cases:
        times[case] = times.get(case, 0) + 1
        levels.setdefault(case, level)
    for case in sorted(levels):
        if times[case] > 1:
            gaps.append("%s is defined %d times" % (case, times[case]))
        if prefix and not case.startswith(prefix + "-TC-"):
            gaps.append("%s does not start with the prefix %s" % (case, prefix))
        if levels[case] is None:
            gaps.append("%s has no Level" % case)
        elif levels[case] not in LEVELS:
            gaps.append('%s has an unknown Level "%s" (%s)' % (case, levels[case], ", ".join(LEVELS)))
    named = sorted({c for row in matrix.values() for c in row["cases"]})
    for case in named:
        if case not in levels:
            gaps.append("%s is in the coverage matrix but no test case table defines it" % case)

    automated = [c for c in sorted(levels) if levels[c] in AUTOMATED]
    if test_ids is None:
        notes.insert(0, "not checked: test files (%s)" % why_no_tests)
    else:
        for case in automated:
            if case not in test_ids:
                gaps.append("%s (%s) is named in no test file" % (case, levels[case]))
        if prefix:
            for case in sorted(test_ids):
                if case.startswith(prefix + "-TC-") and case not in levels:
                    notes.append("orphan: %s is in a test file but not in %s" % (case, SPEC_FILE))

    unit_rel = rel_path(root, unit)
    if base and unit_rel:
        changed, uncommitted = changed_since(root, base, unit_rel)
        if changed:
            notes.append("changed since base: %s" % ", ".join(changed))
        if uncommitted:
            notes.append("not committed: %s (an edit to it cannot be seen)" % ", ".join(uncommitted))
    counts = "%d criteria, %d test cases, %d automated" % (len(criteria), len(levels), len(automated))
    return gaps, notes, counts


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--unit", action="append", required=True, metavar="DIR")
    ap.add_argument("--test-glob", action="append", default=[], metavar="GLOB")
    ap.add_argument("--source-glob", action="append", default=[], metavar="GLOB")
    ap.add_argument("--spec-only", action="store_true")
    ap.add_argument("--mode", choices=("warn", "fail"), default="fail")
    ap.add_argument("--base", metavar="SHA")
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

    root = repo_root()
    test_ids, why_no_tests = None, ""
    if args.spec_only:
        why_no_tests = "--spec-only"
    elif not args.test_glob:
        why_no_tests = "no test file pattern given: TEST_FILE_PATTERNS in hooks.env"
    elif not root:
        print("traceability: not inside a git repository, so no test file can be listed "
              "(use --spec-only to check the documents alone)", file=sys.stderr)
        return 2
    else:
        test_ids = ids_in_test_files(root, args.test_glob, args.source_glob)
        if test_ids is None:
            print("traceability: git could not list the repository's files", file=sys.stderr)
            return 2

    failed = False
    for unit in args.unit:
        gaps, notes, counts = check_unit(unit, root, test_ids, why_no_tests, args.base)
        name = rel_path(root, unit) or unit.replace(os.sep, "/").rstrip("/")
        if gaps:
            failed = True
            status = "FAIL" if args.mode == "fail" else "WARN"
            summary = "%d gap(s)" % len(gaps) + ("; " + counts if counts else "")
        else:
            status, summary = "PASS", counts
        print("%-12s %s  %s: %s" % ("traceability", status, name, summary))
        for line in gaps + notes:
            print("    " + line)
    return 1 if failed and args.mode == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
