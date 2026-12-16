# -*- coding: utf-8 -*-
"""
test_skill_neven_crear_funcion.py - Pruebas del SKILL src/skills/neven-crear-funcion.
Ejecutar con:
    python -m pytest src/tests/test_skill_neven_crear_funcion.py -q
Comprueba el formato Agent Skills (https://agentskills.io/specification), que los enlaces
relativos existan, que las copias de scripts/vendor sean exactas, que los ejemplos y plantillas
cumplan las reglas de archivo del contrato y que los scripts no puedan escribir fuera de un
directorio temporal. No usa Excel; la prueba con motores solo corre si R y C:\\NEVEN existen.
"""
import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(AQUI)
SKILL = os.path.join(SRC, "skills", "neven-crear-funcion")
SCRIPTS = os.path.join(SKILL, "scripts")
VENDOR = os.path.join(SCRIPTS, "vendor")
EJEMPLOS = os.path.join(SKILL, "assets", "ejemplos")
PLANTILLAS = os.path.join(SKILL, "assets", "plantillas")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, VENDOR)

CATEGORIAS = [
    "Análisis de datos", "Regresión", "Series de tiempo", "Álgebra lineal", "Cálculo numérico",
    "Ecuaciones diferenciales", "Optimización", "Aprendizaje automático", "Manejo de datos",
    "Gráficos y mapas", "Probabilidad y simulación", "Minería de texto", "Sistema y utilidades", "Ejemplos",
]
# copia en scripts/vendor -> original en el repositorio (relativo a src/)
ORIGENES = {
    "neven_lint.py": os.path.join("scripts", "neven_lint.py"),
    "neven_lint_allowlist.json": os.path.join("scripts", "neven_lint_allowlist.json"),
    "simular_registro.py": os.path.join("scripts", "simular_registro.py"),
    "listar_funciones_excel.py": os.path.join("scripts", "listar_funciones_excel.py"),
    "ortografia_ayuda.py": os.path.join("scripts", "ortografia_ayuda.py"),
    "excel_visibility.h": os.path.join("Core", "include", "excel_visibility.h"),
    "registro_reglas.json": os.path.join("tests", "data", "registro_reglas.json"),
}


def leer(ruta):
    with open(ruta, encoding="utf-8") as f:
        return f.read()


