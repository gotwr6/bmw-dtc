"""Vertimo vienetai: pavadinimai skaidomi į 'komponentas' ir 'gedimas' dalis,
cilindro numeris pakeičiamas {n}, kad tas pats tekstas nebūtų verčiamas 6 kartus."""
import json, re, sys
segs = json.load(open(sys.argv[1]))
CYL = re.compile(r"(cylinder|Cylinder|cyl\.) ?(\d)")

def tmpl(s):
    return CYL.sub(lambda m: m.group(1) + " {n}", s)

units = []
seen = set()
def add(kind, text):
    t = tmpl(text)
    if (kind, t) not in seen:
        seen.add((kind, t)); units.append({"k": kind, "en": t})

for x in segs:
    k = x["id"][0]
    if k == "t":
        if ":" in x["en"]:
            a, b = x["en"].split(":", 1)
            add("L", a.strip()); add("R", b.strip())
        else:
            add("T", x["en"])
    else:
        add(k, x["en"])
for i, u in enumerate(units):
    u["id"] = f"{u['k']}{i:04d}"
json.dump(units, open(sys.argv[2], "w"), ensure_ascii=False, indent=0)
from collections import Counter
print(len(units), Counter(u["k"] for u in units), sum(len(u["en"].split()) for u in units))
