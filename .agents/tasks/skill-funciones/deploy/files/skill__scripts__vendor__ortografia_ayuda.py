#!/usr/bin/env python3
"""Ortografia de los textos de ayuda del cuadro 'Argumentos de funcion' de Excel.
Lista corta de palabras comunes que en espanol llevan tilde o enie. Si una de ellas aparece sin tilde en la
ayuda visible (descripcion de la funcion o de un argumento) el simulador de registro lo reporta como hallazgo
`palabra_sin_tilde`. Tambien se reportan las palabras terminadas en -cion o -sion (siempre llevan tilde en
singular) y los signos de interrogacion o exclamacion sin su signo de apertura.
El archivo es UTF-8 sin BOM."""
import re
import unicodedata

# palabra sin tilde (minuscula) -> forma correcta
PALABRAS = {
    "algebra": "álgebra", "analisis": "análisis", "arbol": "árbol", "arboles": "árboles", "armonico": "armónico",
    "asignacion": "asignación", "atipicos": "atípicos", "aun": "aún", "aurea": "áurea", "basica": "básica",
    "basicas": "básicas", "basico": "básico", "basicos": "básicos", "biseccion": "bisección", "calculo": "cálculo",
    "calculos": "cálculos", "caracter": "carácter", "categoria": "categoría", "categorias": "categorías",
    "categorica": "categórica", "categoricas": "categóricas", "categorico": "categórico", "categoricos": "categóricos",
    "cientifica": "científica", "codigo": "código", "codigos": "códigos", "condicion": "condición",
    "confusion": "confusión", "correlacion": "correlación", "critico": "crítico", "criticos": "críticos",
    "cuadratica": "cuadrática", "decision": "decisión", "descripcion": "descripción",
    "diagnostico": "diagnóstico", "estadistica": "estadística", "estadisticas": "estadísticas",
    "estadistico": "estadístico", "estadisticos": "estadísticos", "estan": "están", "estandar": "estándar",
    "espanol": "español", "explicito": "explícito", "formula": "fórmula", "formulas": "fórmulas", "funcion": "función",
    # 'grafica'/'graficas' no van en la lista: tambien son el verbo graficar, que no lleva tilde
    "grafico": "gráfico", "graficos": "gráficos", "hipotesis": "hipótesis",
    "indice": "índice", "indices": "índices", "ingles": "inglés", "interes": "interés", "jerarquico": "jerárquico",
    "lexicas": "léxicas", "linea": "línea", "lineas": "líneas", "logistica": "logística", "maquinas": "máquinas",
    "mas": "más", "matematica": "matemática", "matematicas": "matemáticas", "maxima": "máxima", "maximo": "máximo",
    "metodo": "método", "metodos": "métodos", "metrica": "métrica", "metricas": "métricas", "minima": "mínima",
    "minimo": "mínimo", "minimos": "mínimos", "modulo": "módulo", "modulos": "módulos", "movil": "móvil",
    "multiple": "múltiple", "numerica": "numérica", "numericas": "numéricas", "numerico": "numérico",
    "numericos": "numéricos", "numero": "número", "numeros": "números", "pagina": "página", "pais": "país",
    "paises": "países", "parametrica": "paramétrica", "parametro": "parámetro", "parametros": "parámetros",
    "periodo": "período", "periodos": "períodos", "precision": "precisión", "prediccion": "predicción",
    "pronostico": "pronóstico", "pronosticos": "pronósticos", "raiz": "raíz",
    "raices": "raíces", "regresion": "regresión", "rapido": "rápido", "segun": "según", "tambien": "también",
    "tecnica": "técnica", "tecnicas": "técnicas", "terminos": "términos", "titulo": "título", "titulos": "títulos",
    "ultima": "última", "ultimo": "último", "unica": "única", "unicas": "únicas", "unico": "único", "unicos": "únicos",
    "util": "útil", "vacio": "vacío", "valido": "válido", "validos": "válidos",
    "simetrica": "simétrica", "simetrico": "simétrico", "area": "área", "areas": "áreas", "circulo": "círculo",
    "circulos": "círculos", "jerarquia": "jerarquía", "jerarquias": "jerarquías", "endogena": "endógena",
    "endogenas": "endógenas", "exogena": "exógena", "exogenas": "exógenas", "euclidea": "euclídea",
    "optimo": "óptimo", "optima": "óptima", "rapida": "rápida", "rapidas": "rápidas", "rapidos": "rápidos",
    "geometrica": "geométrica", "geometrico": "geométrico", "aritmetica": "aritmética", "teorica": "teórica",
    "dinamica": "dinámica", "automatica": "automática", "automatico": "automático", "ciclica": "cíclica",
    "estocastico": "estocástico", "polinomica": "polinómica", "semantica": "semántica", "analitica": "analítica",
    "analitico": "analítico", "dia": "día", "dias": "días", "limites": "límites", "ordenes": "órdenes",
    "ademas": "además", "despues": "después", "evalua": "evalúa", "situa": "sitúa", "actua": "actúa",
}
PALABRAS["version"] = "versión"
# Cada -cion/-sion en singular lleva tilde (-ciones/-siones no). No hay excepciones conocidas en la ayuda.
SUFIJO = re.compile(r"[A-Za-z]{3,}(?:cion|sion)", re.I)
EXCEPCIONES = {"regression", "session"}  # palabras inglesas que aparecen en la ayuda (p. ej. SVM regression)
# Palabras que solo llevan tilde segun el contexto: 'esta instalado' (verbo) y 'SI' (afirmacion en mayusculas)
CONTEXTO = [
    (re.compile(r"\b[Ee]sta (?=(?:instalad|disponible|definid|vaci|activ))\w+"), "está + participio"),
    (re.compile(r"\bSI\b"), "SÍ"),
]
_PALABRA = re.compile(r"[A-Za-z]+")


def _sin_tildes(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def palabras_sin_tilde(texto):
    """Devuelve [(palabra_encontrada, forma_correcta)] para las palabras ASCII que deberian llevar tilde."""
    out = []
    for m in _PALABRA.finditer(texto or ""):
        w = m.group(0)
        # una letra acentuada pegada a la palabra (p. ej. 'funci' + 'ó') ya la hace distinta
        a, b = m.start(), m.end()
        if (a > 0 and texto[a - 1].isalpha()) or (b < len(texto) and texto[b].isalpha()):
            continue
        k = w.lower()
        if k in PALABRAS:
            out.append((w, PALABRAS[k]))
        elif SUFIJO.fullmatch(w) and k not in EXCEPCIONES:
            out.append((w, k[:-4] + ("ción" if k.endswith("cion") else "sión")))
    for m in CONTEXTO:
        for hit in m[0].finditer(texto or ""):
            out.append((hit.group(0), m[1]))
    return out


def signos_sin_apertura(texto):
    """Lista los '?' y '!' que no tienen su signo de apertura en el mismo texto."""
    t = texto or ""
    out = []
    if t.count("?") > t.count("¿"):
        out.append("?")
    if t.count("!") > t.count("¡"):
        out.append("!")
    return out
