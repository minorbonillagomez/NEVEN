# -*- coding: utf-8 -*-
"""sandbox_guard.py - puerto a Python de la verificacion de sandbox de NEVEN (A-10).

Espejo de Common/Security/SandboxVerifier.cc e InputSanitizer.cc para el codigo
que llega por HTTP (/api/r, /api/python, /api/julia, /api/rpivot y Data Lab).

Es una LISTA DE BLOQUEO sobre texto, no un sandbox completo: sube el nivel contra
el uso accidental o malicioso, no detiene a un atacante decidido (misma advertencia
que el .cc). Falla cerrado: si este modulo no se importa, el servidor responde 503.

Desviacion deliberada frente al C++: por HTTP el lenguaje se conoce, asi que
check_code(code, lang) aplica solo la lista de ese lenguaje y las heuristicas que
lo citan (evita falsos positivos como eval( en R). check_code(code, None) aplica
todo, igual que el C++ (vectores de paridad).

Excepciones: solo las listadas en EXCEPCIONES, cada una con su prueba y su linea
en SECURITY.md. Nunca se relaja una regla sin una entrada nombrada aqui.
"""

import re

# (patron en minusculas, motivo; "" = excepcion propia del C++, no bloquea)
R_BLOQUEADOS = [
    ("system(", "system() — shell command execution blocked"),
    ("system2(", "system2() — shell command execution blocked"),
    ("shell(", "shell() — shell command execution blocked"),
    ("shell.exec(", "shell.exec() — shell command execution blocked"),
    ("pipe(", "pipe() — shell command execution blocked"),
    ("file.remove(", "file.remove() — file deletion blocked"),
    ("unlink(", "unlink() — file deletion blocked"),
    ("file.rename(", "file.rename() — file manipulation blocked"),
    ("file.copy(", "file.copy() — file manipulation blocked"),
    ("file.create(", "file.create() — file creation blocked"),
    ("download.file(", "download.file() — network download blocked"),
    ("url(", "url() — network access blocked"),
    ("socketconnection(", "socketConnection() — network access blocked"),
    ("eval(parse(", "eval(parse()) — dynamic code construction blocked"),
    ("do.call(", "do.call() — dynamic function dispatch blocked"),
    ("match.fun(", "match.fun() — dynamic function lookup blocked"),
    ("open(", "open() — connection opening blocked"),
    ("sys.getenv(", "Sys.getenv() — environment variable access blocked"),
    ("sys.setenv(", "Sys.setenv() — environment manipulation blocked"),
    ("setwd(", "setwd() — working directory change blocked"),
    (".internal(", ".Internal() — internal R function access blocked"),
    ("dyn.load(", "dyn.load() — native code loading blocked"),
    (".c(", ".C() — native code execution blocked"),
    (".call(", ".Call() — native code execution blocked"),
    (".call (", ".Call() — native code execution blocked"),
    (".fortran(", ".Fortran() — native code execution blocked"),
    (".external(", ".External() — native code execution blocked"),
]

JULIA_BLOQUEADOS = [
    ("run(", "run() — shell command execution blocked"),
    ("run(`", "run() — shell command execution blocked"),
    ("pipeline(", "pipeline() — shell command execution blocked"),
    ("`", "backtick command literal — shell execution blocked"),
    ('rm("', "rm() — file deletion blocked"),
    ('rm( "', "rm() — file deletion blocked"),
    ("base.filesystem.rm(", "rm() — file deletion blocked"),
    ('mv("', "mv() — file manipulation blocked"),
    ('cp("', "cp() — file copy blocked"),
    ("mkpath(", "mkpath() — directory creation blocked"),
    ("download(", "download() — network download blocked"),
    ("sockets.connect(", "Sockets.connect() — network access blocked"),
    ("ccall(", "ccall() — native code execution blocked"),
    ("@ccall", "@ccall — native code execution blocked"),
    ("cglobal(", "cglobal() — native symbol access blocked"),
    ("eval(", "eval() — dynamic code evaluation blocked"),
    ("meta.parse(", "Meta.parse() — dynamic code construction blocked"),
    ("include(", "include() — file inclusion blocked"),
    ("unsafe_load(", "unsafe_load() — unsafe memory access blocked"),
    ("unsafe_store!", "unsafe_store! — unsafe memory access blocked"),
    ("unsafe_pointer_to_objref(", "unsafe_pointer_to_objref() — unsafe memory access blocked"),
    ("unsafe_wrap(", "unsafe_wrap() — unsafe array wrapping blocked"),
    ("unsafe_pointer", "unsafe_pointer*() — unsafe memory operations blocked"),
    ("env[", "ENV[] — environment variable access blocked"),
]

