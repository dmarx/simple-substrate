"""Read normalized legacy declarations; do not implement a second YAML reader."""
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
import json


def condition(value):
    return asdict(value) if value is not None else None


def normalize(root):
    from luria.config import load
    root=Path(root).resolve()
    cfg=load(root)
    result={}
    for name,s in cfg.schemes.items():
        fields={}
        for v in s.vocabularies:
            fields[v.field]={"kind":"vocabulary","label":v.label,"blurb":v.blurb,
                "many":v.many,"required":v.required,"closed":v.closed,"terms":v.values_by_name,
                "default":v.default,"source":v.source,
                "required_when":condition(v.required_when),"forbidden_when":condition(v.forbidden_when)}
        for v in s.plain_fields:
            fields[v.field]={"kind":v.type or "text","label":v.label,"blurb":v.blurb,
                "many":v.many,"required":v.required,"unique":v.unique,"default":v.default,
                "min":v.min,"max":v.max,"required_when":condition(v.required_when),
                "forbidden_when":condition(v.forbidden_when)}
        for v in s.references:
            fields[v.field]={"kind":"reference","label":v.label,"blurb":v.blurb,
                "targets":list(v.scheme),"many":v.many,"required":v.required,
                "derived":v.derived,"converse":v.converse,"invariant":v.invariant,
                "explain":v.explain,"required_when":condition(v.required_when),
                "forbidden_when":condition(v.forbidden_when)}
        result[name]={"title":s.title,"blurb":s.blurb,"active":s.active,"axis":s.axis,
            "successor":s.successor,"retires_on":s.retires_on,"also_citable":s.also_citable,
            "requires":s.requires,"field_groups":[asdict(v) for v in s.field_groups],
            "tag_groups":[asdict(v) for v in s.tag_groups],"derived":repr(s.derived),"fields":fields}
    # JSON round-trip normalizes tuples and any YAML date-valued descriptions.
    return json.loads(json.dumps({"source_sha256":sha256((root/"luria.yaml").read_bytes()).hexdigest(),
       "schemes":result,"views":{n:{"template":str(v.template).replace(str(root)+"/",""),
          "each":v.each,"pin":v.pin} for n,v in cfg.views.items()},
       "patterns":sorted(cfg.patterns),"chains":sorted(cfg.chains),
       "lint":{"fail_on":cfg.fail_on,"mute":cfg.mute,"baseline":cfg.baseline}},
       default=str))
