import os
R = r"F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src" + "\\"
AVISO = ("\n> **Documento sustituido.** La referencia vigente para agregar funciones, aliases y sidecars es "
         "`src/docs/CONTRATO_FUNCIONES.md` (forma `Motor.Procedimiento`). "
         "Esta copia solo conserva la parte de Data Lab (`.Studio.R`); no se mantiene su sección de aliases.\n")
for rel in ("docs/COMO_AGREGAR_FUNCIONES.md", "docs/agent-context/COMO_AGREGAR_FUNCIONES.md", "Install/functions/COMO_AGREGAR_FUNCIONES.md"):
    p = R + rel.replace("/", "\\")
    raw = open(p, "rb").read().decode("utf8")
    eol = "\r\n" if "\r\n" in raw else "\n"
    t = raw.replace("\r\n", "\n")
    i = t.find("## Aliases")
    if i >= 0:
        t = t[:i] + "## Aliases\n\nVer la sección 7 de `CONTRATO_FUNCIONES.md`.\n"
    first, rest = t.split("\n", 1)
    t = first + "\n" + AVISO + rest
    t = t.replace("\n", eol)
    open(p, "wb").write(t.encode("utf8"))
    print("ok", rel, len(t.splitlines()))