PYTHON_BLOQUEADOS = [
    ("os.system(", "os.system() — shell command execution blocked"),
    ("os.popen(", "os.popen() — shell command execution blocked"),
    ("subprocess.call(", "subprocess — shell command execution blocked"),
    ("subprocess.run(", "subprocess — shell command execution blocked"),
    ("subprocess.popen(", "subprocess — shell command execution blocked"),
    ("subprocess.check_output(", "subprocess — shell command execution blocked"),
    ("subprocess.check_call(", "subprocess — shell command execution blocked"),
    ("os.remove(", "os.remove() — file deletion blocked"),
    ("os.unlink(", "os.unlink() — file deletion blocked"),
    ("os.rmdir(", "os.rmdir() — directory removal blocked"),
    ("os.rename(", "os.rename() — file manipulation blocked"),
    ("shutil.rmtree(", "shutil.rmtree() — recursive deletion blocked"),
    ("shutil.move(", "shutil.move() — file manipulation blocked"),
    ("shutil.copy(", "shutil.copy() — file copy blocked"),
    ("exec(", "exec() — dynamic code execution blocked"),
    ("eval(", "eval() — dynamic code evaluation blocked"),
    ("compile(", "compile() — code compilation blocked"),
    ("__import__(", "__import__() — dynamic import blocked"),
    ("importlib.import_module(", "importlib — dynamic import blocked"),
    ("ctypes.cdll", "ctypes — native code access blocked"),
    ("ctypes.windll", "ctypes — native code access blocked"),
    ("ctypes.cdll(", "ctypes — native code loading blocked"),
    ("ctypes.windll(", "ctypes — native code loading blocked"),
    ("urllib.request.urlopen(", "urllib — network access blocked"),
    ("socket.socket(", "socket — network access blocked"),
    ("http.client.httpconnection(", "http.client — network access blocked"),
    ("os.environ[", "os.environ — environment manipulation blocked"),
    ("os.putenv(", "os.putenv() — environment manipulation blocked"),
    ("os.chdir(", "os.chdir() — working directory change blocked"),
]

LANGS = ("r", "julia", "python")

# Excepciones aprobadas: lista vacia al crear el modulo. Cada entrada:
#   {"nombre": str, "lang": "r"|"julia"|"python", "patron": <patron exacto de la lista>,
#    "permitir": <regex compilada que debe casar con el codigo para que no se bloquee>,
#    "motivo": str}
# Una excepcion solo exime a ESE patron en ESE lenguaje cuando el codigo casa con "permitir".
EXCEPCIONES = []

_WS = re.compile(r"\s+")


def _sin_espacios(s):
    return _WS.sub("", s)


def _excepcionada(lang, patron, codigo):
    for e in EXCEPCIONES:
        if e["lang"] == lang and e["patron"] == patron and e["permitir"].search(codigo):
            return True
    return False


def _alnum(c):
    return c.isascii() and c.isalnum()


def _buscar(lang, lista, lower, stripped, codigo):
    """Genera el motivo de cada patron de la lista que aparece (en orden)."""
    for patron, motivo in lista:
        if not motivo:
            continue
        if patron in lower or patron in stripped:
            if _excepcionada(lang, patron, codigo):
                continue
            yield motivo


def _get_standalone(texto):
    pos = 0
    while True:
        pos = texto.find("get(", pos)
        if pos < 0:
            return False
        if pos == 0 or (not _alnum(texto[pos - 1]) and texto[pos - 1] not in "._"):
            return True
        pos += 4


def _env_standalone(lower):
    pos = 0
    while True:
        pos = lower.find("env", pos)
        if pos < 0:
            return False
        antes = pos > 0 and (_alnum(lower[pos - 1]) or lower[pos - 1] in "_.")
        despues = pos + 3 < len(lower) and (_alnum(lower[pos + 3]) or lower[pos + 3] == "_")
        if not antes and not despues:
            return True
        pos += 3


_R_NEVEN_RUTA = ("c:/neven/", "c:\\\\neven\\\\", "c:\\neven\\", "/neven/", "\\\\neven\\\\",
                 "documents/neven/", "documents\\\\neven\\\\")
_R_NEVEN_CTX = (".neven", "neven_", "# neven", "#neven", "r4xcl", "nevenx", ".graphics_dir", "chart gallery")


