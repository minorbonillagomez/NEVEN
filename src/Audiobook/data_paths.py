r"""
NEVEN Audiobook - carpetas de datos.

Las carpetas de trabajo del servidor viven bajo una carpeta madre junto a Audiobook\:

    <instalacion>\Audiobook-Outputs\uploads   archivos que sube el usuario
    <instalacion>\Audiobook-Outputs\output    M4B y Markdown que genera el servidor
    <instalacion>\Audiobook-Outputs\models    modelos de voz de Piper

Hasta la version anterior eran <instalacion>\uploads, \output y \models. La migracion
(migrate_legacy) las mueve una sola vez, sin sobrescribir ni borrar nada sin copia verificada.
"""
import hashlib
import os
import shutil

DATA_DIR_NAME = "Audiobook-Outputs"
# Nombre intermedio (commit dcfd5c2): pudo crearse en alguna maquina; solo lo usa la migracion.
INTERMEDIATE_DIR_NAME = "Audiobooks"
UPLOADS_NAME = "uploads"
OUTPUT_NAME = "output"
MODELS_NAME = "models"
SUBDIRS = (UPLOADS_NAME, OUTPUT_NAME, MODELS_NAME)
# La carpeta models de la instalacion puede tener modelos de otros componentes (p. ej. distilbart-summarizer):
# solo se migra lo que escribe Piper (PiperTTS), el resto se deja donde esta.
PIPER_MODEL_SUFFIXES = (".onnx", ".onnx.json")


