#!/usr/bin/env python3
"""Verifica una funcion NUEVA de NEVEN antes de copiarla a C:\\NEVEN\\functions.

Corre, sin depender del repositorio de NEVEN, las mismas reglas que el desarrollo:
  * neven_lint.py (reglas CF-01 a CF-17 del contrato) y
  * simular_registro.py --estricto (el texto que Excel recibiria en el cuadro fx),
ambos incluidos en scripts/vendor/ (copias exactas de src/scripts del repositorio).

Como funciona: arma un "repositorio espejo" en un directorio temporal con lo que ya hay en
<base>\\functions (codigo y sidecars), <base>\\startup (startup.r/jl/py) y los archivos nuevos,
ejecuta el lint y el simulador sobre el espejo y filtra el resultado a las funciones nuevas
(las existentes de NEVEN incumplen algunas reglas antiguas y no son asunto del usuario).

Archivos nuevos: el codigo (.R, .jl, .py) y el sidecar (.json) de la funcion en un mismo
directorio (--nuevos). Los archivos cuyo nombre empieza por probar_ o prueba_ son pruebas y
se ignoran, igual que los .md.

Solo lectura sobre <base>: no copia ni modifica nada alli. Solo escribe en el directorio
temporal (se borra al terminar). No usa la red.

Uso:
    python verificar_funcion.py --nuevos <directorio> [--base C:\\NEVEN] [--solo R,J,P] [--json]
    python verificar_funcion.py --nombre <Procedimiento>     # solo comprueba que el nombre este libre

Codigo de salida: 0 todo bien; 1 la funcion incumple; 2 error de uso o de ejecucion.
Python 3.8+ y solo biblioteca estandar.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
VENDOR = os.path.join(AQUI, "vendor")
sys.path.insert(0, AQUI)
sys.path.insert(0, VENDOR)
import neven_lint  # noqa: E402  (vendor)
import evaluar_entorno  # noqa: E402

# Hallazgos del simulador que la Regla D (sin tildes ni enie) convierte en aviso para funciones de usuario
ORTOGRAFIA_SOLO_AVISO = ("palabra_sin_tilde", "signo_sin_apertura")
CATEGORIAS = [
    "Análisis de datos", "Regresión", "Series de tiempo", "Álgebra lineal", "Cálculo numérico",
    "Ecuaciones diferenciales", "Optimización", "Aprendizaje automático", "Manejo de datos",
    "Gráficos y mapas", "Probabilidad y simulación", "Minería de texto", "Sistema y utilidades", "Ejemplos",
]
# Reglas del lint que se exigen a una funcion nueva. Se excluyen:
#  CF-06 (alias: el SKILL no crea alias), CF-10 (versionada en src/libreria: no aplica a una funcion de usuario),
#  CF-11 (nombre citado en un test del repositorio: no aplica), CF-12 (documentos del repositorio),
#  CF-15 (lista cerrada de paquetes de Julia: es una regla de la biblioteca distribuida de NEVEN; para una funcion
#  de usuario la sustituye la revision PAQUETES, que mira el estado real de cada paquete en el Julia del usuario).
REGLAS = ["CF-01", "CF-02", "CF-03", "CF-04", "CF-05", "CF-07", "CF-08", "CF-09", "CF-13", "CF-14",
          "CF-16", "CF-17"]
EXCLUIDAS = {
    "CF-06": "el SKILL no crea alias",
    "CF-10": "exige la funcion versionada en src/libreria; una funcion de usuario no esta en el repositorio",
    "CF-11": "exige que un test del repositorio cite la funcion; no aplica a una funcion de usuario",
    "CF-12": "revisa documentos del repositorio de NEVEN",
    "CF-15": "regla de la biblioteca de NEVEN; para funciones de usuario se sustituye por la revision PAQUETES (estado de cada paquete de Julia)",
}
EXT_MOTOR = {".r": "R", ".jl": "J", ".py": "P"}
IDIOMA = {"R": "r", "J": "julia", "P": "python"}
PREFIJOS_PRUEBA = ("probar_", "prueba_")


def norm(s):
    return unicodedata.normalize("NFC", s)


def clasificar(nuevos):
    codigo, sidecars = [], []
    for n in sorted(os.listdir(nuevos)):
        p = os.path.join(nuevos, n)
        if not os.path.isfile(p) or n.lower().startswith(PREFIJOS_PRUEBA):
            continue
        ext = os.path.splitext(n)[1].lower()
        if ext in EXT_MOTOR:
            codigo.append(n)
        elif ext == ".json" and n.lower() != "aliases.json":
            sidecars.append(n)
    return codigo, sidecars


def leer_json(ruta):
    with open(ruta, encoding="utf-8-sig") as f:
        return json.load(f)


def nombres_existentes(funciones_dir, origen=None):
    """{motor: {nombre_en_minusculas}} de funciones y alias de codigo ya presentes, mas claves de aliases.json.
    Si se pasa un dict en *origen*, se llena con {(motor, nombre_en_minusculas): ruta del archivo} y
    {("alias", nombre_en_minusculas): ruta de aliases.json} para poder decir de donde viene un choque."""
    res = {"R": set(), "J": set(), "P": set()}
    for n in os.listdir(funciones_dir):
        ext = os.path.splitext(n)[1].lower()
        p = os.path.join(funciones_dir, n)
        if ext in EXT_MOTOR and os.path.isfile(p):
            try:
                for f in neven_lint.EXTRACT[ext][1](p):
                    res[f["motor"]].add(f["name"].lower())
                    if origen is not None:
                        origen.setdefault((f["motor"], f["name"].lower()), p)
            except Exception:
                pass
    alias = set()
    ap = os.path.join(funciones_dir, "aliases.json")
    if os.path.isfile(ap):
        try:
            alias = {k.lower() for k in leer_json(ap).get("alias_to_function", {})}
            if origen is not None:
                for k in alias:
                    origen[("alias", k)] = ap
        except (OSError, ValueError):
            pass
    return res, alias


def ids_sidecars(funciones_dir):
    ids = {}
    for n in os.listdir(funciones_dir):
        if n.lower().endswith(".json") and n.lower() != "aliases.json":
            try:
                d = leer_json(os.path.join(funciones_dir, n))
                if isinstance(d, dict) and d.get("id"):
                    ids[str(d["id"])] = n
            except (OSError, ValueError):
                pass
    return ids


def copiar_filtrado(origen, destino, exts, saltar=()):
    os.makedirs(destino, exist_ok=True)
    for n in os.listdir(origen):
        p = os.path.join(origen, n)
        if os.path.isfile(p) and os.path.splitext(n)[1].lower() in exts and n not in saltar:
            shutil.copyfile(p, os.path.join(destino, n))


def armar_espejo(tmp, base, funciones_dir, nuevos, codigo, sidecars):
    src = os.path.join(tmp, "src")
    lib = os.path.join(src, "libreria")
    for sub, ext in (("R", ".r"), ("JULIA", ".jl"), ("PYTHON", ".py")):
        copiar_filtrado(funciones_dir, os.path.join(lib, sub), {ext})
    inst = os.path.join(src, "Install", "functions")
    copiar_filtrado(funciones_dir, inst, {".json"})
    for n in codigo:
        sub = {"R": "R", "J": "JULIA", "P": "PYTHON"}[EXT_MOTOR[os.path.splitext(n)[1].lower()]]
        shutil.copyfile(os.path.join(nuevos, n), os.path.join(lib, sub, n))
    for n in sidecars:
        shutil.copyfile(os.path.join(nuevos, n), os.path.join(inst, n))
    arranque = os.path.join(base, "startup")
    if os.path.isdir(arranque):
        copiar_filtrado(arranque, os.path.join(src, "startup"), {".r", ".jl", ".py", ".json"})
    scripts = os.path.join(src, "scripts")
    os.makedirs(scripts, exist_ok=True)
    for n in ("neven_lint.py", "neven_lint_allowlist.json", "simular_registro.py", "listar_funciones_excel.py",
              "ortografia_ayuda.py"):
        shutil.copyfile(os.path.join(VENDOR, n), os.path.join(scripts, n))
    os.makedirs(os.path.join(src, "Core", "include"), exist_ok=True)
    shutil.copyfile(os.path.join(VENDOR, "excel_visibility.h"), os.path.join(src, "Core", "include", "excel_visibility.h"))
    os.makedirs(os.path.join(src, "tests", "data"), exist_ok=True)
    shutil.copyfile(os.path.join(VENDOR, "registro_reglas.json"), os.path.join(src, "tests", "data", "registro_reglas.json"))
    return src


# Patrones que una funcion de usuario no puede contener (regla de seguridad del SKILL): ejecutar
# comandos o codigo dinamico, red, escribir o borrar archivos, instalar paquetes, leer credenciales.
# Se buscan fuera de comentarios y de cadenas de texto. Si una funcion legitima los necesita, no es
# una funcion para este SKILL.
_COMUN = [(r"neven-config|api[_-]?key|credential|password|secret", "lectura de configuracion o credenciales")]
PROHIBIDO = {
    "R": _COMUN + [
        (r"\bsystem2?\s*\(|\bshell(\.exec)?\s*\(", "ejecucion de comandos del sistema"),
        (r"\bdownload\.file\s*\(|\burl\s*\(|\bcurl|\bhttr|\bsocketConnection", "acceso a la red"),
        (r"\binstall\.packages\s*\(|\bremotes::|\bdevtools::", "instalacion de paquetes desde la funcion"),
        (r"\beval\s*\(|\bparse\s*\(\s*text|\bsource\s*\(|\bsys\.source|\bevalq\s*\(", "ejecucion de codigo dinamico"),
        (r"\bwriteLines\s*\(|\bwrite\.(csv|table)|\bsaveRDS|\bsave\s*\(|\bsink\s*\(|\bunlink\s*\(|\bfile\.(remove|copy|rename|create|append)\s*\(|\bdir\.create\s*\(", "escritura o borrado de archivos"),
        (r"\bSys\.setenv|\bSys\.chmod|\bsetwd\s*\(", "cambio del entorno del proceso"),
    ],
    "J": _COMUN + [
        (r"\bPkg\.|\bdownload\s*\(|\bDownloads\.|\bHTTP\.|\bSockets\.|\busing\s+(HTTP|Sockets|Downloads|Pkg)\b", "red o instalacion de paquetes"),
        (r"\beval\s*\(|@eval\b|\bevalfile\s*\(|\binclude\s*\(|\binclude_string\s*\(|\bMeta\.eval|\bccall\s*\(", "ejecucion de codigo dinamico"),
        (r"\brun\s*\(|\bread\s*\(\s*`|\bpipeline\s*\(|\bspawn\s*\(", "ejecucion de comandos del sistema"),
        (r"\bopen\s*\(|\bwrite\s*\(|\bwrite(line|csv)\s*\(|\brm\s*\(|\bcp\s*\(|\bmv\s*\(|\bmkpath\s*\(|\bmkdir\s*\(|\btouch\s*\(", "escritura, lectura o borrado de archivos"),
        (r"\bENV\s*\[", "cambio o lectura del entorno del proceso"),
    ],
    "P": _COMUN + [
        (r"\bos\.system|\bos\.popen|\bsubprocess|\bos\.exec|\bos\.spawn", "ejecucion de comandos del sistema"),
        (r"\burllib|\brequests\b|\bsocket\b|\bhttp\.client|\bftplib|\bsmtplib|\bwebbrowser", "acceso a la red"),
        (r"\bexec\s*\(|\beval\s*\(|\bcompile\s*\(|\b__import__|\bimportlib|\brunpy|\bpickle\.loads?", "ejecucion de codigo dinamico"),
        (r"\bopen\s*\(|\bshutil\.|\bos\.(remove|unlink|rmdir|makedirs|mkdir|rename|replace|chmod|environ)|\bpathlib|\bpip\b", "escritura, lectura o borrado de archivos, o instalacion"),
    ],
}


def _sin_comentarios_ni_cadenas(texto, motor):
    """Texto sin comentarios y con las cadenas vaciadas, para buscar patrones solo en codigo."""
    if motor == "J":
        texto = re.sub(r"#=.*?=#", " ", texto, flags=re.S)
    if motor in ("J", "P"):
        texto = re.sub(r'"""(?:\\.|[^\\])*?"""', '""', texto, flags=re.S)
    if motor == "P":
        texto = re.sub(r"'''(?:\\.|[^\\])*?'''", "''", texto, flags=re.S)
    salida = []
    for ln in texto.splitlines():
        ln = re.sub(r'"(?:\\.|[^"\\])*"', '""', ln)
        ln = re.sub(r"'(?:\\.|[^'\\])*'", "''", ln) if motor != "J" else ln
        ln = ln.split("#", 1)[0]
        salida.append(ln)
    return "\n".join(salida)


def revisar_seguridad(nuevos, codigo, errores):
    for n in codigo:
        motor = EXT_MOTOR[os.path.splitext(n)[1].lower()]
        with open(os.path.join(nuevos, n), encoding="utf-8-sig", errors="replace") as f:
            crudo = f.read()
        limpio = _sin_comentarios_ni_cadenas(crudo, motor)
        # Credenciales y configuracion: se buscan tambien dentro de las cadenas (la ruta del archivo es una cadena),
        # solo se ignoran las lineas que son comentarios completos.
        con_cadenas = "\n".join(ln for ln in crudo.splitlines() if not ln.lstrip().startswith("#"))
        for patron, motivo in PROHIBIDO[motor]:
            if motivo.startswith("lectura de config"):
                texto, flags = con_cadenas, re.I
            else:
                texto, flags = limpio, 0
            for m in re.finditer(patron, texto, flags=flags):
                linea = texto.count("\n", 0, m.start()) + 1
                errores.append(("SEGURIDAD", "%s linea %d: '%s' (%s). Una funcion de usuario no puede hacerlo"
                                % (n, linea, m.group(0).strip(), motivo)))
# Revision PAQUETES (Julia). El usuario puede usar cualquier paquete que tenga instalado en su Julia: ControlJulia usa
# su entorno y su depot. Lo que importa es como se carga. Un using de nivel superior de un paquete ausente hace fallar
# el archivo entero; uno de un paquete instalado (no stdlib) suma segundos a cada arranque de Excel.
# La carga perezosa (Base.identify_package + Base.require dentro de la funcion) evita ambos problemas.
_JL_SIEMPRE = {"Base", "Core", "Main", "NEVEN"}
_RE_PEREZOSA = (re.compile(r'\bidentify_package\(\s*"([A-Za-z_]\w*)"'),
                re.compile(r'\bBase\.require\(\s*(?:Main\s*,\s*)?:([A-Za-z_]\w*)\s*\)'))


def paquetes_julia_de(raw):
    """(usados en el nivel superior, cargados de forma perezosa) en el texto de un .jl, sin stdlib ni modulos integrados."""
    texto = raw if isinstance(raw, str) else raw.decode("utf-8", errors="replace")
    texto = re.sub(r"#=.*?=#", " ", texto, flags=re.S)
    sin_comentarios = "\n".join(ln for ln in texto.splitlines() if not ln.lstrip().startswith("#"))
    arriba = set(neven_lint.jl_paquetes(sin_comentarios.encode("utf-8")))
    perezosos = set()
    for rx in _RE_PEREZOSA:
        perezosos.update(rx.findall(sin_comentarios))
    omitir = set(neven_lint.JL_STDLIB) | _JL_SIEMPRE
    return arriba - omitir, perezosos - omitir


def revisar_paquetes_julia(nuevos, codigo, errores, avisos, exe=None, base=r"C:\NEVEN", estados=None, informe_paquetes=None):
    """Revision PAQUETES. `estados` ({paquete: {"estado", "version"}}) evita llamar a Julia (pruebas)."""
    por_archivo = {}
    for n in codigo:
        if os.path.splitext(n)[1].lower() != ".jl":
            continue
        with open(os.path.join(nuevos, n), "rb") as f:
            por_archivo[n] = paquetes_julia_de(f.read())
    todos = sorted(set().union(*[a | p for a, p in por_archivo.values()])) if por_archivo else []
    if not todos:
        return
    if estados is None:
        info = evaluar_entorno.evaluar_julia(exe, base, todos) if exe else {}
        estados = info.get("paquetes", {})
        if not estados:
            avisos.append("PAQUETES: no se pudo determinar el estado de %s en el Julia del usuario (%s); "
                          "el simulador comprueba la carga del archivo" % (", ".join(todos), info.get("error", "no se encontro Julia")))
            return
    if informe_paquetes is not None:
        informe_paquetes.update({p: estados[p] for p in todos if p in estados})
    for n, (arriba, perezosos) in sorted(por_archivo.items()):
        for p in sorted(arriba):
            est = estados.get(p, {}).get("estado")
            ver = estados.get(p, {}).get("version")
            if est == "ausente":
                errores.append(("PAQUETE", "%s: using de %s en el nivel superior y %s no esta instalado: el archivo entero no "
                                "cargaria y ninguna de sus funciones existiria. Cargue %s dentro de la funcion con "
                                "Base.identify_package y Base.require, y devuelva el mensaje de paquete faltante" % (n, p, p, p)))
            elif est == "instalado":
                avisos.append("PAQUETES: %s usa %s en el nivel superior; %s no es de la stdlib (instalado%s). La carga en el nivel "
                              "superior suma unos 5 s a cada arranque de Excel y, la primera vez tras instalar, puede pasar los 30 s "
                              "de fileTimeoutMs; use carga perezosa (Base.identify_package, Base.require, Base.invokelatest)"
                              % (n, p, p, " v" + ver if ver else ""))
        for p in sorted(perezosos):
            if estados.get(p, {}).get("estado") == "ausente":
                avisos.append("PAQUETES: %s carga %s de forma perezosa y %s no esta instalado: la funcion devolvera el mensaje de "
                              "paquete faltante hasta que el usuario lo instale en su Julia. Digale el comando, cuanto tarda y "
                              "ocupa, y que la instalacion es suya (references/librerias.md)" % (n, p, p))


def entrada_es_nueva(entrada, ids_func, archivos, sidecars_n):
    if entrada in archivos or entrada in sidecars_n:
        return True
    return any(entrada == i or entrada.startswith(i + ":") for i in ids_func)


def revisar_sidecars(nuevos, sidecars, funcs, codigo, ids_previos, errores):
    nombres_por_motor = {m: {f["name"] for f in funcs if f["motor"] == m} for m in "RJP"}
    vistos = {}
    for n in sidecars:
        try:
            d = leer_json(os.path.join(nuevos, n))
        except (OSError, ValueError) as e:
            errores.append(("SIDECAR", "%s: JSON no valido (%s)" % (n, e)))
            continue
        if not isinstance(d, dict):
            errores.append(("SIDECAR", "%s: debe ser un objeto JSON" % n))
            continue
        for campo in ("id", "name", "description", "languages", "function_name_xll", "file", "categoria", "tipo_outputs"):
            if campo not in d:
                errores.append(("SIDECAR", "%s: falta el campo '%s'" % (n, campo)))
        sid = str(d.get("id", ""))
        if sid in ids_previos:
            errores.append(("SIDECAR", "%s: el id '%s' ya existe en %s (INV-SJ-05)" % (n, sid, ids_previos[sid])))
        if sid in vistos:
            errores.append(("SIDECAR", "%s: el id '%s' se repite en %s" % (n, sid, vistos[sid])))
        vistos[sid] = n
        arch = str(d.get("file", ""))
        if arch != os.path.basename(arch.replace("\\", "/")) or arch not in codigo:
            errores.append(("SIDECAR", "%s: 'file' debe ser solo el nombre de uno de los archivos de codigo nuevos (%s)"
                            % (n, ", ".join(codigo))))
        langs = d.get("languages") or []
        motor = EXT_MOTOR.get(os.path.splitext(arch)[1].lower())
        if motor and langs != [IDIOMA[motor]]:
            errores.append(("SIDECAR", "%s: 'languages' debe ser [\"%s\"] para %s" % (n, IDIOMA[motor], arch)))
        xll = d.get("function_name_xll")
        if motor and xll not in nombres_por_motor[motor]:
            errores.append(("SIDECAR", "%s: function_name_xll '%s' no coincide exactamente con una funcion definida en %s"
                            % (n, xll, arch)))
        if norm(str(d.get("categoria", ""))) not in [norm(c) for c in CATEGORIAS]:
            errores.append(("CATEGORIA", "%s: categoria %r no es una de las 14 del contrato (seccion 8)" % (n, d.get("categoria"))))
        to = d.get("tipo_outputs")
        if not (isinstance(to, list) and any(isinstance(x, dict) and x.get("id") == 0 for x in to)):
            errores.append(("SIDECAR", "%s: tipo_outputs debe incluir el id 0 (ayuda)" % n))
        if any(k in d for k in ("nevenx_positions",)):
            errores.append(("SIDECAR", "%s: 'nevenx_positions' es de NevenX.R; una funcion nueva se llama de forma directa" % n))
    return sidecars


# Limite propio del simulador: menor que el de quien llama a este script (120 s en Studio).
TIMEOUT_SIMULADOR_S = 100


def matar_arbol(p):
    """Mata el proceso y sus descendientes (Rscript, julia, python hijos), no solo el padre."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        else:
            import signal
            os.killpg(os.getpgid(p.pid), signal.SIGKILL)
    except (OSError, subprocess.SubprocessError):
        pass
    try:
        p.kill()
    except OSError:
        pass


