import yaml
p = r"F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src\docs\ontologia\neven-core\neven-ontology-p2.yaml"
raw = open(p, "rb").read().decode("utf8")
eol = "\r\n" if "\r\n" in raw else "\n"
t = raw.replace("\r\n", "\n")
old = "      Incluye funciones XLL directas (MR_*, AD_*, etc.) y wrappers Studio (*.Studio.R).\n"
assert t.count(old) == 1
new = old + ("      Una sola ubicacion por funcion (contrato unico, Fase 1): el codigo vive solo en\n"
             "      libreria/; Install/functions contiene unicamente sidecars .json y aliases.json.\n"
             "      Referencia: docs/CONTRATO_FUNCIONES.md.\n")
t = t.replace(old, new)
yaml.safe_load(t)
open(p, "wb").write(t.replace("\n", eol).encode("utf8"))
print("ok")
