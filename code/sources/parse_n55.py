import json, re, sys
import pdfplumber
COLS = ["ecu","hex","dec","bmw_desc","fault_desc","dtc","dtc_desc","component","subcomponent",
        "monitoring","debounce","terminal","voltage","temperature","time","system_test","signal",
        "calculated","causes","repair","mil","program","remarks","perception","breakdown","service"]
rows = []
with pdfplumber.open(sys.argv[1]) as pdf:
    for pg in pdf.pages:
        for tb in pg.extract_tables():
            for r in tb:
                if r and len(r) == 26 and r[1] and r[1].startswith("0x"):
                    rows.append({k: re.sub(r"\s+", " ", (v or "")).strip() for k, v in zip(COLS, r)})
json.dump(rows, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
print(len(rows))