def correr_simulador(src, motores, a_exes, sysimage, tmp, timeout=None):
    salida = os.path.join(tmp, "sim_out")
    cmd = [sys.executable, os.path.join(src, "scripts", "simular_registro.py"), "--repo-root", os.path.dirname(src),
           "--out", salida, "--solo", ",".join(motores), "--estricto"]
    if a_exes.get("R"):
        cmd += ["--rscript", a_exes["R"]]
    if a_exes.get("J"):
        cmd += ["--julia", a_exes["J"]]
    if a_exes.get("P"):
        cmd += ["--python", a_exes["P"]]
    # -J solo si la imagen opcional existe en la instalacion; si no, --sysimage "" para que el simulador no use la de C:\NEVEN
    cmd += ["--sysimage", sysimage if sysimage and os.path.isfile(sysimage) else ""]
    limite = TIMEOUT_SIMULADOR_S if timeout is None else timeout
    kw = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)} if os.name == "nt" else {"start_new_session": True}
    p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         env=dict(os.environ, PYTHONIOENCODING="utf-8"), **kw)
    try:
        out, err = p.communicate(timeout=limite)
    except subprocess.TimeoutExpired:
        matar_arbol(p)
        try:
            out, err = p.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            out, err = b"", b""
        sal = (out + err).decode("utf-8", errors="replace")
        return None, -1, sal + "\n[tiempo limite agotado: %s s; se detuvo el simulador y sus procesos hijos]" % limite
    rj = os.path.join(salida, "simulacion_registro.json")
    sal = (out + err).decode("utf-8", errors="replace")
    if not os.path.isfile(rj):
        return None, p.returncode, sal
    with open(rj, encoding="utf-8") as f:
        return json.load(f), p.returncode, sal


