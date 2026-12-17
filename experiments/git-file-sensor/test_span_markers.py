# experiments/git-file-sensor/test_span_markers.py
"""Citation span markers in Markdown: parsing, masking, problems and stamp rewriting."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import span_markers as sm

DOC = """# Title

| I1 | Partial | [E16] <!-- cite I1-reliance: evidence ci:49664236418/152970820812, \
specified-by tests/test_a.py::test_x #0123456789ab — the regression asserts the closure -->\
reverse-reliance closure<!-- /cite I1-reliance --> scoped. |

A paragraph <!-- cite native-checks: evidence OBS-003 — observation of the fail-closed path -->\
Missing capability fails closed.<!-- /cite native-checks -->

```
<!-- cite fenced: evidence ADR-001 — inside a fence, not a marker -->
```

Inline `<!-- cite code: evidence ADR-001 — code span -->` is masked too.

    <!-- cite indented: evidence ADR-001 — indented code block -->
"""


def kinds(problems):
    return sorted(p["kind"] for p in problems)


def main():
    spans, problems = sm.parse(DOC)
    assert problems == [], problems
    assert [s["id"] for s in spans] == ["I1-reliance", "native-checks"]
    first = spans[0]
    a, b = first["interval"]
    assert DOC[a:b] == "reverse-reliance closure"
    assert first["line"] == 3 and first["reason"] == "the regression asserts the closure"
    assert first["citations"] == [
        {"relation": "evidence", "target": "ci:49664236418/152970820812", "stamp": None},
        {"relation": "specified-by", "target": "tests/test_a.py::test_x", "stamp": "0123456789ab"}]
    a, b = spans[1]["interval"]
    assert DOC[a:b] == "Missing capability fails closed."

    # Rewriting stamps (and a renamed target) touches only the open marker.
    new = sm.restamp(DOC, spans[0], [("evidence", "ci:49664236418/152970820812", None),
                                     ("specified-by", "tests/test_a.py::test_y", "fedcba987654")])
    again, _ = sm.parse(new)
    assert again[0]["citations"][1] == {"relation": "specified-by", "target": "tests/test_a.py::test_y",
                                        "stamp": "fedcba987654"}
    assert again[0]["reason"] == first["reason"]
    a, b = again[0]["interval"]
    assert new[a:b] == "reverse-reliance closure"
    assert new.replace("tests/test_a.py::test_y #fedcba987654", "tests/test_a.py::test_x #0123456789ab") == DOC

    # Every way a marker can fail to take effect is reported, with its line.
    bad = "\n".join([
        "<!-- cite a: evidence OBS-001 -->x<!-- /cite a -->",             # no reason
        "<!-- cite b: frobs OBS-001 — why -->x<!-- /cite b -->",           # unknown relation
        "<!-- cite c: evidence OBS-001 #xyz — why -->x<!-- /cite c -->",   # bad stamp
        "<!-- cite d: evidence OBS-001 — why -->never closed",
        "<!-- /cite e -->",
        "<!-- cite f: evidence OBS-001 — why -->x<!-- /cite f -->",
        "<!-- cite f: evidence OBS-002 — why -->y<!-- /cite f -->",
        "<!-- cite g: — why -->x<!-- /cite g -->",                          # no citation
    ])
    spans, problems = sm.parse(bad)
    found = sorted((p["kind"], p["line"]) for p in problems)
    assert found == [("duplicate-span", 7), ("malformed-marker", 1), ("malformed-marker", 2),
                     ("malformed-marker", 3), ("malformed-marker", 8), ("unclosed-span", 4),
                     ("unopened-close", 5)], found
    assert [s["id"] for s in spans] == ["f"]
    print("SPAN_MARKERS_OK parse=true mask=true restamp=true problems=true")


if __name__ == "__main__":
    main()
