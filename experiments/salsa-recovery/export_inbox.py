"""Read-only projection of explicit dependency membership from a pinned native record."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from uuid import UUID

from luria_sdk import restore
from simple_substrate import Store

PIN = "b333d44c2be6e63884d3432c3d4ff61d42446e84"
DIGEST = "a118df456495d7fa52da9193dac794225665e9f2bd7f5115ed9a6103ece53560"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = args.source.resolve()
    head = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    assert head == PIN, "wrong workload Git revision"
    assert not subprocess.check_output(["git", "-C", str(source), "status", "--porcelain"], text=True), "dirty workload"
    record = source / "project-record"
    baseline = record / "baseline"
    desc = json.loads((baseline / "base.json").read_bytes())
    assert desc["generation"] == 68 and desc["sha256"] == DIGEST
    raw = {}
    deps = {}
    for path in sorted((record / "submitted").glob("*.json")):
        data = path.read_bytes()
        obj = json.loads(data)
        ident = obj["id"]
        assert str(UUID(ident)) == path.stem == ident
        raw[ident] = sha256(data).hexdigest()
        deps[ident] = sorted(set(obj.get("depends_on", [])))
        assert all(str(UUID(d)) == d for d in deps[ident])
    assert len(raw) == 54, "workload differs from inspected inbox"
    needed = set(raw) | {d for ds in deps.values() for d in ds}
    with TemporaryDirectory() as tmp:
        db = Path(tmp) / "db"
        restore(db, desc, (baseline / "base.nq").read_bytes(), trusted_sha256=DIGEST)
        with Store(db) as store, store.read() as reader:
            committed = sorted(d for d in needed if reader.find_commit(UUID(d)) is not None)
    lines = [f"S\t{i}" for i in raw]
    lines += [f"D\t{i}\t{d}" for i, ds in deps.items() for d in ds]
    lines += [f"C\t{d}" for d in committed]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    manifest = {"git_head": head, "native_base": desc, "submission_sha256": raw,
                "submission_count": len(raw), "declared_dependency_edges": sum(map(len, deps.values())),
                "initial_committed_membership": committed,
                "projection_sha256": sha256(args.output.read_bytes()).hexdigest(),
                "scope": "explicit dependency membership only; no eligibility, label allocation or authorization"}
    args.output.with_suffix(".manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({k: v for k, v in manifest.items() if k != "submission_sha256"}))


if __name__ == "__main__":
    main()