def verificar(nuevos, base, solo=None):
    """Devuelve dict con 'errores' (lista de (codigo, mensaje)), 'avisos', 'funciones', 'categorias'."""
    errores, avisos = [], []
    funciones_dir = os.path.join(base, "functions")
    res = {"nuevos": nuevos, "base": base, "errores": errores, "avisos": avisos, "excluidas": EXCLUIDAS,
           "funciones": [], "lint": {}, "simulador": {}}
    if not os.path.isdir(nuevos):
        raise ValueError("--nuevos no es un directorio: %s" % nuevos)
    if not os.path.isdir(funciones_dir):
        raise ValueError("no existe %s (use --base con la carpeta de instalacion de NEVEN)" % funciones_dir)
    codigo, sidecars = clasificar(nuevos)
    if not codigo:
        raise ValueError("no hay archivos .R, .jl o .py nuevos en %s" % nuevos)
    if not sidecars:
        errores.append(("SIDECAR", "falta el sidecar .json de la funcion en %s" % nuevos))
    res["archivos"] = {"codigo": codigo, "sidecars": sidecars}

    # 1. No pisar nada existente
    existentes = {n.lower() for n in os.listdir(funciones_dir)}
    for n in codigo + sidecars:
        if n.lower() in existentes:
            errores.append(("EXISTE", "%s ya existe en %s: el SKILL nunca reemplaza archivos; elija otro nombre" % (n, funciones_dir)))
        if n.lower().endswith(".sha256"):
            errores.append(("SHA256", "%s: no se crean archivos .sha256" % n))

    # 2. Funciones definidas en los archivos nuevos
    funcs = []
    for n in codigo:
        ext = os.path.splitext(n)[1].lower()
        try:
            funcs += neven_lint.EXTRACT[ext][1](os.path.join(nuevos, n))
        except Exception as e:
            errores.append(("CODIGO", "%s: no se pudo analizar (%s)" % (n, e)))
    publicas = [f for f in funcs if f.get("kind") == "excel"]
    for f in funcs:
        if f.get("kind") == "alias":
            errores.append(("ALIAS", "%s.%s es un alias; el SKILL no crea alias" % (f["motor"], f["name"])))
    if not publicas:
        errores.append(("CODIGO", "los archivos nuevos no definen ninguna funcion publica de Excel"))
    res["funciones"] = ["%s.%s" % (f["motor"], f["name"]) for f in publicas]

    revisar_seguridad(nuevos, codigo, errores)
    if any(n.lower().endswith(".jl") for n in codigo):
        cfg_j, _ = evaluar_entorno.leer_config(base)
        res["paquetes_julia"] = {}
        revisar_paquetes_julia(nuevos, codigo, errores, avisos, evaluar_entorno.buscar_julia(base, cfg_j)[0], base,
                               informe_paquetes=res["paquetes_julia"])

    # 3. Colision de nombre (Excel no distingue mayusculas) e ids de sidecar
    previos, alias = nombres_existentes(funciones_dir)
    for f in publicas:
        if f["name"].lower() in previos[f["motor"]]:
            errores.append(("NOMBRE", "%s.%s ya existe en NEVEN (Excel no distingue mayusculas)" % (f["motor"], f["name"])))
        elif f["name"].lower() in alias:
            errores.append(("NOMBRE", "%s coincide con un alias existente de NEVEN" % f["name"]))
    revisar_sidecars(nuevos, sidecars, publicas, codigo, ids_sidecars(funciones_dir), errores)

    # 4. Repositorio espejo, lint y simulador
    motores = [m for m in "RJP" if any(f["motor"] == m for f in publicas)]
    if solo:
        motores = [m for m in motores if m in solo]
    with tempfile.TemporaryDirectory(prefix="neven_verif_") as tmp:
        src = armar_espejo(tmp, base, funciones_dir, nuevos, codigo, sidecars)
        repo = os.path.dirname(src)
        r = neven_lint.analyze("repo", None, repo, with_docs=False)
        ids_func = {"%s:%s" % (f["motor"], f["name"]) for f in publicas}
        nuevos_arch = set(codigo)
        nuevos_sc = set(sidecars)
        for regla in REGLAS:
            malas = [e for e in r["reglas"][regla]["lista_no_cumplen"] if entrada_es_nueva(e, ids_func, nuevos_arch, nuevos_sc)]
            res["lint"][regla] = {"descripcion": neven_lint.RULES[regla], "no_cumplen": malas}
            for e in malas:
                errores.append((regla, "%s: %s" % (neven_lint.RULES[regla], e)))
        if motores and any(c == "SEGURIDAD" for c, _ in errores):
            avisos.append("el simulador no se ejecuto: SEGURIDAD informo errores y el simulador carga el archivo en el motor")
        elif motores:
            exes = {}
            cfg, _ = evaluar_entorno.leer_config(base)
            exes["R"] = evaluar_entorno.buscar_r(base, cfg)[0]
            exes["J"] = evaluar_entorno.buscar_julia(base, cfg)[0]
            exes["P"] = evaluar_entorno.buscar_python(cfg)[0]
            sim, rc, texto = correr_simulador(src, motores, exes, os.path.join(base, "neven_julia.dll"), tmp)
            res["simulador"]["codigo_de_salida"] = rc
            if sim is None:
                errores.append(("SIMULADOR", "el simulador no produjo resultado: " + texto.strip()[-500:]))
            else:
                res["categorias"] = {}
                for m in motores:
                    d = sim["motores"].get(m, {})
                    for ec in d.get("errores_carga", []):
                        if any(ec.startswith(n) for n in codigo):
                            errores.append(("CARGA", "el motor %s no pudo cargar el archivo: %s" % (m, ec)))
                    for f in publicas:
                        if f["motor"] != m:
                            continue
                        fila = next((x for x in d.get("funciones", []) if x["excel"] == "%s.%s" % (m, f["name"])), None)
                        if fila is None:
                            errores.append(("REGISTRO", "%s.%s no aparece entre las funciones que Excel registraria "
                                            "(el motor no la lista o esta oculta)" % (m, f["name"])))
                            continue
                        res["categorias"][fila["excel"]] = fila.get("categoria", "")
                        for k, v in fila.get("hallazgos", {}).items():
                            if k in ORTOGRAFIA_SOLO_AVISO:
                                # Regla D: las funciones nuevas van sin tildes; la ortografia es aviso, no error
                                avisos.append("ORTOGRAFIA: %s: %s = %s" % (fila["excel"], k, json.dumps(v, ensure_ascii=False)[:200]))
                                continue
                            errores.append(("SIMULADOR", "%s: %s = %s" % (fila["excel"], k, json.dumps(v, ensure_ascii=False)[:200])))
                        if norm(fila.get("categoria", "")) not in [norm(c) for c in CATEGORIAS]:
                            errores.append(("CATEGORIA", "%s: el motor informa la categoria %r, que no es una de las 14 "
                                            "(en Julia queda 'Julia' si la tabla de categorias no estaba cargada; ver references/motores.md)"
                                            % (fila["excel"], fila.get("categoria", ""))))
                        res["simulador"][fila["excel"]] = {k: fila[k] for k in ("pxFunctionHelp", "pxArgumentText", "n_argumentos") if k in fila}
    return res


