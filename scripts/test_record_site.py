"""Read-only deterministic publication, exact native membership and safe HTML."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from uuid import UUID
sys.path.insert(0,str(Path(__file__).resolve().parent))
from record_site import build,verify_site,prose,safe_url,ROOT,filename,anchor
from publish_record import files,read,open_base,selected_view
from simple_substrate import Store
from luria_sdk.runtime import preview,PREFIX,uid,load

class SiteTests(unittest.TestCase):
    def test_accepted_record(self):
        record=ROOT/"project-record";before=files(record)
        with TemporaryDirectory() as tmp:
            root=Path(tmp);a=root/"site-a";b=root/"site-b"
            m=build(record,a,"0"*40);build(record,b,"0"*40)
            self.assertEqual(files(a),files(b))
            self.assertEqual(m,verify_site(a))
            self.assertEqual(m["base"],read(record/"baseline/base.json"))
            self.assertEqual(set(m["entries"]),set(read(record/"baseline/index.json")["identities"].values()))
            config=read(record/"publication.json");db=root/"db";open_base(record/"baseline",db)
            with Store(db) as store,store.read() as r:
                for i,v in enumerate(config["views"]):
                    view=preview(r,selected_view(load(r),v),v["parameters"])
                    self.assertEqual(m["views"][f"view-{i}.html"]["name"],view["view"])
                    self.assertEqual(m["views"][f"view-{i}.html"]["references"],[x["reference"] for x in view["entries"]])
                review=(a/"review.html").read_text()
                self.assertIn("Review published knowledge",review)
                self.assertIn("not an admission queue",review)
                for name in ("proposed-knowledge","inquiries","hypotheses","requirements","evaluation-evidence"):
                    if name not in load(r)["views"]:continue
                    realized=preview(r,name,{"role":"contributor"})
                    for item in realized["entries"]:
                        ref=item["reference"]
                        owner=m["references"][ref]["owner"]
                        self.assertIn('href="'+filename(owner)+"#"+anchor(ref)+'"',review)
                schema=(a/"schema.html").read_text()
                browse=(a/"browse.html").read_text()
                self.assertIn("Configured views (queries, not schemes)",schema)
                self.assertIn('aria-label="Configured views"',schema)
                for scheme in load(r)["catalog"]["schemes"]:
                    self.assertIn('id="scheme-'+scheme+'"',browse)
                for id,name in m["entries"].items():
                    html=(a/name).read_text()
                    self.assertIn(id,html)
                    self.assertIn(m["base"]["sha256"],html)
                for row in r.query(PREFIX+"SELECT ?a ?s ?t WHERE { ?a a ss:Assertion ; ss:source ?s ; ss:target ?t }"):
                    s,t=str(uid(row["s"])),str(uid(row["t"]))
                    if s in m["entries"]:self.assertIn(str(uid(row["a"])),(a/filename(s)).read_text())
                    if t in m["entries"]:self.assertIn(str(uid(row["a"])),(a/filename(t)).read_text())
            # Do not expose candidate IDs or submitted paths on the site.
            for p in (record/"submitted").glob("*.json"):
                self.assertFalse(any(p.stem in data.decode() for data in files(a).values()))
            self.assertIn("Generation "+str(m["base"]["generation"]),(a/"index.html").read_text())
            with self.assertRaises(ValueError):build(record,a,"0"*40)
            (a/"index.html").write_text("tampered")
            with self.assertRaises(ValueError):verify_site(a)
        self.assertEqual(before,files(record))

    def test_preferred_view(self):
        spec={"name":"legacy","preferred_view":"replacement","label":"Open proposals"}
        self.assertEqual(selected_view({"views":{"legacy":{}}},spec),"legacy")
        self.assertEqual(selected_view({"views":{"legacy":{},"replacement":{}}},spec),"replacement")
        self.assertEqual(selected_view({"views":{"legacy":{},"replacement":{}}},{"name":"legacy"}),"legacy")

    def test_ordered_preferred_views(self):
        spec={"name":"legacy","preferred_views":["complete","principles","policy"]}
        for names,selected in [
            (["legacy"],"legacy"),
            (["legacy","policy"],"policy"),
            (["legacy","policy","principles"],"principles"),
            (["legacy","policy","complete"],"complete"),
            (["legacy","policy","principles","complete"],"complete"),
        ]:
            self.assertEqual(selected_view({"views":dict.fromkeys(names,{})},spec),selected)
        for bad in [[],None,"complete",["complete","complete"],[42],[""]]:
            with self.assertRaises(ValueError):
                selected_view({"views":{"legacy":{}}},{"name":"legacy","preferred_views":bad})
        with self.assertRaises(ValueError):
            selected_view({"views":{"legacy":{}}},{**spec,"preferred_view":"policy"})
        with self.assertRaises(ValueError):
            selected_view({"views":{}},spec)

    def test_safe_markup(self):
        h=prose('<script>alert(1)</script>\n\n[bad](javascript:alert(1))\n\n[good](https://example.com)\n\n```html\n<img src=x onerror=alert(1)>\n```')
        self.assertNotIn("<script>",h);self.assertNotIn("<img",h)
        self.assertIn("&lt;script&gt;",h);self.assertNotIn('href="javascript:',h)
        self.assertIn('href="https://example.com"',h)
        self.assertFalse(safe_url("https://user:pass@example.com"))
        self.assertFalse(safe_url("javascript:alert(1)"))

if __name__=="__main__":unittest.main(verbosity=2)