def sha(ruta):
    with open(ruta, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def frontmatter(texto):
    """Parser mínimo del frontmatter: claves de primer nivel y un mapa `metadata`."""
    m = re.match(r"^---\n(.*?)\n---\n", texto.replace("\r\n", "\n"), flags=re.S)
    assert m, "SKILL.md debe empezar con un bloque --- ... ---"
    datos, meta, en_meta = {}, {}, False
    for ln in m.group(1).split("\n"):
        if re.match(r"^\s+\S", ln) and en_meta:
            k, v = ln.strip().split(":", 1)
            meta[k.strip()] = v.strip()
            continue
        en_meta = False
        k, _, v = ln.partition(":")
        k, v = k.strip(), v.strip()
        if k == "metadata" and not v:
            en_meta = True
            datos["metadata"] = meta
        else:
            datos[k] = v
    return datos


class TestFormatoAgentSkills(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.texto = leer(os.path.join(SKILL, "SKILL.md"))
        cls.fm = frontmatter(cls.texto)

    def test_name_igual_a_la_carpeta_y_valido(self):
        n = self.fm["name"]
        self.assertEqual(n, os.path.basename(SKILL))
        self.assertTrue(1 <= len(n) <= 64)
        self.assertRegex(n, r"^[a-z0-9]+(-[a-z0-9]+)*$")

    def test_description_y_compatibility(self):
        self.assertTrue(1 <= len(self.fm["description"]) <= 1024, len(self.fm["description"]))
        self.assertTrue(1 <= len(self.fm["compatibility"]) <= 500, len(self.fm["compatibility"]))

    def test_solo_campos_de_la_especificacion(self):
        permitidos = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
        self.assertLessEqual(set(self.fm), permitidos)
        for k, v in self.fm["metadata"].items():
            self.assertTrue(v.startswith('"') and v.endswith('"'), "metadata.%s debe ser texto entre comillas" % k)

    def test_menos_de_500_lineas(self):
        self.assertLess(len(self.texto.splitlines()), 500)

    def test_estructura_de_carpetas(self):
        for sub in ("references", "scripts", "assets"):
            self.assertTrue(os.path.isdir(os.path.join(SKILL, sub)), sub)
        for r in ("contrato.md", "motores.md", "librerias.md", "excel.md", "sidecar.md"):
            self.assertTrue(os.path.isfile(os.path.join(SKILL, "references", r)), r)

    def test_enlaces_relativos_existen(self):
        rx = re.compile(r"\b((?:references|assets|scripts)/[A-Za-z0-9_./\-]+)")
        faltan = []
        for raiz, _, archivos in os.walk(SKILL):
            if os.sep + "vendor" in raiz or "__pycache__" in raiz:
                continue
            for n in archivos:
                if not n.endswith(".md"):
                    continue
                texto = leer(os.path.join(raiz, n))
                for m in rx.finditer(texto):
                    ruta = m.group(1).rstrip(".,;:)")
                    if texto[m.end():m.end() + 1] in ("<", "*") or "*" in ruta:
                        continue  # marcador de posición, como Plantilla.<ext>, o comodín
                    if not os.path.exists(os.path.join(SKILL, ruta.replace("/", os.sep))):
                        faltan.append("%s -> %s" % (n, ruta))
        self.assertEqual(faltan, [])

    def test_los_seis_limites_y_los_nueve_pasos(self):
        self.assertIn("## Límites", self.texto)
        for i in range(1, 10):
            self.assertRegex(self.texto, r"### %d\. " % i)
        for frase in ("C:\\NEVEN\\functions", "R.Instalar", "CF-15", "CF-08", "verificar_funcion.py",
                      "evaluar_entorno.py", "reiniciar", "cerrar Excel", "referencia"):
            self.assertIn(frase, self.texto, frase)


class TestCopiasVendor(unittest.TestCase):
    def test_hash_igual_al_original(self):
        for copia, rel in ORIGENES.items():
            original = os.path.join(SRC, rel)
            if not os.path.isfile(original):
                self.skipTest("no está el original %s" % rel)
            self.assertEqual(sha(os.path.join(VENDOR, copia)), sha(original), copia + " cambió: volver a copiar")

    def test_leeme_lista_los_hash(self):
        leeme = leer(os.path.join(VENDOR, "LEEME.md"))
        for copia in ORIGENES:
            self.assertIn(sha(os.path.join(VENDOR, copia)), leeme, copia)


class TestEjemplosYPlantillas(unittest.TestCase):
    def archivos(self):
        for base in (EJEMPLOS, PLANTILLAS):
            for raiz, _, nombres in os.walk(base):
                for n in nombres:
                    yield os.path.join(raiz, n)

    def test_R_ascii_sin_bom(self):
        for p in self.archivos():
            if p.lower().endswith(".r"):
                b = open(p, "rb").read()
                self.assertFalse(b.startswith(b"\xef\xbb\xbf"), p + " tiene BOM")
                self.assertTrue(all(c < 128 for c in b), p + " tiene bytes fuera de ASCII")
                self.assertEqual(b.count(b"{"), b.count(b"}"), p + " llaves sin balancear")

    def test_sin_bom_en_utf8(self):
        for p in self.archivos():
            if p.lower().endswith((".jl", ".py", ".json", ".md")):
                self.assertFalse(open(p, "rb").read().startswith(b"\xef\xbb\xbf"), p)

    def test_python_compila(self):
        for p in self.archivos():
            if p.lower().endswith(".py"):
                ast.parse(leer(p), filename=p)

    def test_julia_solo_paquetes_permitidos(self):
        import neven_lint
        for p in self.archivos():
            if p.lower().endswith(".jl"):
                usados = neven_lint.jl_paquetes(open(p, "rb").read())
                self.assertLessEqual(usados, neven_lint.JL_PAQUETES_PERMITIDOS, p)

    def test_R_sin_library_en_el_nivel_superior(self):
        for p in self.archivos():
            if p.lower().endswith(".r") and os.path.basename(p).startswith(("usr_", "Plantilla")):
                for ln in leer(p).splitlines():
                    self.assertNotRegex(ln, r"^(suppressPackageStartupMessages\(\s*)?(library|require)\(", p)

    def test_sidecars_validos(self):
        usados = set()
        for p in self.archivos():
            if not (p.lower().endswith(".json") and os.path.basename(p).startswith("UC_")):
                continue
            d = json.loads(leer(p))
            stem = os.path.splitext(os.path.basename(p))[0]
            self.assertEqual(d["id"], stem)
            self.assertNotIn(d["id"], usados)
            usados.add(d["id"])
            self.assertEqual((d["family"], d["family_label"]), ("UC", "Mis Funciones"))
            self.assertIn(d["categoria"], CATEGORIAS)
            self.assertEqual(d["file"], os.path.basename(d["file"]))
            self.assertEqual(d["function_name"], d["function_name_xll"])
            self.assertEqual(d["tipo_outputs"][0]["id"], 0)
            self.assertNotIn("nevenx_positions", d)
            codigo = os.path.join(os.path.dirname(p), d["file"])
            if "ejemplos" in p:
                self.assertTrue(os.path.isfile(codigo), codigo)
            else:  # plantillas: el código se llama Plantilla.<ext>
                self.assertTrue(os.path.isfile(os.path.join(os.path.dirname(p), "Plantilla" + os.path.splitext(d["file"])[1])))
            self.assertRegex(d["function_name_xll"], r"^[A-Z][A-Za-z0-9]*$")
            if os.path.isfile(codigo):
                txt = leer(codigo)
                nombre = d["function_name_xll"]
                self.assertTrue(re.search(r"^%s\s*<-\s*function" % nombre, txt, re.M) or
                                re.search(r"^function %s\(" % nombre, txt, re.M) or
                                re.search(r"^def %s\(" % nombre, txt, re.M), "%s no define %s" % (codigo, nombre))

    def test_ejemplos_tienen_prueba_y_referencia(self):
        for carpeta, prueba in (("resolver-edo", "probar_ResolverEDO.jl"), ("regresion-boxcox", "probar_RegresionBoxCox.R")):
            for n in (prueba, "referencia.md"):
                self.assertTrue(os.path.isfile(os.path.join(EJEMPLOS, carpeta, n)), n)
        self.assertTrue(os.path.isfile(os.path.join(EJEMPLOS, "README.md")))


class TestSeguridadDelSkill(unittest.TestCase):
    def test_instrucciones_no_escriben_en_neven_salvo_la_copia_de_dos_archivos(self):
        cmdlets = re.compile(r"""(Copy-Item|Remove-Item|Set-Content|Out-File|Add-Content|Move-Item|Rename-Item|\b(?:del|rm)\s+["']?C:)""", re.I)
        for raiz, _, nombres in os.walk(SKILL):
            if "__pycache__" in raiz:
                continue
            for n in nombres:
                if not n.lower().endswith((".md", ".ps1")):
                    continue
                for i, ln in enumerate(leer(os.path.join(raiz, n)).splitlines(), 1):
                    if "C:\\NEVEN" in ln and cmdlets.search(ln) and "Copy-Item" not in ln:
                        self.fail("%s:%d escribe o borra en C:\\NEVEN: %s" % (n, i, ln.strip()))

    def test_scripts_propios_no_escriben_fuera_de_temporales(self):
        prohibido = re.compile(r"""open\([^)]*,\s*['"][wax]b?\+?['"]|shutil\.rmtree|os\.remove|os\.unlink|os\.rename|os\.replace|\.write_text|\.write_bytes""")
        for n in ("evaluar_entorno.py", "verificar_funcion.py"):
            texto = leer(os.path.join(SCRIPTS, n))
            self.assertIsNone(prohibido.search(texto), n)
            for red in ("import urllib", "import requests", "import socket", "from urllib", "http.client"):
                self.assertNotIn(red, texto, n)
        # la única escritura de verificar_funcion.py es copiar al espejo temporal
        v = leer(os.path.join(SCRIPTS, "verificar_funcion.py"))
        self.assertIn("tempfile.TemporaryDirectory", v)

    def test_evaluar_entorno_lee_solo_claves_permitidas_del_config(self):
        texto = leer(os.path.join(SCRIPTS, "evaluar_entorno.py"))
        self.assertIn('nodo = json.load(f).get("NEVEN", {})', texto)
        for prohibida in ("ai_profiles", "db_connections", "api_key", "password"):
            self.assertNotIn(prohibida, texto)


class TestEvaluarEntorno(unittest.TestCase):
    def test_paquetes_con_formato_valido(self):
        import evaluar_entorno as ee
        r = ee.parsear_paquetes(["R:MASS,car", "J:DataFrames", "P:numpy,scikit-learn"])
        self.assertEqual(r, {"R": ["MASS", "car"], "J": ["DataFrames"], "P": ["numpy", "scikit-learn"]})

    def test_rechaza_inyeccion_en_nombres(self):
        import evaluar_entorno as ee
        for malo in ("R:x);system('calc'", "J:A;rm(", "P:os;import os", "R:a b", "X:foo", "sinmotor", "J:A\"B"):
            with self.assertRaises(ValueError, msg=malo):
                ee.parsear_paquetes([malo])

    def test_lista_cf15_incluye_stdlib_y_entorno(self):
        import evaluar_entorno as ee
        for p in ("LinearAlgebra", "Statistics", "DataFrames", "Distributions"):
            self.assertIn(p, ee.JL_PERMITIDOS)
        for p in ("DifferentialEquations", "Optim", "GLM"):
            self.assertNotIn(p, ee.JL_PERMITIDOS)

    def test_config_inexistente_usa_valores_por_defecto(self):
        import evaluar_entorno as ee
        with tempfile.TemporaryDirectory() as d:
            cfg, aviso = ee.leer_config(d)
            self.assertIsNotNone(aviso)
            self.assertEqual(cfg["functionsDirectory"], os.path.join(d, "functions"))

    def test_config_no_filtra_credenciales(self):
        import evaluar_entorno as ee
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "neven-config.json"), "w", encoding="utf-8") as f:
                json.dump({"ai_profiles": [{"api_key": "SECRETO"}], "NEVEN": {"functionsDirectory": "X:\\f",
                           "R": {"home": "R1"}, "Julia": {"home": "J1"}, "Python": {"home": "P1"}, "token": "SECRETO"}}, f)
            cfg, aviso = ee.leer_config(d)
            self.assertIsNone(aviso)
            self.assertEqual(cfg, {"functionsDirectory": "X:\\f", "R": "R1", "Julia": "J1", "Python": "P1"})
            self.assertNotIn("SECRETO", json.dumps(cfg))