def informe(res):
    L = ["Verificacion de funcion nueva de NEVEN", "  nuevos: %s" % res["nuevos"], "  base:   %s" % res["base"],
         "  funciones: %s" % (", ".join(res["funciones"]) or "ninguna"), ""]
    for regla, d in res["lint"].items():
        L.append("  %s %-5s %s" % (regla, "FALLA" if d["no_cumplen"] else "ok", d["descripcion"]))
    L.append("")
    for k, v in res["excluidas"].items():
        L.append("  %s no se exige: %s" % (k, v))
    L.append("")
    for p, d in sorted(res.get("paquetes_julia", {}).items()):
        L.append("  paquete Julia %s: %s%s" % (p, d.get("estado"), " v" + d["version"] if d.get("version") else ""))
    for f, c in sorted(res.get("categorias", {}).items()):
        L.append("  categoria de %s en Excel: %s" % (f, c))
    for f, d in sorted((k, v) for k, v in res["simulador"].items() if isinstance(v, dict)):
        L.append("  fx de %s: %s arg., ayuda: %s" % (f, d.get("n_argumentos"), d.get("pxFunctionHelp")))
        L.append("     argumentos: %s" % d.get("pxArgumentText"))
    L.append("")
    if res["errores"]:
        L.append("RESULTADO: INCUMPLE (%d problemas)" % len(res["errores"]))
        for c, m in res["errores"]:
            L.append("  [%s] %s" % (c, m))
    else:
        L.append("RESULTADO: CUMPLE el contrato (lint y simulador de registro)")
    for a in res["avisos"]:
        L.append("  aviso: " + a)
    return "\n".join(L)


