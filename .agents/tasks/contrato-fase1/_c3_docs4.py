import re
W = r"F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src\docs" + "\\"
STD = "SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir"

def sub1(t, pat, rep, flags=0):
    t2, n = re.subn(pat, rep, t, count=1, flags=flags)
    return t2, n

def nombre(h, antes, firma):
    return f"#### {h} (antes {antes})\\1**Nombre Excel:** `=R.{firma}`"

for rel in ("Contexto/Diccionario_Funciones.md", "Docusaurus/11-diccionario-funciones.md"):
    p = W + rel.replace("/", "\\")
    raw = open(p, "rb").read().decode("utf8")
    eol = "\r\n" if "\r\n" in raw else "\n"
    t = raw.replace("\r\n", "\n")
    cambios = 0
    reglas = [
        (r"#### MR_HECKIT \(Nuevo en v3\.2\)(\s+)\*\*Nombre Excel:\*\* `[^`]*`",
         nombre("Heckit", "MR_HECKIT", f"Heckit({STD}, SetDatosS, SetDatosXSeleccion, NivelAlpha)")),
        (r"#### ST_VAR \(Nuevo en v3\.2\)(\s+)\*\*Nombre Excel:\*\* `[^`]*`",
         nombre("VAR", "ST_VAR", f"VAR({STD}, MaxRezagos, CriterioSel, TipoConst, HorizontePron)")),
        (r"#### ST_ECM \(Nuevo en v3\.2\)(\s+)\*\*Nombre Excel:\*\* `[^`]*`",
         nombre("ECM", "ST_ECM", f"ECM({STD}, MaxRezagos, CriterioSel, NivelCoint, TipoPrueba)")),
        (r"#### AD_ClusteringJerarquico \(Nuevo en v3\.2\)(\s+)\*\*Nombre Excel:\*\* `[^`]*`",
         nombre("Jerarquico", "AD_ClusteringJerarquico", f"Jerarquico({STD}, K, Metodo, Distancia)")),
        (r"#### AD_ACP\.C(\s+)\*\*Nombre Excel:\*\* `[^`]*`",
         nombre("ACP", "AD_ACP.C", "ACP(SetDatosX, Escala, Filtro, TipoOutput, SetDatosPredecir)")),
        (r"\| R\.MR_HECKIT \|", "| R.Heckit |"),
        (r"\| R\.ST_VAR \|", "| R.VAR |"),
        (r"\| R\.ST_ECM \|", "| R.ECM |"),
    ]
    for pat, rep in reglas:
        t, n = sub1(t, pat, rep)
        cambios += n
    # filas nuevas de TipoOutput de ACP
    t, n = sub1(t, r"(\| 12 \| Biplot \|\n)", r"\1| 13 | Tabla completa de salidas |\n| 14 | Informe visual en el Viewer |\n")
    cambios += n
    # entradas de las cuatro funciones nuevas de regresión, después de Heckit
    nuevas = (
        "#### FGLS\n\n"
        f"**Nombre Excel:** `=R.FGLS({STD}, NivelAlpha)`\n\n"
        "**Descripción:** Mínimos cuadrados generalizados factibles (WLS con varianza estimada). TipoOutput: 1 coeficientes FGLS, 2 coeficientes MCO, 3 bondad de ajuste, 4 nota del método.\n\n---\n\n"
        "#### NeweyWest\n\n"
        f"**Nombre Excel:** `=R.NeweyWest({STD}, Rezagos, NivelAlpha)`\n\n"
        "**Descripción:** MCO con errores estándar robustos HAC de Newey-West. TipoOutput: 1 coeficientes HAC, 2 coeficientes MCO, 3 nota.\n\n---\n\n"
        "#### RESET\n\n"
        f"**Nombre Excel:** `=R.RESET({STD}, Potencia, NivelAlpha)`\n\n"
        "**Descripción:** Prueba de especificación RESET de Ramsey. TipoOutput: 1 prueba, 2 modelo base, 3 interpretación.\n\n---\n\n"
        "#### DavidsonMacKinnon\n\n"
        f"**Nombre Excel:** `=R.DavidsonMacKinnon({STD}, SetDatosXB, NivelAlpha)`\n\n"
        "**Descripción:** Prueba J de Davidson-MacKinnon entre dos modelos no anidados (SetDatosX es el modelo A y SetDatosXB el modelo B). TipoOutput: 1 prueba J, 2 comparación de modelos, 3 decisión.\n\n---\n\n"
    )
    m = re.search(r"#### Heckit \(antes MR_HECKIT\).*?\n---\n", t, flags=re.S)
    if m:
        t = t[:m.end()] + "\n" + nuevas + t[m.end():].lstrip("\n")
        cambios += 1
    open(p, "wb").write(t.replace("\n", eol).encode("utf8"))
    print(rel, "cambios:", cambios)
