"""NEVEN visor (D11): unico punto de salida grafica de las funciones Python.

neven_visor(grafico, nombre, titulo=None, huella=None, celda=None) publica el grafico como
<NEVEN_HOME>\\bridge\\visor\\<clave>.json (esquema v:1, docs/CONTRATO_FUNCIONES.md) y devuelve el
texto de la celda. La pestana Visor del TaskPane lo muestra y lo reemplaza en el mismo sitio
cuando la funcion se recalcula. Es el unico lugar donde se permite abrir un dispositivo grafico
o guardar una figura (regla CF-14 del lint). No registra funciones de Excel.

`grafico` acepta: dict Plotly {"data": [...], "layout": {...}}, figura de plotly (to_dict), figura
de matplotlib (se guarda como PNG), texto HTML (empieza por "<"), o ruta a .png/.jpg/.gif/.svg/.html.

Color y paleta: para que el grafico siga la paleta de NEVEN Studio, cada traza declara su tipo de color
con la clave "meta" de Plotly: {"meta": {"neven": {"color": "categorical", "index": 0}}} en la traza
("categorical" = color de la paleta, "sequential" = escala continua, "fixed" o sin meta = no se toca).
Para flechas y etiquetas, la misma meta en layout["meta"]["neven"]["annotations"]. Ver plotly-palette.js.
"""
import base64 as _nv_b64
import hashlib as _nv_hashlib
import io as _nv_io
import json as _nv_json
import os as _nv_os
import re as _nv_re
import time as _nv_time

_NV_LIMITE_BYTES = 5 * 1024 * 1024
_NV_MAX_CLAVES = 12
_NV_MAX_DIAS = 7


def _nv_visor_dir():
    return _nv_os.path.join(_nv_os.environ.get("NEVEN_HOME", "C:/NEVEN"), "bridge", "visor")


def _nv_nombre(nombre):
    x = _nv_re.sub(r"[^A-Za-z0-9_.-]", "_", str(nombre))
    x = _nv_re.sub(r"\.{2,}", "_", x)
    return x[:60]


def _nv_md5(txt):
    return _nv_hashlib.md5(txt.encode("utf-8")).hexdigest()


def _nv_json_default(o):
    if hasattr(o, "tolist"):
        return o.tolist()
    if hasattr(o, "isoformat"):
        return o.isoformat()
    return str(o)


def _nv_plotly(fig):
    """Plotly JSON como <neven-plotly>base64</neven-plotly> (JSON solo ASCII: el navegador usa atob)."""
    js = _nv_json.dumps(fig, default=_nv_json_default, ensure_ascii=True, allow_nan=False,
                        separators=(",", ":"))
    return "<neven-plotly>" + _nv_b64.b64encode(js.encode("ascii")).decode("ascii") + "</neven-plotly>"


def _nv_data_uri(raw, mime):
    return "data:%s;base64,%s" % (mime, _nv_b64.b64encode(raw).decode("ascii"))


def _nv_clasificar(grafico):
    """Devuelve (tipo, valor)."""
    if isinstance(grafico, str):
        if grafico.lstrip().startswith("<"):
            return "html", grafico
        if len(grafico) < 1000 and "\n" not in grafico and _nv_os.path.isfile(grafico):
            ext = _nv_os.path.splitext(grafico)[1].lower().lstrip(".")
            mimes = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
                     "gif": "image/gif", "svg": "image/svg+xml"}
            with open(grafico, "rb") as f:
                raw = f.read()
            if ext in mimes:
                return "image", _nv_data_uri(raw, mimes[ext])
            if ext in ("html", "htm"):
                return "html", raw.decode("utf-8")
        raise ValueError("tipo de grafico no soportado: texto que no es HTML ni ruta .png/.jpg/.svg/.html")
    if isinstance(grafico, dict) and "data" in grafico:
        return "plotly", _nv_plotly(grafico)
    if hasattr(grafico, "to_dict") and hasattr(grafico, "layout") and hasattr(grafico, "data"):
        d = grafico.to_dict()
        return "plotly", _nv_plotly({"data": d.get("data", []), "layout": d.get("layout", {})})
    if hasattr(grafico, "savefig"):
        buf = _nv_io.BytesIO()
        grafico.savefig(buf, format="png", dpi=96, bbox_inches="tight")
        return "image", _nv_data_uri(buf.getvalue(), "image/png")
    raise ValueError("tipo de grafico no soportado: %s" % type(grafico).__name__)


def _nv_hash_publicado(ruta):
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            cab = f.read(800)
    except OSError:
        return None
    m = _nv_re.search(r'"hash":\s*"([0-9a-f]{32})"', cab)
    return m.group(1) if m else None


def _nv_limpiar(d, propia):
    try:
        fs = [_nv_os.path.join(d, n) for n in _nv_os.listdir(d) if n.endswith(".json") and n != propia]
    except OSError:
        return
    ahora = _nv_time.time()
    viejos = [f for f in fs if ahora - _nv_os.path.getmtime(f) > _NV_MAX_DIAS * 86400]
    resto = sorted((f for f in fs if f not in viejos), key=_nv_os.path.getmtime)
    exceso = len(resto) + 1 - _NV_MAX_CLAVES
    if exceso > 0:
        viejos += resto[:exceso]
    for f in viejos:
        try:
            _nv_os.remove(f)
        except OSError:
            pass


def neven_visor(grafico, nombre, titulo=None, huella=None, celda=None):
    """Publica `grafico` en el visor y devuelve el texto de la celda."""
    if not isinstance(nombre, str) or not nombre.strip():
        raise ValueError("nombre de grafico vacio")
    nom = _nv_nombre(nombre)
    if not _nv_re.sub(r"[_.-]", "", nom):
        raise ValueError("nombre de grafico vacio")
    titulo = (str(titulo).strip() if titulo is not None else "")[:120] or nom
    clave = "P." + nom
    if huella:
        clave += "." + _nv_md5("\x01".join(str(h) for h in huella))[:8]
    clave = clave[:120]
    tipo, valor = _nv_clasificar(grafico)
    if len(valor.encode("utf-8")) > _NV_LIMITE_BYTES:
        raise ValueError("grafico de %.1f MB supera el limite de 5 MB" % (len(valor.encode("utf-8")) / 1024 / 1024))
    texto = "Grafico en el visor: " + titulo
    h = _nv_md5("\x01".join([tipo, titulo, valor]))
    d = _nv_visor_dir()
    ruta = _nv_os.path.join(d, clave + ".json")
    if _nv_hash_publicado(ruta) == h:
        return texto
    env = {"v": 1, "clave": clave, "titulo": titulo, "motor": "P", "proc": nom.split(".")[0],
           "tipo": tipo, "hash": h,
           "actualizado": _nv_time.strftime("%Y-%m-%dT%H:%M:%SZ", _nv_time.gmtime()), "valor": valor}
    tmp = ruta + ".tmp"
    try:
        _nv_os.makedirs(d, exist_ok=True)
        with open(tmp, "wb") as f:
            f.write(_nv_json.dumps(env, ensure_ascii=False).encode("utf-8"))
        _nv_os.replace(tmp, ruta)
    except OSError as exc:
        try:
            _nv_os.remove(tmp)
        except OSError:
            pass
        raise OSError("no se pudo escribir %s: %s" % (ruta, exc))
    _nv_limpiar(d, _nv_os.path.basename(ruta))
    return texto