def razones(code, lang=None):
    """Genera todos los motivos de bloqueo, en el orden de evaluacion del C++ (vacio = permitido)."""
    if not isinstance(code, str):
        yield "code must be text"
        return
    if lang is not None:
        lang = str(lang).lower()
        if lang not in LANGS:
            yield "unknown language"
            return
    lower = code.lower().strip()
    stripped = _sin_espacios(code.lower())
    es_r = lang in (None, "r")
    es_j = lang in (None, "julia")
    es_p = lang in (None, "python")

    if es_r:
        for m in _buscar("r", R_BLOQUEADOS, lower, stripped, code):
            yield m
        if "source(" in lower or "source(" in stripped:
            neven = (any(p in lower for p in _R_NEVEN_RUTA)
                     or ("appdata" in lower and "neven" in lower))
            if not neven:
                yield "source() — script file execution blocked (only NEVEN paths allowed)"
        if "library(" in lower or "library(" in stripped:
            if not any(p in lower for p in _R_NEVEN_CTX):
                yield "library() — unrestricted package loading blocked (use NEVEN functions)"
    if es_j:
        for m in _buscar("julia", JULIA_BLOQUEADOS, lower, stripped, code):
            yield m
    if es_p:
        for m in _buscar("python", PYTHON_BLOQUEADOS, lower, stripped, code):
            yield m
    if es_r:
        if _get_standalone(lower) or _get_standalone(stripped):
            yield "get() — dynamic symbol lookup blocked"
        if "readlines" in lower or "readlines" in stripped:
            if "readlines(pipe(" in stripped or "readlines(pipe(" in lower:
                yield "readLines(pipe()) — shell command execution via pipe blocked"
            if "readlines(url(" in stripped or "readlines(url(" in lower:
                yield "readLines(url()) — network access via readLines blocked"
            if "readlines(socketconnection(" in stripped or "readlines(socketconnection(" in lower:
                yield "readLines(socketConnection()) — network access via readLines blocked"
        if "paste" in lower and ("sys" in lower or "shell" in lower or "unlink" in lower):
            yield "paste() with suspicious fragments — potential sandbox bypass blocked"
        if "assign(" in lower and "envir" in lower:
            yield "assign() with envir — environment manipulation blocked"
    if es_j:
        if "$(" in lower and ("run" in lower or "ccall" in lower):
            yield "$() string interpolation with command execution — shell command execution blocked"
        if "open(" in lower or "open(" in stripped:
            if "open(`" in lower or "open(`" in stripped:
                yield "open() with command literal — process execution blocked"
            if "open(cmd(" in lower or "open(cmd(" in stripped:
                yield "open(Cmd()) — process execution blocked"
        if _env_standalone(lower):
            yield "ENV — environment variable access blocked"
    if es_p:
        if "getattr(" in lower and ("os" in lower or "subprocess" in lower or "shutil" in lower):
            yield "getattr() with suspicious module — potential sandbox bypass blocked"
        if '"os"' in lower and "+" in lower and "system" in lower:
            yield "string concatenation with os.system — potential sandbox bypass blocked"


def check_code(code, lang=None):
    """Devuelve (True, "") si el codigo puede ejecutarse; (False, motivo) si se bloquea.

    lang: "r", "julia", "python" o None (aplica todo, como el C++). Funcion pura e idempotente.
    """
    for motivo in razones(code, lang):
        return False, motivo
    return True, ""


# ---------------------------------------------------------------------------
# InputSanitizer.cc
# ---------------------------------------------------------------------------

_MAX_RUTA = 260


def _ruta_ok(c):
    return _alnum(c) or c in "\\/.-_ :"


def _arg_ok(c):
    return _alnum(c) or c in ".-_ =\\/:"


def validar_ruta(path):
    """(True, "") o (False, motivo). Mismo juego de caracteres que InputSanitizer::ValidatePath."""
    if not isinstance(path, str) or not path:
        return False, "Path is empty"
    if len(path) > _MAX_RUTA:
        return False, "Path exceeds maximum length of 260 characters"
    for c in path:
        if not _ruta_ok(c):
            return False, "Path contains disallowed character"
    return True, ""


def validar_argumento(arg):
    """(True, "") o (False, motivo). Mismo juego de caracteres que InputSanitizer::ValidateArgument."""
    if not isinstance(arg, str) or not arg:
        return False, "Argument is empty"
    for c in arg:
        if not _arg_ok(c):
            return False, "Argument contains disallowed character"
    return True, ""
