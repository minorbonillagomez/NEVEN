import re, os
WT = r"F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1" + "\\"

def edit(rel, pairs=(), regex=()):
    p = WT + rel.replace("/", "\\")
    raw = open(p, "rb").read().decode("utf8")
    eol = "\r\n" if "\r\n" in raw else "\n"
    t = raw.replace("\r\n", "\n")
    for old, new in pairs:
        assert old in t, (rel, old)
        t = t.replace(old, new)
    for pat, rep in regex:
        t, n = re.subn(pat, rep, t)
        assert n > 0, (rel, pat)
    open(p, "wb").write(t.replace("\n", eol).encode("utf8"))
    print("ok", rel)

# --- AGENT_INSTRUCTIONS
edit("src/docs/AGENT_INSTRUCTIONS.md", regex=[(r'=NEVEN\.R\("MR_Quantile",\s*', '=R.MR_Quantile(')])
# --- Docusaurus 09 y 16 (Python)
edit("src/docs/Docusaurus/09-mantenimiento.md", regex=[(r'=NEVEN\.p\("([A-Za-z_]\w*)",\s*', r'=P.\1(')])
edit("src/docs/Docusaurus/16-python-ejemplos.md", regex=[(r'=NEVEN\.p\("([A-Za-z_]\w*)",\s*', r'=P.\1(')])
# --- Docusaurus 21
edit("src/docs/Docusaurus/21-office-addin.md", pairs=[
    ('=NEVEN.R("AD_ACP.C", A1:D20)', '=R.ACP(A1:D20)'),
    ('=NEVEN.R("RG_Lineal.C", A1:D20)', '=R.MR_Lineal(A1:A20, B1:D20)'),
])
# --- Paper
edit("src/docs/Latex/NEVEN_Paper.tex", pairs=[
    ('\\texttt{=NEVEN.r("funcion", datos, "TipoOutput")}', '\\texttt{=R.funcion(datos, TipoOutput)}'),
    ('\\texttt{=NEVEN.j("funcion", datos, "TipoOutput")}', '\\texttt{=J.funcion(datos, TipoOutput)}'),
])
# --- hallazgos de seguridad
edit("src/docs/audit/hallazgos_seguridad.md", regex=[(r'=NEVEN\.j\("JC_Archivos",\s*', '=J.JC_Archivos(')])
# --- Docusaurus 13
edit("src/docs/Docusaurus/13-neven-studio.md", pairs=[
    ('=NEVEN.R("ACP", A1:D20)           Equivale a =NEVEN.R("AD_ACP.C", A1:D20)',
     '=R.ACP(A1:D20)                    Equivale a =R.AD_ACP.C(A1:D20)'),
    ('1. **Dispatcher R:** `C:\\NEVEN\\functions\\R4XCL-0-NevenX.R` → tabla `.neven_aliases`\n2. **Servidor HTTP:** `C:\\NEVEN\\startup\\neven_http_server.py` → diccionario `_function_aliases`\n\nPara agregar un nuevo alias, modificar ambos archivos. Ver guia completa en:\n`C:\\NEVEN\\docs\\agent-context\\ALIASES.md`',
     '1. **Dispatcher R:** `C:\\NEVEN\\functions\\R4XCL-0-NevenX.R` → tabla `.neven_aliases`\n2. **Sidecar de aliases:** `C:\\NEVEN\\functions\\aliases.json` (el servidor HTTP lo lee para el Tab Ayuda)\n\nPara agregar un nuevo alias, modificar ambos archivos. Ver guia completa en:\n`src/docs/CONTRATO_FUNCIONES.md`, seccion 7.'),
])
# --- checklist pre-cambios (agent-context)
edit("src/docs/agent-context/CHECKLIST_PRE_CAMBIOS.md", pairs=[
    ('2. **Servidor HTTP** (`C:\\NEVEN\\startup\\neven_http_server.py`):\n   - Buscar diccionario `_function_aliases` (~línea 1942)\n   - Agregar: `"NombreFuncionReal": ["MiAlias", "OtroAlias"]`',
     '2. **Mapa de aliases** (`C:\\NEVEN\\functions\\aliases.json`):\n   - En `alias_to_function` agregar: `"MiAlias": "NombreFuncionReal"`\n   - En `function_to_aliases` agregar: `"NombreFuncionReal": ["MiAlias", "OtroAlias"]`'),
    ('□ Alias agregado en Python server', '□ Alias agregado en aliases.json (los dos mapas)'),
])
# --- invariantes
edit("src/docs/agent-context/INVARIANTES.md", pairs=[
    ('2. `C:\\NEVEN\\startup\\neven_http_server.py` — diccionario `_function_aliases`',
     '2. `C:\\NEVEN\\functions\\aliases.json` — mapas `alias_to_function` y `function_to_aliases`'),
    ('- El servidor Python muestra el alias en Tab Ayuda', '- El servidor HTTP lee `aliases.json` y muestra el alias en Tab Ayuda'),
    ('### INV-ALIAS-02: Formato inverso R vs Python\n\n**Regla:** El formato de la tabla de aliases es diferente en R y Python.',
     '### INV-ALIAS-02: Formato inverso entre la tabla R y aliases.json\n\n**Regla:** `.neven_aliases` (R) y `alias_to_function` van de alias a función; `function_to_aliases` va de función a lista de aliases.'),
    ('**En Python (función → [aliases]):**\n```python\n_function_aliases = {\n  "AD_ACP.C": ["ACP", "PCA"]\n}\n```',
     '**En aliases.json (función → [aliases]):**\n```json\n"function_to_aliases": {\n  "ACP": ["AD_ACP.C", "PCA"]\n}\n```'),
    ('  "ACP" = "AD_ACP.C",\n  "PCA" = "AD_ACP.C"', '  "AD_ACP.C" = "ACP",\n  "PCA" = "ACP"'),
])
# --- steering del repo
edit(".kiro/steering/neven-pre-cambios.md", pairs=[
    ('2. **Servidor HTTP** (`C:\\NEVEN\\startup\\neven_http_server.py`):\n   - Buscar diccionario `_function_aliases` (~línea 1942)\n   - Agregar: `"NombreFuncionReal": ["MiAlias", "OtroAlias"]`',
     '2. **Mapa de aliases** (`C:\\NEVEN\\functions\\aliases.json`):\n   - En `alias_to_function` agregar: `"MiAlias": "NombreFuncionReal"`\n   - En `function_to_aliases` agregar: `"NombreFuncionReal": ["MiAlias", "OtroAlias"]`'),
])