def comprobar_nombre(nombre, base):
    """Comprueba un nombre de procedimiento antes de escribir codigo. Salida 0 si esta libre en R, J y P."""
    funciones_dir = os.path.join(base, "functions")
    if not os.path.isdir(funciones_dir):
        print("verificar_funcion: no existe %s" % funciones_dir, file=sys.stderr)
        return 2
    problemas = []
    if not re.match(r"^[A-Z][A-Za-z0-9]*$", nombre):
        problemas.append("el nombre debe cumplir ^[A-Z][A-Za-z0-9]*$ (CF-16): inicial mayuscula, solo letras y digitos")
    for pref in ("AD_", "MR_", "ST_", "MM_", "JM_", "JML_", "JO_", "JC_", "DB_", "DS_", "FX_", "GR_", "MP_", "TM_", "UT_", "UC_", "RG_", "PM_"):
        if nombre.startswith(pref):
            problemas.append("el nombre no puede empezar por el prefijo de familia %s" % pref)
    origen = {}
    previos, alias = nombres_existentes(funciones_dir, origen)
    for m in "RJP":
        if nombre.lower() in previos[m]:
            problemas.append("ya existe %s.%s (Excel no distingue mayusculas) en %s"
                             % (m, nombre, origen.get((m, nombre.lower()), funciones_dir)))
    if nombre.lower() in alias:
        problemas.append("coincide con un alias existente de NEVEN (%s)"
                         % origen.get(("alias", nombre.lower()), os.path.join(funciones_dir, "aliases.json")))
    ej_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "ejemplos")
    for raiz, _d, archivos in (os.walk(ej_dir) if os.path.isdir(ej_dir) else []):
        for n in archivos:
            if n.lower() in ("usr_%s.r" % nombre.lower(), "usr_%s.jl" % nombre.lower(), "usr_%s.py" % nombre.lower()):
                problemas.append("es el nombre de un ejemplo del SKILL (%s)" % os.path.join(raiz, n))
    for n in os.listdir(funciones_dir):
        if n.lower() in ("usr_%s.r" % nombre.lower(), "usr_%s.jl" % nombre.lower(), "usr_%s.py" % nombre.lower()):
            problemas.append("ya existe el archivo %s" % os.path.join(funciones_dir, n))
    if problemas:
        print("NOMBRE OCUPADO O NO VALIDO: " + nombre)
        for p in problemas:
            print("  - " + p)
        return 1
    print("NOMBRE LIBRE: %s (no existe en R, J ni P)" % nombre)
    return 0

