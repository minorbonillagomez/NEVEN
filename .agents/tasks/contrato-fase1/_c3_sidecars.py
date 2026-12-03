import json, re, os
D = r"F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src\Install\functions" + "\\"

def pos(name, label, tipo="range", req=False, default=None):
    return {"name": name, "label": label, "type": tipo, "required": req, "default": default}

def yx(extra=None):
    d = {
        "a0": pos("SetDatosY", "Variable dependiente Y (rango con encabezado)", req=True),
        "a1": pos("SetDatosX", "Variables independientes X (rango con encabezado)", req=True),
        "a3": pos("Escala", "Estandarizar variables (0=No, 1=Si)", "boolean", False, 0),
        "a4": pos("Filtro", "Excluir observaciones (0=incluir)"),
    }
    d.update(extra or {})
    return d

def solo_x(label):
    return {
        "a0": pos("SetDatosX", label, req=True),
        "a3": pos("Escala", "Estandarizar variables (0=No, 1=Si)", "boolean", False, 0),
        "a4": pos("Filtro", "Excluir observaciones (0=incluir)"),
    }

def outs(*labels):
    r = [{"id": 0, "label": "Ayuda -- salidas disponibles"}]
    for i, l in enumerate(labels, 1):
        r.append({"id": i, "label": l})
    return r

CFG = {
    "RG_FGLS.json": ("FGLS", "Regresión", yx(),
        outs("Coeficientes FGLS", "Coeficientes MCO (comparación)", "Bondad de ajuste MCO frente a FGLS", "Nota del método y prueba de Breusch-Pagan")),
    "RG_Newey_West.json": ("NeweyWest", "Regresión", yx(),
        outs("Coeficientes con errores estándar HAC Newey-West", "Coeficientes MCO", "Nota del método")),
    "RG_RESET.json": ("RESET", "Regresión", yx(),
        outs("Prueba RESET de Ramsey", "Modelo MCO base", "Interpretación")),
    "RG_Davidson_MacKinnon.json": ("DavidsonMacKinnon", "Regresión",
        yx({"a6": pos("SetDatosXB", "Regresores del modelo B (rango con encabezado)", req=True)}),
        outs("Prueba J de Davidson-MacKinnon (A frente a B y B frente a A)", "Comparación de modelos", "Decisión")),
    "RG_HECKIT.json": ("Heckit", "Regresión",
        yx({"a6": pos("SetDatosS", "Indicador de selección 0/1 (rango con encabezado)", req=True),
            "a7": pos("SetDatosXSeleccion", "Regresores adicionales de selección (opcional)")}),
        outs("Resumen científico del modelo (texto)", "Ecuación de resultado", "Ecuación de selección (Probit)", "Diagnóstico de selección (razón de Mills)", "Resumen del modelo")),
    "ST_ECM.json": ("ECM", "Series de tiempo", solo_x("Series de tiempo (rango con encabezado, mínimo 2 columnas)"),
        outs("Resumen del modelo ECM", "Raíz unitaria (ADF)", "Prueba de cointegración de Johansen", "Términos de corrección de error (ECT)")),
    "ST_VAR.json": ("VAR", "Series de tiempo", solo_x("Series de tiempo (rango con encabezado, mínimo 2 columnas)"),
        outs("Resumen del modelo VAR", "Criterios de selección de rezagos", "Coeficientes", "Pronóstico")),
    "R4XCL-AD-ClusteringJerarquico.json": ("Jerarquico", "Análisis de datos", solo_x("Variables para el agrupamiento (rango con encabezado)"),
        outs("Asignación de clúster por observación", "Resumen de clústeres", "Centroides", "Alturas de fusión")),
}

for fn, (xll, cat, np_, to) in CFG.items():
    raw = open(D + fn, "rb").read()
    t = raw.decode("utf8")
    i = t.index('    "function_name_xll"')
    head = t[:i]
    assert '"nevenx_positions"' not in head and '"tipo_outputs"' not in head, fn
    tail_obj = {"categoria": cat, "function_name_xll": xll, "nevenx_positions": np_, "tipo_outputs": to}
    s = json.dumps(tail_obj, indent=4, ensure_ascii=False)
    s = s[s.index("\n") + 1: s.rindex("}")]   # quitar llaves externas
    s = re.sub(r'^(\s*"[^"]+"): ', r'\1:  ', s, flags=re.M)
    s = s.rstrip() + "\n}\n"
    out = head + s
    out = out.replace("\r\n", "\n").replace("\n", "\r\n")
    open(D + fn, "wb").write(out.encode("utf8"))
    json.loads(out)   # valida
    print("ok", fn, xll)
