import os, re, sys
sys.stdout.reconfigure(encoding="utf8")
root = r"F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1"
files = """src/docs/AGENT_INSTRUCTIONS.md
src/docs/COMO_AGREGAR_FUNCIONES.md
src/docs/Docusaurus/09-mantenimiento.md
src/docs/Docusaurus/13-neven-studio.md
src/docs/Docusaurus/16-python-ejemplos.md
src/docs/Docusaurus/21-office-addin.md
src/docs/Latex/NEVEN_Paper.tex
src/docs/SIDECAR_FORMAT.md
src/docs/agent-context/ALIASES.md
src/docs/agent-context/CHECKLIST_PRE_CAMBIOS.md
src/docs/agent-context/COMO_AGREGAR_FUNCIONES.md
src/docs/agent-context/INVARIANTES.md
src/docs/audit/hallazgos_seguridad.md
src/libreria/R/R4XCL-0-NevenX.R""".split()
rx = re.compile(r"NEVEN\.[rjpRJP]\(\s*\"[A-Za-z_][\w.]*\"\s*,|_function_aliases")
for f in files:
    t = open(os.path.join(root, f), "rb").read().decode("utf8", "replace")
    for i, line in enumerate(t.splitlines(), 1):
        if rx.search(line):
            print(f"{f}:{i}: {line.strip()[:170]}")