def install_dir():
    r"""Carpeta que contiene Audiobook\ (C:\NEVEN en produccion)."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def data_root(base_dir=None):
    return os.path.join(base_dir or install_dir(), DATA_DIR_NAME)


def uploads_dir(base_dir=None):
    return os.path.join(data_root(base_dir), UPLOADS_NAME)


def output_dir(base_dir=None):
    return os.path.join(data_root(base_dir), OUTPUT_NAME)


def models_dir(base_dir=None):
    return os.path.join(data_root(base_dir), MODELS_NAME)


def _say(log, message):
    (log or print)("[NEVEN Audiobook] Migracion: " + message)


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def _tree(root):
    """{ruta relativa: tamano} de los ficheros bajo root, y las carpetas (tamano None)."""
    found = {}
    for folder, dirs, files in os.walk(root):
        rel_folder = os.path.relpath(folder, root)
        for d in dirs:
            found[os.path.normpath(os.path.join(rel_folder, d))] = None
        for name in files:
            found[os.path.normpath(os.path.join(rel_folder, name))] = os.path.getsize(os.path.join(folder, name))
    return found


def _same_content(src, dst):
    """True si dst tiene exactamente los mismos ficheros (nombre, tamano y SHA-256) y carpetas que src."""
    a, b = _tree(src), _tree(dst)
    if a != b:
        return False
    return all(size is None or _sha256(os.path.join(src, rel)) == _sha256(os.path.join(dst, rel))
               for rel, size in a.items())


def _is_empty_or_absent(path):
    if not os.path.lexists(path):
        return True
    return os.path.isdir(path) and not any(os.scandir(path))


def _only_empty_dirs(path):
    """True si path es una carpeta sin ficheros (solo subcarpetas vacias, como las crea el instalador)."""
    if not os.path.isdir(path):
        return False
    return not any(files for _, _, files in os.walk(path))


def _prune_empty_dirs(path):
    """Retira path y sus subcarpetas vacias (de abajo hacia arriba); rmdir falla si algo no esta vacio."""
    for folder, _, _ in os.walk(path, topdown=False):
        os.rmdir(folder)


def _has_entries(path):
    return os.path.isdir(path) and any(os.scandir(path))


def _move_dir(old, new, log):
    """Mueve la carpeta entera; new no existe o esta vacia. Devuelve la accion hecha."""
    os.makedirs(os.path.dirname(new), exist_ok=True)
    if os.path.isdir(new):
        os.rmdir(new)  # falla si dejo de estar vacia: no se pisa nada
    try:
        os.rename(old, new)
        return "renamed"
    except OSError as e:
        _say(log, f"{old}: no se pudo renombrar ({e}); se copia y se verifica")
    stage = new + ".migrating"
    if os.path.lexists(stage):
        shutil.rmtree(stage)  # resto de un intento anterior; el original sigue intacto en old
    shutil.copytree(old, stage)
    if not _same_content(old, stage):
        shutil.rmtree(stage, ignore_errors=True)
        raise OSError(f"la copia de {old} no coincide con el original; no se borra nada")
    os.rename(stage, new)
    try:
        shutil.rmtree(old)
    except OSError as e:
        _say(log, f"AVISO: copia verificada en {new}, pero no se pudo retirar {old} ({e}); queda duplicada")
    return "copied"


def _move_files(old, new, names, log):
    """Mueve solo los ficheros indicados (carpeta models). Devuelve la lista de movidos."""
    os.makedirs(new, exist_ok=True)
    moved = []
    for name in names:
        src, dst = os.path.join(old, name), os.path.join(new, name)
        if os.path.lexists(dst):
            continue
        try:
            os.rename(src, dst)
        except OSError as e:
            _say(log, f"{src}: no se pudo renombrar ({e}); se copia y se verifica")
            shutil.copy2(src, dst)
            if os.path.getsize(src) != os.path.getsize(dst) or _sha256(src) != _sha256(dst):
                os.remove(dst)
                raise OSError(f"la copia de {src} no coincide con el original; no se borra nada")
            os.remove(src)
        moved.append(name)
    return moved


def _migrate_intermediate(base, log):
    r"""Si existe <base>\Audiobooks (nombre intermedio) y no existe (o esta vacia) <base>\Audiobook-Outputs,
    la mueve entera. Con ambas con contenido no toca nada. Punto abierto del autor: politica no decidida."""
    old = os.path.join(base, INTERMEDIATE_DIR_NAME)
    new = data_root(base)
    r = {"name": INTERMEDIATE_DIR_NAME, "action": "none", "old": old, "new": new, "detail": ""}
    if os.path.normcase(os.path.abspath(old)) == os.path.normcase(os.path.abspath(new)):
        return r
    try:
        if not _has_entries(old):
            return r
        if _only_empty_dirs(new):
            _prune_empty_dirs(new)
        if not _is_empty_or_absent(new):
            r["action"] = "target_not_empty"
            r["detail"] = "ambas carpetas tienen contenido; no se mueve nada"
            _say(log, f"AVISO: {old} y {new} tienen contenido; no se mueve nada. Revise y mueva a mano lo que falte.")
            return r
        r["action"] = _move_dir(old, new, log)
        _say(log, f"{old} -> {new} ({r['action']})")
    except OSError as e:
        r["action"] = "failed"
        r["detail"] = str(e)
        _say(log, f"ERROR en {old}: {e}. Los datos siguen en {old}; muevalos a mano a {new}")
    return r


def migrate_legacy(base_dir=None, names=SUBDIRS, log=None):
    r"""Migracion unica de <base>\uploads|output|models a <base>\Audiobook-Outputs\...

    Mueve solo si la carpeta nueva esta vacia (o no existe) y la antigua tiene contenido.
    Nunca sobrescribe. Un error en una carpeta se registra y no impide arrancar el servidor.
    Devuelve una lista de {name, action, old, new, detail}. action: none, renamed, copied,
    moved_files, target_not_empty, failed.
    """
    base = base_dir or install_dir()
    results = []
    intermediate = _migrate_intermediate(base, log)
    for name in names:
        old = os.path.join(base, name)
        new = os.path.join(data_root(base), name)
        r = {"name": name, "action": "none", "old": old, "new": new, "detail": ""}
        results.append(r)
        try:
            if os.path.normcase(os.path.abspath(old)) == os.path.normcase(os.path.abspath(new)):
                continue
            if not _has_entries(old):
                continue
            owned = None
            if name == MODELS_NAME:
                owned = sorted(e.name for e in os.scandir(old)
                               if e.is_file() and e.name.lower().endswith(PIPER_MODEL_SUFFIXES))
                if not owned:
                    r["detail"] = "sin modelos de Piper; no se toca"
                    continue
            if not _is_empty_or_absent(new):
                r["action"] = "target_not_empty"
                r["detail"] = "la carpeta nueva ya tiene contenido; no se mueve nada"
                _say(log, f"AVISO: {new} ya tiene contenido y {old} tambien; no se mueve nada. "
                          f"Revise y mueva a mano lo que falte.")
                continue
            if owned is not None:
                moved = _move_files(old, new, owned, log)
                r["action"] = "moved_files"
                r["detail"] = ", ".join(moved)
                _say(log, f"{len(moved)} modelo(s) de Piper movidos de {old} a {new}")
            else:
                r["action"] = _move_dir(old, new, log)
                _say(log, f"{old} -> {new} ({r['action']})")
        except OSError as e:
            r["action"] = "failed"
            r["detail"] = str(e)
            _say(log, f"ERROR en {old}: {e}. Los datos siguen en {old}; muevalos a mano a {new}")
    if intermediate["action"] != "none":
        results.append(intermediate)
    return results
