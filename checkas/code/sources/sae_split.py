"""Skaido SAE pavadinimą į komponentą, gedimo tipą ir kvalifikatorius (eilė, jutiklis)."""
import re
SUF = ["Circuit Range/Performance", "Circuit Intermittent/Erratic", "Circuit Intermittent",
       "Circuit/Open", "Circuit Low", "Circuit High", "Range/Performance", "Intermittent/Erratic",
       "Circuit Open", "Circuit Malfunction", "Range/Performance Problem", "Stuck Open", "Stuck Closed",
       "Stuck On", "Stuck Off", "Too High", "Too Low", "Circuit", "Performance", "Low", "High",
       "Malfunction", "Intermittent", "Signal"]
SUF = sorted(SUF, key=len, reverse=True)
QUAL = re.compile(r"\s*(?:\(|,|-|–)?\s*((?:Bank|Sensor) \d(?: Sensor \d)?)\)?\s*$")

def split(title):
    t = re.sub(r"\s+", " ", title.strip())
    quals = []
    while True:
        m = QUAL.search(t)
        if not m:
            break
        quals.insert(0, m.group(1)); t = t[:m.start()].strip(" -–,")
    suf = ""
    for s in SUF:
        if t.endswith(" " + s):
            suf = s; t = t[: -len(s)].strip(" -–,"); break
    return t, suf, quals