def main(argv=None):
    ap = argparse.ArgumentParser(description="Verifica una funcion nueva de NEVEN (lint + simulador de registro)")
    ap.add_argument("--nuevos", help="directorio con el codigo y el sidecar nuevos")
    ap.add_argument("--base", default=r"C:\NEVEN", help="carpeta de instalacion de NEVEN (solo lectura)")
    ap.add_argument("--solo", help="motores a simular, p. ej. R,J (por defecto los de las funciones nuevas)")
    ap.add_argument("--json", action="store_true", help="resultado en JSON")
    ap.add_argument("--nombre", help="solo comprueba si el nombre de procedimiento esta libre (R, J y P) y sale")
    a = ap.parse_args(argv)
    if a.nombre:
        return comprobar_nombre(a.nombre, os.path.abspath(a.base))
    if not a.nuevos:
        ap.error("falta --nuevos (o --nombre)")
    solo = [m for m in (a.solo or "").upper().split(",") if m in ("R", "J", "P")] or None
    try:
        res = verificar(os.path.abspath(a.nuevos), os.path.abspath(a.base), solo)
    except (ValueError, OSError, subprocess.SubprocessError) as e:
        print("verificar_funcion: " + str(e), file=sys.stderr)
        return 2
    if a.json:
        json.dump(res, sys.stdout, ensure_ascii=False, indent=1)
        sys.stdout.write("\n")
    else:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="replace")
        print(informe(res))
    return 1 if res["errores"] else 0


if __name__ == "__main__":
    sys.exit(main())
