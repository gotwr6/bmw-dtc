"""Sutvarko N55 eilutes ir išrašo unikalias vertimo atkarpas."""
import json, re, sys

def clean(s):
    s = re.sub(r"(\w)- (\w)", r"\1-\2", s)          # brūkšnelio perkėlimai
    s = re.sub(r"\s+", " ", s).strip(" -")
    return s

def split(s):
    return [clean(p) for p in re.split(r"(?:^|\s)-\s", s) if clean(p)]

rows = json.load(open(sys.argv[1]))
out = {"title": [], "desc": [], "cause": [], "repair": []}
for r in rows:
    for key, vals in [("title", [clean(r["bmw_desc"])]), ("desc", [clean(r["fault_desc"])]),
                      ("cause", split(r["causes"])), ("repair", split(r["repair"]))]:
        for v in vals:
            if v and v not in out[key]:
                out[key].append(v)
segs = [{"id": f"{k[0]}{i:03d}", "en": v} for k, vs in out.items() for i, v in enumerate(vs)]
json.dump(segs, open(sys.argv[2], "w"), ensure_ascii=False, indent=0)
print({k: len(v) for k, v in out.items()}, len(segs))
