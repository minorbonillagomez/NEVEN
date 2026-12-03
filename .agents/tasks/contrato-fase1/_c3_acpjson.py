import json
p = r"F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src\Install\functions\R4XCL-AD-ACP.json"
t = open(p, "rb").read().decode("utf8")
old = '    "function_name_xll":  "AD_ACP.C",'
assert old in t
t = t.replace(old, '    "categoria":  "Análisis de datos",\r\n    "function_name_xll":  "ACP",', 1)
old2 = '''                             "label":  "Metricas estructuradas (Seccion, Parametro, Metrica, Valor)"\r\n                         }\r\n                     ]'''
assert old2 in t
new2 = '''                             "label":  "Metricas estructuradas (Seccion, Parametro, Metrica, Valor)"\r\n                         },\r\n                         {\r\n                             "id":  14,\r\n                             "label":  "Informe visual en el Viewer (varianza explicada por componente)"\r\n                         }\r\n                     ]'''
t = t.replace(old2, new2, 1)
json.loads(t)
open(p, "wb").write(t.encode("utf8"))
print("ok")
