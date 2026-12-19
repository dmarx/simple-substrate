# scripts/test_export_luria.py
"""Markdown export of the native record in upstream Luria's layout."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from export_luria import Entry, allocate, config, document, export, rebase_links, yaml

CATALOG = {"schemes": {
    "DECISION": {"title": "Decision", "fields": {
        "code": {"kind": "text"},
        "status": {"kind": "vocabulary", "closed": True, "terms": {"Active": {}, "Proposed": {}}},
        "basis": {"kind": "text", "required_when": {"on": "status", "values": ["Active"]}},
        "evidence": {"kind": "reference", "many": True, "targets": ["OBSERVATION"]},
        "depends_on": {"kind": "reference", "many": True, "required": False, "targets": ["DECISION"]}}},
    "OBSERVATION": {"title": "Observation", "fields": {
        "code": {"kind": "text"},
        "status": {"kind": "vocabulary", "closed": True, "terms": {"Observed": {}}},
        "source": {"kind": "text", "required": False}}},
    "CHECK": {"title": "Check", "fields": {
        "code": {"kind": "text"},
        "status": {"kind": "vocabulary", "closed": True, "terms": {"Active": {}, "Superseded": {}}},
        "severity": {"kind": "vocabulary", "closed": True, "required": True, "terms": {"advisory": {}, "blocking": {}}},
        "supersedes": {"kind": "reference", "many": True, "required": False, "targets": ["CHECK"]}}},
}}


def entry(id, scheme, code, status, title="T", fields=None, refs=None, body="Body."):
    return Entry(id, scheme, code, title, status, fields or {}, refs or {}, body)


ENTRIES = [
    entry("o1", "OBSERVATION", "OBS-001", "Observed", fields={"source": "a run"}),
    entry("o2", "OBSERVATION", "OBS-002", "Observed"),
    entry("o3", "OBSERVATION", "OBS-LURIA-023", "Observed", body="Relayed from luria."),
    entry("a1", "DECISION", "ADR-001", "Active", title="Use it", fields={"basis": "owner"},
          refs={"evidence": ["o2", "o1"]}),
    entry("d1", "DECISION", "DEC-001", "Proposed", refs={"evidence": ["o3"], "depends_on": ["a1"]}),
    entry("c1", "CHECK", "CHK-001", "Superseded", fields={"severity": "blocking"}),
    entry("c2", "CHECK", "CHK-002", "Active", fields={"severity": "blocking"}, refs={"supersedes": ["c1"]}),
]


class AllocateTests(unittest.TestCase):
    def test_standard_codes_are_kept(self):
        codes, formerly = allocate(ENTRIES)
        self.assertEqual(codes["a1"], "ADR-001")
        self.assertEqual(codes["d1"], "DEC-001")

    def test_nonstandard_codes_take_the_next_number_and_keep_their_past(self):
        codes, formerly = allocate(ENTRIES)
        self.assertEqual(codes["o3"], "OBS-003")
        self.assertEqual(formerly, {"o3": "OBS-LURIA-023"})

    def test_renumbering_is_deterministic_and_ordered_by_old_code(self):
        more = ENTRIES + [entry("o4", "OBSERVATION", "OBS-DIRECT-PUBLICATION-COST", "Observed")]
        codes, _ = allocate(list(reversed(more)))
        self.assertEqual((codes["o4"], codes["o3"]), ("OBS-003", "OBS-004"))


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.config = config(CATALOG, ENTRIES)

    def test_one_scheme_per_prefix(self):
        self.assertEqual(sorted(self.config["schemes"]), ["ADR", "CHK", "DEC", "OBS"])
        self.assertEqual(self.config["schemes"]["ADR"]["dir"], "record/adr.d")
        self.assertEqual(self.config["schemes"]["ADR"]["title"], "Decision (ADR)")

    def test_status_vocabulary_and_in_force_term(self):
        obs = self.config["schemes"]["OBS"]
        self.assertEqual(obs["active"], "Observed")
        self.assertEqual(obs["fields"]["status"], {"vocabulary": "observation-status"})
        self.assertEqual(set(self.config["vocabularies"]["observation-status"]), {"Observed"})

    def test_references_name_every_prefix_of_their_target_schemes(self):
        refs = self.config["schemes"]["DEC"]["references"]
        self.assertEqual(refs["depends_on"], {"scheme": ["ADR", "DEC"], "many": True, "required": False})
        self.assertEqual(refs["evidence"], {"scheme": "OBS", "many": True, "required": False})

    def test_plain_and_vocabulary_fields_keep_their_rules(self):
        adr = self.config["schemes"]["ADR"]["fields"]
        self.assertEqual(adr["basis"], {"required_when": {"status": ["Active"]}})
        self.assertNotIn("source", self.config["schemes"]["OBS"]["fields"])

    def test_required_plain_fields_are_scheme_requirements(self):
        catalog = {"schemes": {"OBSERVATION": {"fields": {
            **CATALOG["schemes"]["OBSERVATION"]["fields"], "source": {"kind": "text", "required": True}}}}}
        obs = config(catalog, ENTRIES[:3])["schemes"]["OBS"]
        self.assertEqual(obs["requires"], ["source"])
        self.assertNotIn("source", obs["fields"])
        chk = self.config["schemes"]["CHK"]["fields"]
        self.assertEqual(chk["severity"], {"vocabulary": "check-severity", "required": True})

    def test_supersession_gets_a_derived_successor(self):
        chk = self.config["schemes"]["CHK"]
        self.assertEqual((chk["retires_on"], chk["successor"]), ("Superseded", "superseded_by"))
        self.assertEqual(chk["references"]["supersedes"]["converse"], "superseded_by")
        self.assertTrue(chk["references"]["superseded_by"]["derived"])

    def test_schemes_without_superseded_status_have_no_successor(self):
        self.assertNotIn("successor", self.config["schemes"]["ADR"])


class DocumentTests(unittest.TestCase):
    def setUp(self):
        self.codes, self.formerly = allocate(ENTRIES)

    def doc(self, id):
        e = next(e for e in ENTRIES if e.id == id)
        return document(e, self.codes, self.formerly.get(id))

    def test_frontmatter_heading_and_body(self):
        text = self.doc("a1")
        self.assertTrue(text.startswith('---\nstatus: "Active"\ntitle: "Use it"\n'))
        self.assertIn('basis: "owner"\n', text)
        self.assertIn('evidence:\n- "OBS-002"\n- "OBS-001"\n', text)
        self.assertIn("---\n\n# ADR-001: Use it\n\nBody.\n", text)

    def test_references_use_new_codes_and_past_codes_are_kept(self):
        self.assertIn('- "OBS-003"', self.doc("d1"))
        self.assertIn('formerly:\n- "OBS-LURIA-023"\n', self.doc("o3"))

    def test_a_single_reference_is_one_code(self):
        catalog = {"schemes": {**CATALOG["schemes"], "DECISION": {"fields": {
            **CATALOG["schemes"]["DECISION"]["fields"],
            "depends_on": {"kind": "reference", "many": False, "targets": ["DECISION"]}}}}}
        e = next(e for e in ENTRIES if e.id == "d1")
        self.assertIn('depends_on: "ADR-001"\n', document(e, self.codes, None, catalog))

    def test_the_code_field_is_not_repeated(self):
        self.assertNotIn("code:", self.doc("o1"))


class LinkTests(unittest.TestCase):
    def test_links_to_files_in_this_repository_become_urls(self):
        exists = {"docs/a.md", "project-record/README.md"}.__contains__
        text = "See [a](docs/a.md#top), [r](project-record/README.md) and [x](CLAIM-1.md)."
        self.assertEqual(rebase_links(text, exists),
                         "See [a](https://github.com/dmarx/simple-substrate/blob/main/docs/a.md#top), "
                         "[r](https://github.com/dmarx/simple-substrate/blob/main/project-record/README.md) "
                         "and [x](CLAIM-1.md).")

    def test_urls_anchors_and_unknown_paths_are_left_alone(self):
        text = "[u](https://x.org/a.md) [h](#here) [m](mailto:a) [n](missing.md)"
        self.assertEqual(rebase_links(text, lambda p: False), text)


class YamlTests(unittest.TestCase):
    def test_multiline_text_is_a_literal_block(self):
        self.assertEqual(yaml({"a": "one\ntwo"}), "a: |-\n  one\n  two\n")
        self.assertEqual(yaml({"a": "one\ntwo\n"}), "a: |\n  one\n  two\n")

    def test_awkward_text_falls_back_to_a_quoted_scalar(self):
        self.assertEqual(yaml({"a": " lead\nx"}), 'a: " lead\\nx"\n')
        self.assertEqual(yaml({"a": "x\n\n"}), 'a: "x\\n\\n"\n')

    def test_nesting_lists_and_scalars(self):
        self.assertEqual(yaml({"s": {"k": [1, True, "v"]}, "e": []}),
                         's:\n  k:\n  - 1\n  - true\n  - "v"\ne: []\n')


class RecordExportTests(unittest.TestCase):
    """The published baseline exports whole: one document per entry, every reference resolved."""
    def test_export_the_published_record(self):
        record = Path(__file__).resolve().parents[1] / "project-record"
        index = json.loads((record / "baseline" / "index.json").read_text())
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            export(record, out)
            docs = sorted(out.glob("record/*.d/*.md"))
            self.assertEqual(len(docs), len(index["entries"]))
            self.assertTrue((out / "luria.yaml").exists())
            names = {p.stem for p in docs}
            self.assertEqual(len(names), len(docs))
            for p in docs:
                text = p.read_text()
                self.assertTrue(text.startswith("---\n"), p)
                self.assertIn(f"\n# {p.stem}: ", text, p)


if __name__ == "__main__":
    unittest.main()
