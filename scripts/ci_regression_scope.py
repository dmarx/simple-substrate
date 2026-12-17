"""Conservative regression scope from exact Git trees, not a capped PR path list.

Publication review, replay and actual Pages generation are not gated here.
Missing/unverified comparison inputs select all regression suites.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess

ALL = {"mechanism": True, "live": True, "pages": True}
# Historical fallback read by test_scheme_standing when its scheme is absent.
SCHEME_FIXTURE = "project-record/submitted/621d6f1f-7adb-47a7-a6fe-7ef510e9a2b6.json"
SUBMISSION = re.compile(r"project-record/submitted/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.json\Z")
SHA = re.compile(r"[0-9a-f]{40}\Z")


def scope(paths):
    result = dict.fromkeys(ALL, False)
    for p in paths:
        if p == SCHEME_FIXTURE:
            result["live"] = True
        elif SUBMISSION.fullmatch(p):
            # Candidate review handles these authored bytes, including
            # profile amendments. The installed module has not changed.
            continue
        elif (p.startswith(("project-record/baseline/", "project-record/contributions/"))
              or p in ("project-record/publication.json", "README.md")):
            # README.md is a configured document mirror: publication
            # verification compares it exactly with the baseline projection.
            result["live"] = result["pages"] = True
        elif p == "project-record/README.md" or (p.startswith(("docs/", "reports/", "burn/")) and p.endswith(".md")):
            continue
        else:
            # Includes kernel, SDK, wrappers, tests, fixtures, workflow,
            # dependency/package inputs, and any unclassified new path.
            # Fail safe rather than maintain a fragile code extension list.
            return ALL.copy()
    return result


def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args], stderr=subprocess.PIPE)


def tree(path, expected):
    if not SHA.fullmatch(expected) or expected == "0"*40:
        raise ValueError("missing exact Git revision")
    if git(path, "rev-parse", "HEAD").decode().strip() != expected:
        raise ValueError("checkout does not match expected revision")
    result = {}
    for item in git(path, "ls-tree", "-r", "-z", expected).split(b"\0"):
        if not item:
            continue
        meta, name = item.split(b"\t", 1)
        result[name.decode("utf-8", errors="surrogateescape")] = meta
    return result


def changed(base, head):
    # Comparing complete trees catches adds, deletes, moves (both paths),
    # executable bits and symlink changes; no API pagination or rename heuristic.
    return sorted(p for p in base.keys() | head.keys() if base.get(p) != head.get(p))


def classify(base_dir, base_sha, head_dir, head_sha):
    try:
        paths = changed(tree(base_dir, base_sha), tree(head_dir, head_sha))
        return scope(paths), paths, "exact-tree comparison"
    except (OSError, subprocess.CalledProcessError, ValueError) as exc:
        return ALL.copy(), [], "comparison unavailable: " + str(exc)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base-dir", type=Path, default=Path("review-base"))
    p.add_argument("--base-sha", default="")
    p.add_argument("--head-dir", type=Path, default=Path("."))
    p.add_argument("--head-sha", default="")
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    result, paths, reason = classify(args.base_dir, args.base_sha, args.head_dir, args.head_sha)
    print("CI_REGRESSION_SCOPE " + json.dumps({"scope": result, "changed_paths": paths, "reason": reason}, ensure_ascii=True), flush=True)
    with args.output.open("a", encoding="utf-8") as out:
        for key, value in result.items():
            out.write(f"{key}={str(value).lower()}\n")


if __name__ == "__main__":
    main()
