import json
j=json.load(open(r"F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\contrato-unico\linea-base.json",encoding="utf8"))["repositorio"]
print(j["conteo_funciones"])
for k,v in j["firmas"].items(): print(k, v.get("posicion_tipooutput"))