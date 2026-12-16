"""Read-only human projection of the accepted native project record.

Project-specific presentation; no new kernel/SDK protocol or dependencies.
The source is a trusted Git checkout. Never render submitted candidates.
"""
import argparse
from collections import defaultdict
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit, unquote
from uuid import UUID

sys.path.insert(0,str(Path(__file__).resolve().parent))
from publish_record import selected_view, read, open_base, verify_baseline, require
from simple_substrate import Store
from luria_sdk.runtime import PREFIX, uid, load, preview, field, EX

REPO = "https://github.com/dmarx/simple-substrate"
ROOT = Path(__file__).resolve().parents[1]


def e(value):
    return escape(str(value),quote=True)


def safe_url(value):
    if not isinstance(value,str) or any(ord(c)<33 or ord(c)==127 for c in value):
        return False
    try:
        p=urlsplit(value)
        return p.scheme in ("https","http") and bool(p.hostname) and not p.username and not p.password and "\\" not in value
    except ValueError:
        return False


def link(url,label):
    return f'<a href="{e(url)}">{e(label)}</a>'


def inline(text):
    # Small safe Markdown subset, inspired by the predecessor. No raw HTML.
    pattern=r"\[([^\]\n]+)\]\((https?://[^\s)]+)\)|`([^`\n]+)`|\*\*([^*\n]+)\*\*"
    out=[];pos=0
    for m in re.finditer(pattern,text):
        out.append(e(text[pos:m.start()]))
        if m[1] is not None and safe_url(m[2]):out.append(link(m[2],m[1]))
        elif m[3] is not None:out.append("<code>"+e(m[3])+"</code>")
        elif m[4] is not None:out.append("<strong>"+e(m[4])+"</strong>")
        else:out.append(e(m[0]))
        pos=m.end()
    out.append(e(text[pos:]))
    return "".join(out)


def prose(text):
    out=[];paragraph=[];bullets=[];code=[];fenced=False
    def flush():
        if paragraph:out.append("<p>"+inline(" ".join(paragraph))+"</p>");paragraph.clear()
        if bullets:out.append("<ul>"+"".join("<li>"+inline(x)+"</li>" for x in bullets)+"</ul>");bullets.clear()
    for line in text.splitlines():
        if line.startswith("```"):
            if fenced:out.append("<pre><code>"+e("\n".join(code))+"</code></pre>");code.clear()
            else:flush()
            fenced=not fenced
        elif fenced:code.append(line)
        elif not line.strip():flush()
        elif re.match(r"^#{1,6} ",line):
            flush();out.append("<h3>"+inline(line.split(" ",1)[1])+"</h3>")
        elif line.startswith(("- ","* ")):
            if paragraph:flush()
            bullets.append(line[2:])
        else:
            if bullets:flush()
            paragraph.append(line)
    flush()
    if fenced:out.append("<pre><code>"+e("\n".join(code))+"</code></pre>")
    return "".join(out)


def listing(items,empty="None recorded."):
    items=list(items)
    return "<ul>"+"".join("<li>"+x+"</li>" for x in items)+"</ul>" if items else "<p>"+e(empty)+"</p>"


def label(id,entries):
    v=entries.get(id)
    return (v["code"]+" · "+v["title"]) if v else str(id)


def filename(id):
    return "entry-"+str(UUID(str(id)))+".html"


def anchor(ref):
    return "ref-"+str(UUID(str(ref)))


def entry_link(id,entries):
    return link(filename(id),label(id,entries)) if id in entries else e(id)


def values(r,id,predicate):
    return sorted(v.value for v in r.values(id,predicate))


def property_display(v):
    return link(v,v) if safe_url(v) else e(v)


def material(r,ref):
    m=r.material(ref)
    rows=[]
    for span in m.spans:
        f=r.fragment(span.fragment)
        locator=property_display(f.source) if f.source else "Not recorded"
        occurrence=""
        if span.occurrence:
            o=span.occurrence
            occurrence=f"; composition {e(o.address.composition)} revision {o.address.revision}, occurrence {e(o.placement)}, range [{o.interval.start}, {o.interval.end})"
        rows.append(f"Fragment <code>{e(f.id)}</code> [{span.interval.start}, {span.interval.end}); "
                    f"attribution: {e(', '.join(f.authors))}; source: {locator}{occurrence}")
    return prose(m.text)+f'<details><summary>Exact source material and attribution · {e(ref)}</summary>'+listing(rows,"Empty material.")+"</details>"