class TestVerificarFuncion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import verificar_funcion as vf
        cls.vf = vf

    def base_falsa(self, d):
        os.makedirs(os.path.join(d, "functions"))
        with open(os.path.join(d, "functions", "R4XCL-X.R"), "w", encoding="utf-8") as f:
            f.write('Existente <- function(SetDatosX) 1\n')
        with open(os.path.join(d, "functions", "aliases.json"), "w", encoding="utf-8") as f:
            json.dump({"alias_to_function": {"ViejoAlias": "Existente"}}, f)
        return d

    def test_nombre_libre_ocupado_y_no_valido(self):
        with tempfile.TemporaryDirectory() as d:
            self.base_falsa(d)
            self.assertEqual(self.vf.comprobar_nombre("Nueva", d), 0)
            self.assertEqual(self.vf.comprobar_nombre("existente", d), 1)  # sin distinguir mayúsculas
            self.assertEqual(self.vf.comprobar_nombre("ViejoAlias", d), 1)
            self.assertEqual(self.vf.comprobar_nombre("mi_funcion", d), 1)
            self.assertEqual(self.vf.comprobar_nombre("MR_Algo", d), 1)

    def revisar(self, nombre, texto):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, nombre), "w", encoding="utf-8") as f:
                f.write(texto)
            errores = []
            self.vf.revisar_seguridad(d, [nombre], errores)
            return errores

    def test_seguridad_detecta_lo_prohibido(self):
        casos = [
            ("a.R", 'f <- function(x) system("dir")'),
            ("a.R", 'f <- function(x) eval(parse(text = x))'),
            ("a.R", 'f <- function(x) download.file("http://x", "y")'),
            ("a.R", 'f <- function(x) writeLines("a", "b.txt")'),
            ("a.R", 'f <- function(x) readLines("neven-config.json")'),
            ("a.jl", 'f(x) = eval(Meta.parse(x))'),
            ("a.jl", 'using Pkg\nPkg.add("X")'),
            ("a.jl", 'f(x) = open("a.txt")'),
            ("a.py", 'import subprocess\nsubprocess.run(["calc"])'),
            ("a.py", 'def f(x):\n    return open("a.txt").read()'),
            ("a.py", 'import urllib.request'),
        ]
        for nombre, texto in casos:
            self.assertTrue(self.revisar(nombre, texto), texto)

    def test_seguridad_ignora_comentarios_y_cadenas(self):
        self.assertEqual(self.revisar("a.R", '# system("dir")\nf <- function(x) "usa system( solo como texto"'), [])
        self.assertEqual(self.revisar("a.py", '"""Doc: subprocess y open( en texto."""\ndef f(x):\n    return 1  # eval(x)\n'), [])
        self.assertEqual(self.revisar("a.jl", '# eval(x)\nf(x) = x + 1\n'), [])

    def test_plantillas_no_tienen_hallazgos_de_seguridad(self):
        for n in ("Plantilla.R", "Plantilla.jl", "Plantilla.py"):
            errores = []
            self.vf.revisar_seguridad(PLANTILLAS, [n], errores)
            self.assertEqual(errores, [], n)
        for carpeta, n in (("resolver-edo", "usr_ResolverEDO.jl"), ("regresion-boxcox", "usr_RegresionBoxCox.R")):
            errores = []
            self.vf.revisar_seguridad(os.path.join(EJEMPLOS, carpeta), [n], errores)
            self.assertEqual(errores, [], n)

    def test_clasificar_ignora_pruebas_y_documentos(self):
        with tempfile.TemporaryDirectory() as d:
            for n in ("usr_A.R", "probar_A.R", "prueba_A.jl", "UC_A_R.json", "aliases.json", "referencia.md"):
                open(os.path.join(d, n), "w").close()
            self.assertEqual(self.vf.clasificar(d), (["usr_A.R"], ["UC_A_R.json"]))

    def test_categoria_inexistente_y_sidecar_con_nevenx_se_rechazan(self):
        with tempfile.TemporaryDirectory() as d:
            sc = {"id": "UC_A_R", "name": "A", "description": "d", "languages": ["r"], "function_name_xll": "A",
                  "file": "usr_A.R", "categoria": "Inventada", "tipo_outputs": [{"id": 0, "label": "x"}],
                  "nevenx_positions": {}}
            with open(os.path.join(d, "UC_A_R.json"), "w", encoding="utf-8") as f:
                json.dump(sc, f)
            errores = []
            self.vf.revisar_sidecars(d, ["UC_A_R.json"], [{"motor": "R", "name": "A"}], ["usr_A.R"], {}, errores)
            codigos = [c for c, _ in errores]
            self.assertIn("CATEGORIA", codigos)
            self.assertTrue(any("nevenx_positions" in m for _, m in errores))

    def test_id_repetido_se_rechaza(self):
        with tempfile.TemporaryDirectory() as d:
            sc = {"id": "UC_A_R", "name": "A", "description": "d", "languages": ["r"], "function_name_xll": "A",
                  "file": "usr_A.R", "categoria": "Ejemplos", "tipo_outputs": [{"id": 0, "label": "x"}]}
            with open(os.path.join(d, "UC_A_R.json"), "w", encoding="utf-8") as f:
                json.dump(sc, f)
            errores = []
            self.vf.revisar_sidecars(d, ["UC_A_R.json"], [{"motor": "R", "name": "A"}], ["usr_A.R"], {"UC_A_R": "otro.json"}, errores)
            self.assertTrue(any("ya existe" in m for _, m in errores))

    @unittest.skipUnless(os.path.isdir(r"C:\NEVEN\functions") and shutil.which("Rscript") or
                         os.path.isfile(r"C:\Program Files\R\R-4.6.1\bin\Rscript.exe"),
                         "requiere C:\\NEVEN y R (prueba de integración)")
    def test_integracion_plantilla_R_cumple_y_una_rota_no(self):
        with tempfile.TemporaryDirectory() as d:
            bien = os.path.join(d, "bien")
            os.makedirs(bien)
            shutil.copyfile(os.path.join(PLANTILLAS, "Plantilla.R"), os.path.join(bien, "usr_Plantilla.R"))
            shutil.copyfile(os.path.join(PLANTILLAS, "UC_Plantilla_R.json"), os.path.join(bien, "UC_Plantilla_R.json"))
            res = self.vf.verificar(bien, r"C:\NEVEN", ["R"])
            self.assertEqual(res["errores"], [])
            self.assertEqual(res["categorias"]["R.Plantilla"], "Análisis de datos")
            mal = os.path.join(d, "mal")
            os.makedirs(mal)
            codigo = leer(os.path.join(PLANTILLAS, "Plantilla.R")).replace("Plantilla", "PlantillaRota")
            codigo = "library(MASS)\n" + codigo.replace("Decimales = 4", "a = 4").replace("Decimales        =", "a                =")
            with open(os.path.join(mal, "usr_PlantillaRota.R"), "w", encoding="utf-8", newline="\n") as f:
                f.write(codigo)
            sc = leer(os.path.join(PLANTILLAS, "UC_Plantilla_R.json")).replace("Plantilla", "PlantillaRota")
            with open(os.path.join(mal, "UC_PlantillaRota_R.json"), "w", encoding="utf-8", newline="\n") as f:
                f.write(sc)
            res = self.vf.verificar(mal, r"C:\NEVEN", ["R"])
            codigos = {c for c, _ in res["errores"]}
            self.assertIn("CF-08", codigos)
            self.assertIn("CF-17", codigos)


if __name__ == "__main__":
    unittest.main()
