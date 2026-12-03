import json, sys
sys.stdout.reconfigure(encoding="utf8")
f = sys.argv[1]
a = json.load(open(f, encoding="utf8"))
r = a["repositorio"]
print(list(r.keys()))
rules = r.get("reglas", {})
for k in ("CF-01", "CF-05", "CF-06", "CF-07", "CF-12"):
    v = rules.get(k)
    print(k, json.dumps(v, ensure_ascii=False)[:1200])
s = json.dumps(r, ensure_ascii=False)
for n in ["Jerarquico", "DavidsonMacKinnon", "NeweyWest", "Heckit"]:
    print(n, s.count(n))
