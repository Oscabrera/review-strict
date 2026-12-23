#!/usr/bin/env python3
"""Prepare blind env-var feature-switch inputs without exposing expected labels."""
import argparse
import hashlib
import json
from pathlib import Path

VALID_DECISIONS = {"approve", "request-changes", "comment", "incomplete"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    corpus = json.loads(Path(__file__).with_name("env-feature-switch-cases.json").read_text())
    cases = corpus["cases"]

    # Fail before writing if output exists or corpus is malformed.
    assert not args.out.exists(), "output must be a new directory"
    assert len({c["id"] for c in cases}) == len(cases), "duplicate case ids"
    for c in cases:
        assert c["id"] and c["files"], f"malformed case: {c.get('id')}"
        assert "change.diff" in c["files"] and c["files"]["change.diff"], c["id"]
        assert "pr-context.md" in c["files"] and c["files"]["pr-context.md"], c["id"]
        assert c["expected"] in VALID_DECISIONS, f"invalid expected decision in {c['id']}"
        assert isinstance(c["blocking"], bool), f"blocking must be bool in {c['id']}"
        assert c["reason"], f"missing reason in {c['id']}"
        for rel in c["files"]:
            p = Path(rel)
            assert not p.is_absolute() and ".." not in p.parts, f"unsafe path {rel}"

    args.out.mkdir(parents=True)
    manifest = []
    for c in cases:
        case_dir = args.out / c["id"]
        case_dir.mkdir()
        hasher = hashlib.sha256()
        for rel in sorted(c["files"]):
            content = c["files"][rel]
            target = case_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content)
            hasher.update(rel.encode("utf-8"))
            hasher.update(b"\0")
            hasher.update(content.encode("utf-8"))
            hasher.update(b"\0")
        manifest.append({"id": c["id"], "sha256": hasher.hexdigest()})

    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Prepared {len(manifest)} blind cases in {args.out}")


if __name__ == "__main__":
    main()
