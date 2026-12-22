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


def julia_del_motor(base=r"C:\NEVEN"):
    """(julia.exe, sysimage) como los usa NEVEN, o (None, None) si no se puede resolver."""
    import evaluar_entorno as ee
    if not os.path.isdir(base):
        return None, None
    cfg, _ = ee.leer_config(base)
    exe = ee.buscar_julia(base, cfg)[0]
    imagen = os.path.join(base, "neven_julia.dll")
    return exe, (imagen if os.path.isfile(imagen) else None)


PAQUETE_FICTICIO = "PaqueteFicticioNEVENXYZ"


class TestPaquetesJulia(unittest.TestCase):
    """Los paquetes de Julia los instala el usuario: el SKILL evalúa, usa carga perezosa y avisa. Sin instalar nada."""

    @classmethod
    def setUpClass(cls):
        import verificar_funcion as vf
        cls.vf = vf

    def revisar(self, texto, estados):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "usr_X.jl"), "w", encoding="utf-8") as f:
                f.write(texto)
            errores, avisos = [], []
            self.vf.revisar_paquetes_julia(d, ["usr_X.jl"], errores, avisos, estados=estados)
            return errores, avisos

    def test_cf15_no_se_exige_a_funciones_de_usuario(self):
        self.assertNotIn("CF-15", self.vf.REGLAS)
        self.assertIn("CF-15", self.vf.EXCLUIDAS)
        self.assertIn("PAQUETES", self.vf.EXCLUIDAS["CF-15"])

    def test_using_de_paquete_ausente_en_el_nivel_superior_es_error(self):
        errores, avisos = self.revisar("using %s\nf(x) = x\n" % PAQUETE_FICTICIO, {PAQUETE_FICTICIO: {"estado": "ausente"}})
        self.assertEqual([c for c, _ in errores], ["PAQUETE"])
        self.assertIn(PAQUETE_FICTICIO, errores[0][1])
        self.assertEqual(avisos, [])

    def test_using_de_paquete_instalado_fuera_de_la_imagen_es_aviso(self):
        errores, avisos = self.revisar("using Pluto\nf(x) = x\n", {"Pluto": {"estado": "instalado", "version": "0.20.24"}})
        self.assertEqual(errores, [])
        self.assertEqual(len(avisos), 1)
        self.assertIn("carga perezosa", avisos[0])
        self.assertIn("v0.20.24", avisos[0])

    def test_using_de_imagen_y_stdlib_no_dice_nada(self):
        errores, avisos = self.revisar("using Statistics\nusing Distributions\nimport LinearAlgebra\nf(x) = x\n",
                                       {"Distributions": {"estado": "imagen"}})
        self.assertEqual((errores, avisos), ([], []))

    def test_carga_perezosa_de_paquete_ausente_es_aviso_y_no_error(self):
        texto = ('function _p()\n    id = Base.identify_package("%s")\n    id === nothing && error("Falta")\n'
                 '    return Base.require(id)\nend\nf(x) = x\n' % PAQUETE_FICTICIO)
        errores, avisos = self.revisar(texto, {PAQUETE_FICTICIO: {"estado": "ausente"}})
        self.assertEqual(errores, [])
        self.assertEqual(len(avisos), 1)
        self.assertIn("mensaje de paquete faltante", avisos[0])
        self.assertIn("la instalacion es suya", avisos[0])

    def test_carga_perezosa_de_paquete_instalado_no_dice_nada(self):
        texto = 'function _p()\n    return Base.require(Main, :Pluto)\nend\nf(x) = x\n'
        self.assertEqual(self.revisar(texto, {"Pluto": {"estado": "instalado"}}), ([], []))

    def test_comentarios_no_cuentan_como_paquetes(self):
        texto = '# using %s\n#= using Pluto =#\nf(x) = x\n' % PAQUETE_FICTICIO
        self.assertEqual(self.revisar(texto, {}), ([], []))

    def test_pkg_sigue_prohibido_en_la_funcion_de_usuario(self):
        errores = []
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "a.jl"), "w", encoding="utf-8") as f:
                f.write('f(x) = Pkg.add("%s")\n' % PAQUETE_FICTICIO)
            self.vf.revisar_seguridad(d, ["a.jl"], errores)
        self.assertTrue(errores)

    def test_el_mensaje_de_paquete_faltante_no_dispara_seguridad(self):
        errores = []
        self.vf.revisar_seguridad(PLANTILLAS, ["Plantilla.jl"], errores)
        self.assertEqual(errores, [])

    def test_plantilla_tiene_carga_perezosa_y_mensaje(self):
        texto = leer(os.path.join(PLANTILLAS, "Plantilla.jl"))
        for frase in ("Base.identify_package(nombre)", "Base.require(id)", "Base.invokelatest",
                      "Falta el paquete $nombre. Instalelo en su Julia (consola con Excel cerrado: julia -e",
                      "Pkg.add(", "reinicie Excel"):
            self.assertIn(frase, texto, frase)
        self.assertEqual(self.revisar(texto, {}), ([], []))  # ningún using de paquetes fuera de la stdlib

    def test_evaluar_entorno_informa_estado_y_version(self):
        import evaluar_entorno as ee
        salida = ("V\t1.12.6\nP\tDistributions\timagen\t0.25.1\nP\tLinearAlgebra\tstdlib\t1.12.0\nP\tPluto\tinstalado\t0.20.0\n"
                  "P\t%s\tausente\t\nP\tStatistics\tinstalado\t1.11.1\nP\tNEVEN\tausente\t\n" % PAQUETE_FICTICIO)
        comandos = []
        original = ee.ejecutar
        ee.ejecutar = lambda cmd, timeout=120: (comandos.append(cmd), (0, salida, ""))[1]
        try:
            info = ee.evaluar_julia(r"julia.exe", tempfile.gettempdir(), ["x"])
        finally:
            ee.ejecutar = original
        p = info["paquetes"]
        self.assertIsNone(info["sysimage"])  # sin neven_julia.dll no existe la categoria "imagen"
        self.assertEqual(p["Distributions"]["estado"], "instalado")
        self.assertEqual(p["Distributions"]["version"], "0.25.1")
        self.assertFalse(p["Distributions"]["permitido_nivel_superior"])
        self.assertEqual(p["LinearAlgebra"]["estado"], "stdlib")
        self.assertEqual(p["Statistics"]["estado"], "stdlib")  # stdlib por nombre aunque viva en el depot
        self.assertEqual(p["Pluto"]["estado"], "instalado")
        self.assertFalse(p["Pluto"]["permitido_nivel_superior"])
        self.assertEqual(p[PAQUETE_FICTICIO]["estado"], "ausente")
        self.assertIsNone(p[PAQUETE_FICTICIO]["version"])
        self.assertFalse(p[PAQUETE_FICTICIO]["instalado"])
        self.assertEqual(p["NEVEN"]["estado"], "stdlib")  # modulo integrado de NEVEN (startup.jl)
        self.assertIn("no instalan paquetes de Julia", p[PAQUETE_FICTICIO]["regla"])
        self.assertEqual(len(comandos), 1)  # una sola llamada a Julia para todos los paquetes
        self.assertNotIn("-J", comandos[0])  # sin la imagen no se pasa -J
        self.assertEqual(set(ee.ESTADOS_JULIA), {"stdlib", "instalado", "ausente"})
    def test_verificador_pasa_la_imagen_al_simulador_solo_si_existe(self):
        llamadas = []
        class FalsoPopen:
            returncode = 0

            def __init__(self, cmd, **kw):
                llamadas.append(cmd)

            def communicate(self, timeout=None):
                return b"", b""

        original = self.vf.subprocess.Popen
        self.vf.subprocess.Popen = FalsoPopen
        try:
            with tempfile.TemporaryDirectory() as d:
                imagen = os.path.join(d, "neven_julia.dll")
                self.vf.correr_simulador(SRC, ["J"], {}, imagen, d)
                with open(imagen, "wb") as f:
                    f.write(b"x")
                self.vf.correr_simulador(SRC, ["J"], {}, imagen, d)
        finally:
            self.vf.subprocess.Popen = original
        sin, con = llamadas
        self.assertEqual(sin[sin.index("--sysimage") + 1], "")
        self.assertEqual(con[con.index("--sysimage") + 1], imagen)
    def test_evaluar_entorno_conserva_imagen_solo_si_existe_el_archivo(self):
        import evaluar_entorno as ee
        salida = "V\t1.12.6\nP\tDistributions\timagen\t0.25.1\nP\tNEVEN\tausente\t\n"
        comandos = []
        original = ee.ejecutar
        ee.ejecutar = lambda cmd, timeout=120: (comandos.append(cmd), (0, salida, ""))[1]
        try:
            with tempfile.TemporaryDirectory() as d:
                imagen = os.path.join(d, "neven_julia.dll")
                with open(imagen, "wb") as f:
                    f.write(b"x")
                info = ee.evaluar_julia(r"julia.exe", d, ["x"])
        finally:
            ee.ejecutar = original
        self.assertEqual(info["paquetes"]["Distributions"]["estado"], "imagen")
        self.assertTrue(info["paquetes"]["Distributions"]["permitido_nivel_superior"])
        self.assertEqual(comandos[0][1:3], ["-J", imagen])
        texto = leer(os.path.join(SCRIPTS, "evaluar_entorno.py"))
        self.assertNotRegex(texto, r"JULIA_PROJECT[\"']\s*\]\s*=")  # no fija el proyecto: mismo entorno que ControlJulia

    def test_documentos_no_atribuyen_la_prohibicion_a_cf15(self):
        for raiz, _, nombres in os.walk(SKILL):
            if "vendor" in raiz or "__pycache__" in raiz:
                continue
            for n in nombres:
                if n.endswith((".md", ".py", ".jl")):
                    texto = leer(os.path.join(raiz, n)).lower()
                    for mal in ("prohibido por cf-15", "no permitido por cf-15", "no se instala nada en julia desde el skill"):
                        self.assertNotIn(mal, texto, "%s: %s" % (n, mal))
        self.assertIn("Nunca instala paquetes de Julia", leer(os.path.join(SKILL, "SKILL.md")))
        libs = leer(os.path.join(SKILL, "references", "librerias.md"))
        for frase in ("responsabilidad", "10 a 14 minutos", "1 GB", "35 a 44 s", "R.Instalar", "P.Instalar"):
            self.assertIn(frase, libs, frase)

    def test_contrato_cf15_y_nota_de_librerias(self):
        contrato = leer(os.path.join(SRC, "docs", "CONTRATO_FUNCIONES.md"))
        fila = next(ln for ln in contrato.splitlines() if ln.startswith("| CF-15 |"))
        for frase in ("biblioteca de NEVEN", "No limita al usuario", "Base.require", "el usuario instala; NEVEN no"):
            self.assertIn(frase, fila, frase)
        self.assertIn("`R.Instalar`, `P.Instalar`", contrato)
        self.assertIn("En Julia la resuelve el usuario", contrato)

    def test_comentario_del_lint_explica_el_motivo_sin_cambiar_el_comportamiento(self):
        import neven_lint
        texto = leer(os.path.join(SRC, "scripts", "neven_lint.py"))
        self.assertIn("El motivo es la portabilidad", texto)
        self.assertIn("No es un limite de ControlJulia", texto)
        self.assertEqual(neven_lint.JL_PAQUETES_PERMITIDOS, neven_lint.JL_STDLIB | neven_lint.JL_ENTORNO | {"Base", "Core", "Main"})

    JULIA, IMAGEN = julia_del_motor()

    @unittest.skipUnless(JULIA, "requiere Julia y C:\\NEVEN")
    def test_integracion_estado_real_de_un_paquete_de_la_imagen_y_uno_ficticio(self):
        import evaluar_entorno as ee
        info = ee.evaluar_julia(self.JULIA, r"C:\NEVEN", ["Distributions", "Statistics", PAQUETE_FICTICIO])
        self.assertNotIn("error", info)
        p = info["paquetes"]
        self.assertEqual(p["Distributions"]["estado"], "imagen" if self.IMAGEN else "instalado")
        self.assertRegex(p["Distributions"]["version"], r"^\d+\.\d+")
        self.assertEqual(p["Statistics"]["estado"], "stdlib")
        self.assertEqual(p[PAQUETE_FICTICIO]["estado"], "ausente")

    @unittest.skipUnless(JULIA, "requiere Julia y C:\\NEVEN")
    def test_integracion_la_funcion_devuelve_el_mensaje_de_paquete_faltante(self):
        """Corre el patrón de la plantilla en Julia con un paquete que no existe (no instala nada)."""
        plantilla = leer(os.path.join(PLANTILLAS, "Plantilla.jl"))
        ayuda = plantilla[plantilla.index("function _plantilla_paquete"):plantilla.index("function _plantilla_datos")]
        codigo = ayuda + (
            'function Ficticia(x)\n    try\n        P = _plantilla_paquete("%s")\n        return Base.invokelatest(P.f, x)\n'
            '    catch e\n        return "#NEVEN! J.Ficticia: " * first(split(sprint(showerror, e), \'\\n\'))\n    end\nend\n'
            'print(Ficticia(1))\n' % PAQUETE_FICTICIO)
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "ficticia.jl")
            with open(ruta, "w", encoding="utf-8", newline="\n") as f:
                f.write(codigo)
            cmd = [self.JULIA] + (["-J", self.IMAGEN] if self.IMAGEN else []) + [ruta]
            p = subprocess.run(cmd, capture_output=True, timeout=300, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        salida = p.stdout.decode("utf-8", errors="replace")
        self.assertEqual(p.returncode, 0, p.stderr.decode("utf-8", errors="replace")[-400:])
        esperado = ("#NEVEN! J.Ficticia: Falta el paquete %s. Instalelo en su Julia (consola con Excel cerrado: julia -e "
                    "\"using Pkg; Pkg.add(\\\"%s\\\")\") y reinicie Excel." % (PAQUETE_FICTICIO, PAQUETE_FICTICIO))
        self.assertEqual(salida, esperado)
        self.assertNotIn("\n", salida)
        self.assertLessEqual(len(salida), 300)

    @unittest.skipUnless(JULIA and os.path.isdir(r"C:\NEVEN\functions"), "requiere Julia y C:\\NEVEN")
    def test_integracion_verificador_con_paquete_ausente_y_con_stdlib(self):
        casos = [("using %s\n" % PAQUETE_FICTICIO, True), ("using Statistics\n", False)]
        if self.IMAGEN:  # con la imagen opcional, Distributions es un paquete de la imagen y no da aviso
            casos.append(("using Distributions\n", False))
        for cabecera, hay_error in casos:
            with tempfile.TemporaryDirectory() as d:
                with open(os.path.join(d, "usr_X.jl"), "w", encoding="utf-8") as f:
                    f.write(cabecera + "X(a) = a\n")
                errores, avisos = [], []
                self.vf.revisar_paquetes_julia(d, ["usr_X.jl"], errores, avisos, self.JULIA, r"C:\NEVEN")
                self.assertEqual([c for c, _ in errores], ["PAQUETE"] if hay_error else [], cabecera)
                self.assertEqual(avisos, [], cabecera)

    @unittest.skipUnless(JULIA and os.path.isdir(r"C:\NEVEN\functions"), "requiere Julia y C:\\NEVEN")
    def test_integracion_plantilla_julia_cumple(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copyfile(os.path.join(PLANTILLAS, "Plantilla.jl"), os.path.join(d, "usr_Plantilla.jl"))
            shutil.copyfile(os.path.join(PLANTILLAS, "UC_Plantilla_Julia.json"), os.path.join(d, "UC_Plantilla_Julia.json"))
            res = self.vf.verificar(d, r"C:\NEVEN", ["J"])
        self.assertEqual(res["errores"], [])
        self.assertNotIn("CF-15", res["lint"])

class TestInventarioEntorno(unittest.TestCase):
    """El inventario se lista siempre, con o sin --paquetes (antes 'paquetes' salia {} con la caja vacia)."""

    def _con_ejecutar(self, ee, salida, fn):
        comandos = []
        original = ee.ejecutar
        ee.ejecutar = lambda cmd, timeout=120: (comandos.append(cmd), (0, salida, ""))[1]
        try:
            return fn(), comandos
        finally:
            ee.ejecutar = original

    def test_r_lista_inventario_sin_paquetes_pedidos_y_sin_vanilla(self):
        import evaluar_entorno as ee
        salida = ("VERSION R version 4.6.1\nLIB C:/u/win-library/4.6 \nLIB C:/R/library \n"
                  "INV\tMASS\t7.3-65\tC:/R/library\nINV\tabind\t1.4-8\tC:/u/win-library/4.6\n")
        info, cmds = self._con_ejecutar(ee, salida, lambda: ee.evaluar_r("Rscript.exe", []))
        self.assertEqual(info["paquetes"], {})
        self.assertEqual(info["total"], 2)
        self.assertFalse(info["truncado"])
        self.assertEqual([i["nombre"] for i in info["inventario"]], ["abind", "MASS"])
        self.assertEqual(info["inventario"][1], {"nombre": "MASS", "version": "7.3-65", "origen": "C:/R/library"})
        self.assertNotIn("--vanilla", cmds[0])  # --vanilla oculta R_LIBS_USER
        self.assertIn("installed.packages", cmds[0][-1])

    def test_python_y_julia_listan_inventario_sin_paquetes_pedidos(self):
        import evaluar_entorno as ee
        py, cmds = self._con_ejecutar(ee, "V\t3.12.10\nI\tnumpy\t2.0.0\tC:/py/site-packages\n",
                                      lambda: ee.evaluar_python("python.exe", True, []))
        self.assertEqual(py["total"], 1)
        self.assertEqual(py["inventario"][0]["nombre"], "numpy")
        self.assertIn("m.distributions()", cmds[0][2])
        jl, cmds = self._con_ejecutar(
            ee, "V\t1.12.6\nI\tDataFrames\t1.7.0\tentorno\nI\tDates\t1.12.6\tstdlib\nE\tfalla Pkg\n",
            lambda: ee.evaluar_julia("julia.exe", tempfile.gettempdir(), []))
        self.assertEqual(jl["total"], 2)
        self.assertEqual({i["origen"] for i in jl["inventario"]}, {"entorno", "stdlib"})
        self.assertEqual(jl["aviso_inventario"], "falla Pkg")
        self.assertNotIn("Pkg.add", cmds[0][-1])
        self.assertEqual(jl["paquetes"], {})

    def test_inventario_con_tope_informa_truncado(self):
        import evaluar_entorno as ee
        filas = "".join("INV\tp%d\t1.0\tL\n" % i for i in range(ee.MAX_INVENTARIO + 5))
        info, _ = self._con_ejecutar(ee, filas, lambda: ee.evaluar_r("Rscript.exe", []))
        self.assertTrue(info["truncado"])
        self.assertEqual(info["total"], ee.MAX_INVENTARIO + 5)
        self.assertEqual(len(info["inventario"]), ee.MAX_INVENTARIO)

    def test_paquetes_pedidos_siguen_en_paquetes(self):
        import evaluar_entorno as ee
        salida = "VERSION R x\nPKG MASS TRUE 7.3 \nINV\tMASS\t7.3\tL\n"
        info, _ = self._con_ejecutar(ee, salida, lambda: ee.evaluar_r("Rscript.exe", ["MASS"]))
        self.assertTrue(info["paquetes"]["MASS"]["instalado"])
        self.assertEqual(info["total"], 1)


if __name__ == "__main__":
    unittest.main()