def build(record,out,source_sha,*,preview_build=False):
    require(re.fullmatch(r"[0-9a-f]{40}",source_sha) is not None,"expected exact Git SHA")
    require(not out.exists(),"output already exists")
    config=read(record/"publication.json")
    desc=verify_baseline(record/"baseline",config)
    index=read(record/"baseline/index.json")
    pages={};entries={};views={};references={};outgoing=defaultdict(list);incoming=defaultdict(list)
    root_url=REPO+"/blob/"+source_sha+"/"
    source_kind="PR preview — not an authoritative publication" if preview_build else "Read-only snapshot of the accepted record"
    nav=[("index.html","Overview"),("browse.html","Browse by scheme"),("review.html","Review"),("history.html","Changes"),("schema.html","Schema"),("captures.html","Captures")]
    view_nav=[("view-"+str(i)+".html",v.get("label",v["name"])) for i,v in enumerate(config["views"])]
    def page(name,title,body):
        require(name not in pages,"duplicate page")
        pages[name]=('<!doctype html><html lang="en"><head><meta charset="utf-8">'
                     '<meta name="viewport" content="width=device-width,initial-scale=1">'
                     '<title>'+e(title)+' · Simple Substrate</title>'
                     '<link rel="stylesheet" href="style.css"></head><body>'
                     '<header><div class="brand">Simple Substrate <span>Record</span></div>'
                     '<nav aria-label="Record navigation">'+"".join(link(h,l) for h,l in nav)+'</nav>'
                     '<nav aria-label="Configured views"><span class="nav-label">Views</span>'+"".join(link(h,l) for h,l in view_nav)+'</nav></header>'
                     '<main><p class="stamp">'+e(source_kind)+' · Generation '+str(desc["generation"])+' · '
                     +link(REPO+"/tree/"+source_sha,"source "+source_sha[:12])+'</p>'
                     '<h1>'+e(title)+'</h1>'+body+'</main><footer>'
                     '<p>Derived human view, not a second authority or approval interface.</p>'
                     '<p>Native head <code>'+e(desc["head"])+'</code><br>Snapshot SHA-256 <code>'+e(desc["sha256"])
                     +'</code><br>Profile SHA-256 <code>'+e(desc["profile"])+'</code></p></footer></body></html>')

    with TemporaryDirectory() as tmp:
        db=Path(tmp)/"replica";open_base(record/"baseline",db)
        with Store(db) as store,store.read() as r:
            profile=load(r)
            # Use native terms, not reparsed RDF string values from index.json.
            spec=config["index"]
            for row in r.query(spec["query"]):
                id=str(uid(row[spec["identity"]]))
                require(id not in entries,"duplicate entry identity")
                entries[id]={k:row[k].value for k in ("code","title","scheme","status")}
                entries[id]["id"]=id
            require({v["code"]:id for id,v in entries.items()}==index["identities"],"entry directory differs from index")
            actual={str(uid(row["id"])) for row in r.query(PREFIX+"SELECT DISTINCT ?id WHERE { ?id sf:scheme ?scheme }")}
            require(actual==set(entries),"configured index omits native scheme entries")
            for row in r.query(PREFIX+"SELECT ?ref ?owner ?role ?kind WHERE { VALUES ?kind { ss:MaterialReference ss:RetiredMaterialReference } ?ref a ?kind ; ss:owner ?owner ; ss:role ?role }"):
                ref=str(uid(row["ref"]));owner=str(uid(row["owner"]))
                if owner in entries:references[ref]={"owner":owner,"role":row["role"].value,"retired":row["kind"].value.endswith("RetiredMaterialReference")}
            for row in r.query(PREFIX+"SELECT ?id ?s ?p ?t ?kind WHERE { VALUES ?kind { ss:Assertion ss:RetiredAssertion } ?id a ?kind ; ss:source ?s ; ss:predicate ?p ; ss:target ?t }"):
                s,t=str(uid(row["s"])),str(uid(row["t"]))
                a={"id":str(uid(row["id"])),"source":s,"target":t,"predicate":row["p"].value,"retired":row["kind"].value.endswith("RetiredAssertion")}
                if s in entries:outgoing[s].append(a)
                if t in entries:incoming[t].append(a)
            def relation(a,direction):
                other=a["target" if direction=="out" else "source"]
                p=a["predicate"]
                name=unquote(p.removeprefix(EX+"relation/")) if p.startswith(EX+"relation/") else p
                return ("<strong>"+e(name)+"</strong> "+entry_link(other,entries)+
                        (" · retired" if a["retired"] else " · live")+
                        ' <span class="identity">assertion '+e(a["id"])+"</span>")
            def card(id):
                v=entries[id]
                return '<div class="entry"><div class="meta">'+e(v["scheme"])+' · '+e(v["status"])+'</div>'+entry_link(id,entries)+'</div>'
            def card_list(ids):
                return "".join(card(id) for id in ids) or "<p>No entries.</p>"
            ordered=sorted(entries,key=lambda id:(entries[id]["code"],id))
            for id in ordered:
                v=entries[id];ent=UUID(id)
                fields=profile["catalog"]["schemes"][v["scheme"]]["fields"]
                rows=[]
                for name,f in sorted(fields.items()):
                    if f["kind"]=="reference":continue
                    vv=values(r,ent,field(name))
                    if vv:rows.append("<dt>"+e(f.get("label") or name)+"</dt><dd>"+", ".join(property_display(x) for x in vv)+"</dd>")
                refs=sorted((ref,d) for ref,d in references.items() if d["owner"]==id)
                live_body=[ref for ref,d in refs if d["role"]==EX+"body" and not d["retired"]]
                require(len(live_body)==1,"entry lacks exactly one live body")
                current=live_body[0]
                body='<p class="meta">'+e(v["code"])+' · '+e(v["scheme"])+' · Standing: '+e(v["status"])+'</p>'
                body+=f'<p class="identity">Permanent identity <code>{e(id)}</code></p>'
                body+=f'<section id="{anchor(current)}">'+material(r,UUID(current))+"</section>"
                if rows:body+="<h2>Recorded fields</h2><dl>"+"".join(rows)+"</dl>"
                for title,rels,direction in (("Outgoing relations",outgoing[id],"out"),("Backlinks",incoming[id],"in")):
                    body+="<h2>"+title+"</h2>"+listing(relation(a,direction) for a in sorted(rels,key=lambda a:(a["retired"],a["predicate"],a["id"])))
                other=[(ref,d) for ref,d in refs if ref!=current]
                if other:
                    body+="<h2>Other and earlier material references</h2>"
                    for ref,d in other:
                        body+=f'<section id="{anchor(ref)}"><h3>{e(d["role"])} · {"retired" if d["retired"] else "live"}</h3>'+material(r,UUID(ref))+"</section>"
                page(filename(id),v["title"],body)
            groups=defaultdict(list)
            for id in ordered:groups[entries[id]["scheme"]].append(id)
            page("browse.html","Browse by scheme","<p>A scheme describes what an entry is. Standing describes how it should be regarded; it is not a scheme. All installed schemes are shown, including empty ones. Each detail page is keyed by its permanent UUID.</p>"+
                  "".join('<h2 id="scheme-'+e(k)+'">'+e(k)+"</h2>"+card_list(groups[k]) for k in sorted(profile["catalog"]["schemes"])))
            for i,v in enumerate(config["views"]):
                actual_view=selected_view(profile,v)
                realized=preview(r,actual_view,v["parameters"]);members=[]
                for item in realized["entries"]:
                    ref=item["reference"]
                    require(ref in references,"configured view references unindexed material")
                    members.append(ref)
                name="view-"+str(i)+".html"
                views[name]={"name":actual_view,"parameters":v["parameters"],"references":members}
                page(name,v.get("label",v["name"]),"<p>Configured view, not a scheme. Native view: <code>"+e(actual_view)+"</code>. Evaluated at this snapshot. Parameters: <code>"+e(json.dumps(v["parameters"],sort_keys=True))+
                     "</code></p>"+prose(realized["text"])+"<h2>Selected source references (in view order)</h2>"+
                     listing(link(filename(references[ref]["owner"])+"#"+anchor(ref),label(references[ref]["owner"],entries)+" · "+ref) for ref in members))
            # A project-defined human review surface over already filed knowledge.
            # Reuse installed native views, without replaying candidate intents.
            review_views=[
                ("proposed-knowledge","Open proposals","Consider standing and supporting evidence; inclusion is not a requirement to adopt."),
                ("inquiries","Inquiries","Recorded lines of inquiry, not a queue of required tasks."),
                ("hypotheses","Hypotheses","Conjectures available for investigation."),
                ("requirements","Requirements","Review recorded commitments and their evidence; membership does not establish fulfillment."),
                ("evaluation-evidence","Evaluation evidence","Observations linked to decision evaluation.")
            ]
            review_body="<p>Review knowledge already in this record. These are advisory selections, not an admission queue or an approval interface. No candidate generation is performed.</p>"
            for name,title,description in review_views:
                if name not in profile["views"]:continue
                params={"role":"contributor"}
                realized=preview(r,name,params)
                refs=[item["reference"] for item in realized["entries"]]
                require(all(ref in references for ref in refs),"review view references unindexed material")
                review_body+="<h2>"+e(title)+" ("+str(len(refs))+")</h2><p>"+e(description)+"</p>"
                review_body+=listing(link(filename(references[ref]["owner"])+"#"+anchor(ref),label(references[ref]["owner"],entries)) for ref in refs)
            review_body+="<h2>Recently changed record</h2><p>"+link("history.html","Native commit history")+" · "+link("browse.html","Browse all schemes and standing")+"</p>"
            page("review.html","Review published knowledge",review_body)
            captures=""
            for key in sorted(config.get("captures",{})):
                c=index[key];status=index.get("capture_status",{}).get(key,{})
                captures+="<h2>"+e(key)+"</h2><p>Historical capture; not automatically current.</p>"
                captures+=listing(e(k.replace("_"," "))+": "+e(v) for k,v in sorted(status.items()))
                captures+="<h3>Rendered output</h3>"+material(r,UUID(c["rendered"]))+"<h3>Selected source composition</h3>"+material(r,UUID(c["sources"]))
            page("captures.html","Captured context",captures or "<p>No configured captures.</p>")
            # Only accepted archive links. The inbox is deliberately absent.
            archives={}
            for p in sorted((record/"contributions").glob("*/receipt.json")):
                receipt=read(p);archives[receipt["result"]["head"]]=p.parent.name
            history=[]
            for n in range(desc["generation"],0,-1):
                c=r.commit(n);archive=archives.get(str(c.id))
                more=link(root_url+"project-record/contributions/"+archive+"/receipt.json","Archived receipt") if archive else "Native history"
                history.append(f'<section id="generation-{n}" class="entry"><h2>Generation {n}</h2><p>{e(c.message or "No message")}</p>'
                               f'<p class="meta">Asserted actor: {e(c.actor or "Not recorded")} · +{c.additions} / −{c.removals} triples</p>'
                               f'<p class="identity">Commit {e(c.id)} · {more}</p></section>')
            page("history.html","Changes","<p>Native commit order, not Git commit order. Actor and message are recorded assertions.</p>"+"".join(history))
            schema="<p>Schemes classify entries. Vocabulary fields such as status describe standing. Configured views are queries over entries, not additional object types.</p><h2>Installed schemes</h2>"
            for name,s in sorted(profile["catalog"]["schemes"].items()):
                schema+="<h3>"+e(s.get("title") or name)+" · <code>"+e(name)+"</code></h3>"
                schema+="<p>"+e(s.get("blurb",""))+" "+link("browse.html#scheme-"+name,"Browse entries")+"</p>"
                schema+=listing(
                    "<strong>"+e(f.get("label") or key)+"</strong> · "+e(f["kind"])+(" · many" if f.get("many") else "")+
                    (" · terms: "+", ".join(e(term) for term in sorted(f.get("terms",{}))) if f["kind"]=="vocabulary" else "")+
                    (" · targets: "+", ".join(e(target) for target in f.get("targets",[])) if f["kind"]=="reference" else "")+
                    (" · "+e(f["blurb"]) if f.get("blurb") else "") for key,f in sorted(s["fields"].items()))
            schema+="<h2>Configured actions</h2>"+listing("<strong>"+e(a.get("label") or name)+"</strong> · "+e(name)+" · "+e(a["operation"])+" · "+e(a["scheme"]) for name,a in sorted(profile["actions"].items()))
            published={v["name"]:path for path,v in views.items()}
            schema+="<h2>Configured views (queries, not schemes)</h2>"+listing(
                link(published[name],name) if name in published else e(name)+" · not selected for this publication" for name in sorted(profile["views"]))
            page("schema.html","Current interaction grammar",schema)
            summary='<p class="lead">Browse the accepted project record: decisions, observations, evidence and the grammar that organizes them.</p>'
            summary+=f'<div class="stat"><strong>{len(entries)}</strong> indexed entries · <strong>{desc["generation"]}</strong> native generations</div>'
            summary+="<h2>Configured views</h2>"+listing(link("view-"+str(i)+".html",v.get("label",v["name"])) for i,v in enumerate(config["views"]))
            summary+="<h2>Browse by standing</h2>"
            standings=defaultdict(list)
            for id in ordered:standings[entries[id]["status"]].append(id)
            for status,ids in sorted(standings.items()):
                summary+="<h3>"+e(status)+"</h3>"+card_list(ids)
            summary+="<h2>Project documentation</h2>"+listing(link(root_url+p,title) for p,title in (
                ("docs/requirements.md","Product vision and requirements"),("docs/acceptance.md","Acceptance and implementation gaps"),
                ("docs/roadmap.md","Roadmap"),("docs/developer-handoff.md","Developer handoff"),("project-record/README.md","Record collaboration runbook")))
            page("index.html","Project record",summary)
    out.mkdir(parents=True)
    pages["style.css"]=(ROOT/"scripts/record_site.css").read_text(encoding="utf-8")
    for name,data in pages.items():(out/name).write_text(data,encoding="utf-8")
    manifest={"format":1,"source_sha":source_sha,"preview":preview_build,"base":desc,
              "entries":{id:filename(id) for id in sorted(entries)},"views":views,"references":references,
              "files":{name:sha256((out/name).read_bytes()).hexdigest() for name in sorted(pages)}}
    (out/"manifest.json").write_text(json.dumps(manifest,sort_keys=True,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    verify_site(out)
    return manifest


class Links(HTMLParser):
    def __init__(self):
        super().__init__();self.targets=[];self.ids=set()
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if "id" in a:
            require(a["id"] not in self.ids,"duplicate anchor");self.ids.add(a["id"])
        if tag in ("a","link") and "href" in a:self.targets.append(a["href"])


def verify_site(out):
    m=read(out/"manifest.json")
    require({p.name for p in out.iterdir()}==set(m["files"])|{"manifest.json"},"site file set differs")
    parsed={}
    for name,digest in m["files"].items():
        require(Path(name).name==name,"unexpected site path")
        require(sha256((out/name).read_bytes()).hexdigest()==digest,"site digest mismatch")
        if name.endswith(".html"):
            p=Links();p.feed((out/name).read_text(encoding="utf-8"));parsed[name]=p
    for name,p in parsed.items():
        for href in p.targets:
            url=urlsplit(href)
            if url.scheme:
                require(safe_url(href),"unsafe external link");continue
            require(not url.netloc and url.path in m["files"],"broken internal link: "+href)
            if url.fragment:require(url.path in parsed and url.fragment in parsed[url.path].ids,"broken anchor: "+href)
    for ref,d in m["references"].items():
        require(anchor(ref) in parsed[m["entries"][d["owner"]]].ids,"missing material anchor")
    return m


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--source-ref",required=True)
    p.add_argument("--preview",action="store_true")
    a=p.parse_args()
    git=lambda *args:subprocess.check_output(["git","-C",str(ROOT),*args],text=True).strip()
    require(git("rev-parse","HEAD")==a.source_ref,"source ref differs from checkout")
    require(not git("status","--porcelain","--untracked-files=all","--","project-record"),"record checkout is dirty")
    m=build(ROOT/"project-record",a.output,a.source_ref,preview_build=a.preview)
    print("HUMAN_RECORD_OK",json.dumps({"generation":m["base"]["generation"],"entries":len(m["entries"]),"pages":len(m["files"]),"source":m["source_sha"]},sort_keys=True))

if __name__=="__main__":main()
