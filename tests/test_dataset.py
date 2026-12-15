"""The benchmark file must match its sources. (Running the programs is evals/verify_labels.py, run in CI.)"""
import json
from collections import Counter

from evals.common import DATASET, EVALS, file_sha256, read_jsonl
from evals.dataset.build_dataset import PROGRAMS
from evals.dataset.mutations import MUTATIONS
from evals.local_exec import EXT

ROWS = read_jsonl(DATASET)


def test_shape_and_balance():
    assert len(ROWS) == 96
    assert len({r["id"] for r in ROWS}) == 96
    assert Counter(r["label"] for r in ROWS) == {"clean": 16, "syntax": 16, "runtime": 16, "tle": 16, "logic": 32}
    assert Counter(r["language"] for r in ROWS) == {"python": 24, "javascript": 24, "cpp": 24, "java": 24}


def test_manifest_hash_matches_file():
    manifest = json.loads((EVALS / "dataset" / "MANIFEST.json").read_text())
    assert manifest["sha256"] == file_sha256(DATASET)


def test_every_row_is_clean_source_plus_its_mutation():
    by_id = {r["id"]: r for r in ROWS}
    for (lang, task), muts in MUTATIONS.items():
        clean = (PROGRAMS / lang / f"{task}.{EXT[lang]}").read_text()
        assert by_id[f"{lang}/{task}/clean"]["code"] == clean
        seen = Counter()
        for label, _desc, old, new in muts:
            seen[label] += 1
            row = by_id[f"{lang}/{task}/{label}-{seen[label]}"]
            assert clean.count(old) == 1
            assert row["code"] == clean.replace(old, new)
            # bug_line must point at a line the mutation actually changed
            k = row["bug_line"] - 1
            assert row["code"].splitlines()[k] != clean.splitlines()[k]
            assert row["code"].splitlines()[:k] == clean.splitlines()[:k]


def test_buggy_copies_share_the_clean_expected_output():
    by_base = {}
    for r in ROWS:
        base = r["id"].rsplit("/", 1)[0]
        by_base.setdefault(base, set()).add(r["expected_stdout"])
    assert all(len(v) == 1 for v in by_base.values())
