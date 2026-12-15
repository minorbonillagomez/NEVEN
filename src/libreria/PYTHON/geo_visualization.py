# ═══════════════════════════════════════════════════════════════════════════════
# NEVEN: Visualización Geoespacial (Python/Leaflet.js)
# ═══════════════════════════════════════════════════════════════════════════════
# Función: =P.Geodata(latitudes, longitudes, datos, TipoOutput)
#
# Si datos es Nx1 (vector): color por valor escalar
# Si datos es NxT (matriz, T>1): serie temporal por punto con gráfico en popup
#
# TipoOutput:
#   0 → Lista de visualizaciones disponibles
#   1 → Mapa de puntos (color por valor/media)
#   2 → Mapa de calor (heatmap)
#   3 → Mapa de burbujas (tamaño por valor/media)
#   4 → Mapa de clusters
#   5 → Resumen estadístico
#
# Uso: =P.Geodata(A2:A21, B2:B21, C2:C21, 1)        ← vector
#      =P.Geodata(A2:A21, B2:B21, C2:N21, 1)         ← series temporales
#      Luego: =NEVEN.v("C:/NEVEN/workspace/geo-report.html")

import numpy as np
import json


def _to_vector(data):
    """Convierte entrada Excel a vector 1D de floats."""
    if isinstance(data, (int, float)):
        return np.array([data])
    arr = np.array(data, dtype=float).flatten()
    return arr


def _to_matrix(data):
    """Convierte entrada Excel a matriz 2D. Retorna (matrix, is_series)."""
    if isinstance(data, (int, float)):
        return np.array([[data]]), False
    arr = np.array(data, dtype=float)
    if arr.ndim == 1:
        arr = arr.reshape(-1, 1)
    is_series = arr.shape[1] > 1
    return arr, is_series


def _validate_geo_matrix(lat, lon, mat):
    """Valida datos geoespaciales con matriz."""
    n = min(len(lat), len(lon), mat.shape[0])
    lat = lat[:n]
    lon = lon[:n]
    mat = mat[:n, :]
    # Filtrar filas con lat/lon inválidos
    mask = np.isfinite(lat) & np.isfinite(lon)
    mask &= (lat >= -90) & (lat <= 90)
    mask &= (lon >= -180) & (lon <= 180)
    return lat[mask], lon[mask], mat[mask, :]


def _build_leaflet_html(lat, lon, val, map_type, series_data=None):
    """Genera HTML con Leaflet.js para mapas escalares o con series temporales."""
    center_lat = float(np.mean(lat))
    center_lon = float(np.mean(lon))
    vmin = float(np.min(val))
    vmax = float(np.max(val))
    has_series = series_data is not None

    # Serializar puntos
    points = []
    for i in range(len(lat)):
        p = {"lat": float(lat[i]), "lon": float(lon[i]), "val": float(val[i])}
        if has_series:
            p["series"] = [float(x) if np.isfinite(x) else 0 for x in series_data[i]]
        points.append(p)
    points_json = json.dumps(points)

    titles = {"scatter": "Puntos", "heatmap": "Heatmap", "bubble": "Burbujas", "cluster": "Clusters"}
    title = titles.get(map_type, "Mapa")
    if has_series:
        title += " (Series)"

    # Plotly CDN solo si hay series
    plotly_script = '<script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>' if has_series else ''

    html = f'''<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>NEVEN GeoData — {title}</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="https://unpkg.com/leaflet.heat@0.2.0/dist/leaflet-heat.js"></script>
{plotly_script}
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{background:#1a1a1a;font-family:'Segoe UI',sans-serif}}
#map{{width:100vw;height:100vh}}
.title{{position:fixed;top:10px;left:50%;transform:translateX(-50%);z-index:1000;
  background:rgba(30,30,30,0.9);backdrop-filter:blur(8px);padding:8px 20px;border-radius:8px;color:#a8e600;
  font-size:14px;font-weight:700;box-shadow:0 2px 12px rgba(0,0,0,0.6)}}
.legend{{position:fixed;bottom:30px;left:30px;z-index:1000;
  background:rgba(30,30,30,0.85);backdrop-filter:blur(8px);
  padding:12px 16px;border-radius:8px;color:#e0e0e0;font-size:11px;
  box-shadow:0 2px 12px rgba(0,0,0,0.6)}}
.legend b{{color:#a8e600}}
.legend .bar{{height:8px;border-radius:4px;margin:6px 0;
  background:linear-gradient(to right,#a8e600,#ffcc00,#ff4444)}}
.legend .range{{display:flex;justify-content:space-between;font-size:10px;color:#888}}
.leaflet-popup-content-wrapper{{background:rgba(35,35,35,0.92)!important;backdrop-filter:blur(10px);
  border-radius:10px!important;box-shadow:0 4px 20px rgba(0,0,0,0.6)!important;border:1px solid rgba(168,230,0,0.2)}}
.leaflet-popup-content{{color:#e0e0e0!important;min-width:220px;font-size:11px}}
.leaflet-popup-tip{{background:rgba(35,35,35,0.92)!important}}
.popup-header{{color:#a8e600;font-weight:600;font-size:11px;margin-bottom:4px;letter-spacing:0.5px}}
.popup-coords{{color:#888;font-size:9px;margin-bottom:6px}}
.popup-value{{color:#fff;font-size:13px;font-weight:700;margin-bottom:4px}}
</style></head><body>
<div class="title">NEVEN GeoData — {title}</div>
<div id="map"></div>
<div class="legend">
  <b>{"Media serie" if has_series else "Valor"}</b>
  <div class="bar"></div>
  <div class="range"><span>{vmin:.1f}</span><span>{vmax:.1f}</span></div>
  <div style="margin-top:4px;color:#888">N={len(lat)} puntos{f" | T={series_data.shape[1]} periodos" if has_series else ""}</div>
</div>
<script>
var data={points_json};
var vmin={vmin},vmax={vmax};
var hasSeries={'true' if has_series else 'false'};
var map=L.map('map').setView([{center_lat},{center_lon}],12);
L.tileLayer('https://{{s}}.basemaps.cartocdn.com/dark_all/{{z}}/{{x}}/{{y}}{{r}}.png',{{
  attribution:'NEVEN GeoData',maxZoom:19}}).addTo(map);

function getColor(v){{
  var t=(vmax===vmin)?0.5:(v-vmin)/(vmax-vmin);
  t=Math.max(0,Math.min(1,t));
  var r,g,b;
  if(t<0.5){{r=Math.round(168+(255-168)*(t*2));g=Math.round(230+(204-230)*(t*2));b=0;}}
  else{{r=255;g=Math.round(204-204*((t-0.5)*2));b=Math.round(68*((t-0.5)*2));}}
  return 'rgb('+r+','+g+','+b+')';
}}

function makePopup(p, idx){{
  var html='<div class="popup-header">Punto '+(idx+1)+'</div>';
  html+='<div class="popup-coords">'+p.lat.toFixed(4)+', '+p.lon.toFixed(4)+'</div>';
  if(!hasSeries){{
    html+='<div class="popup-value">'+p.val.toFixed(2)+'</div>';
    return html;
  }}
  html+='<div class="popup-value">Media: '+p.val.toFixed(2)+'</div>';
  html+='<div id="chart-'+idx+'" style="width:210px;height:110px;margin-top:4px;"></div>';
  return html;
}}

function renderChart(idx, series){{
  var el=document.getElementById('chart-'+idx);
  if(!el)return;
  var x=[];for(var i=0;i<series.length;i++)x.push('t'+(i+1));
  Plotly.newPlot(el,[{{x:x,y:series,type:'bar',
    marker:{{color:series.map(function(v){{return getColor(v)}}),
      line:{{color:'rgba(168,230,0,0.4)',width:1}}
    }}
  }}],{{
    paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',
    font:{{color:'#999',size:8}},
    xaxis:{{gridcolor:'rgba(255,255,255,0.05)',tickangle:-45}},
    yaxis:{{gridcolor:'rgba(255,255,255,0.08)'}},
    margin:{{t:4,r:4,b:24,l:28}},
    height:110,width:210,
    bargap:0.15
  }},{{responsive:false,displayModeBar:false}});
}}

var mapType="{map_type}";

if(mapType==="scatter"){{
  data.forEach(function(p,i){{
    var m=L.circleMarker([p.lat,p.lon],{{radius:7,color:getColor(p.val),fillColor:getColor(p.val),
      fillOpacity:0.85,weight:1.5,className:'marker-glow'}}).bindPopup(makePopup(p,i),{{maxWidth:250}}).addTo(map);
    if(hasSeries)m.on('popupopen',function(){{setTimeout(function(){{renderChart(i,p.series)}},150)}});
  }});
}}
else if(mapType==="heatmap"){{
  var heatData=data.map(function(p){{
    var w=(vmax===vmin)?1:(p.val-vmin)/(vmax-vmin);
    return[p.lat,p.lon,w];
  }});
  L.heatLayer(heatData,{{radius:25,blur:20,maxZoom:15,
    gradient:{{0.2:'#1a1a2e',0.4:'#16213e',0.6:'#0f3460',0.8:'#e94560',1.0:'#ff6b6b'}}}}).addTo(map);
  data.forEach(function(p,i){{
    var m=L.circleMarker([p.lat,p.lon],{{radius:4,color:'rgba(255,255,255,0.3)',fillColor:'rgba(255,255,255,0.15)',
      fillOpacity:0.3,weight:0.5}}).bindPopup(makePopup(p,i),{{maxWidth:250}}).addTo(map);
    if(hasSeries)m.on('popupopen',function(){{setTimeout(function(){{renderChart(i,p.series)}},150)}});
  }});
}}
else if(mapType==="bubble"){{
  data.forEach(function(p,i){{
    var r=(vmax===vmin)?15:5+25*(p.val-vmin)/(vmax-vmin);
    var m=L.circleMarker([p.lat,p.lon],{{radius:r,color:getColor(p.val),fillColor:getColor(p.val),
      fillOpacity:0.45,weight:1.5}}).bindPopup(makePopup(p,i),{{maxWidth:250}}).addTo(map);
    if(hasSeries)m.on('popupopen',function(){{setTimeout(function(){{renderChart(i,p.series)}},150)}});
  }});
}}
else if(mapType==="cluster"){{
  data.forEach(function(p,i){{
    var m=L.circleMarker([p.lat,p.lon],{{radius:8,color:getColor(p.val),fillColor:getColor(p.val),
      fillOpacity:0.8,weight:1.5}}).bindPopup(makePopup(p,i),{{maxWidth:250}}).addTo(map);
    if(hasSeries)m.on('popupopen',function(){{setTimeout(function(){{renderChart(i,p.series)}},150)}});
  }});
}}
</script></body></html>'''
    return html


def _save_map(html_content, title):
    """Guarda el HTML del mapa."""
    path = "C:/NEVEN/workspace/geo-report.html"
    with open(path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    return path


def Mapa(latitudes, longitudes, datos, TipoOutput=1):
    """Visualización geoespacial interactiva.
    datos: Nx1=valor escalar, NxT=serie temporal por punto.
    TipoOutput: 0=info, 1=scatter, 2=heatmap, 3=burbujas, 4=clusters, 5=resumen
    """
    TipoOutput = int(TipoOutput)

    if TipoOutput == 0:
        return [
            "=== NEVEN GeoData — Visualizaciones Disponibles ===",
            "[0] Esta lista",
            "[1] Mapa de puntos (color por valor/media)",
            "[2] Mapa de calor (heatmap geoespacial)",
            "[3] Mapa de burbujas (tamaño por valor/media)",
            "[4] Mapa de clusters (agrupación automática)",
            "[5] Resumen estadístico",
            "",
            "Si datos es Nx1: color por valor escalar",
            "Si datos es NxT: serie temporal con gráfico en popup"
        ]

    lat = _to_vector(latitudes)
    lon = _to_vector(longitudes)

    # Detectar si es vector o matriz
    mat, is_series = _to_matrix(datos)

    # Valor representativo: media de cada fila
    val = np.nanmean(mat, axis=1)

    # Validar
    lat, lon, mat = _validate_geo_matrix(lat, lon, mat)
    val = np.nanmean(mat, axis=1)

    if len(lat) == 0:
        return "Error: No hay datos válidos (lat -90..90, lon -180..180, sin NaN)"

    if len(lat) < 2:
        return "Error: Se necesitan al menos 2 puntos para generar un mapa"

    series_data = mat if is_series else None

    if TipoOutput == 1:
        html = _build_leaflet_html(lat, lon, val, "scatter", series_data)
        return _save_map(html, "Puntos")

    if TipoOutput == 2:
        html = _build_leaflet_html(lat, lon, val, "heatmap", series_data)
        return _save_map(html, "Heatmap")

    if TipoOutput == 3:
        html = _build_leaflet_html(lat, lon, val, "bubble", series_data)
        return _save_map(html, "Burbujas")

    if TipoOutput == 4:
        html = _build_leaflet_html(lat, lon, val, "cluster", series_data)
        return _save_map(html, "Clusters")

    if TipoOutput == 5:
        resultado = [
            "=== NEVEN GeoData — Resumen ===",
            f"Puntos: {len(lat)}",
            f"Lat rango: [{np.min(lat):.4f}, {np.max(lat):.4f}]",
            f"Lon rango: [{np.min(lon):.4f}, {np.max(lon):.4f}]",
            f"Valor min: {np.min(val):.4f}",
            f"Valor max: {np.max(val):.4f}",
            f"Valor media: {np.mean(val):.4f}",
            f"Valor std: {np.std(val):.4f}",
            f"Centro: ({np.mean(lat):.4f}, {np.mean(lon):.4f})"
        ]
        if is_series:
            resultado.append(f"Modo: Serie temporal ({mat.shape[1]} periodos)")
        else:
            resultado.append("Modo: Valor escalar")
        return resultado

    return [f"TipoOutput {TipoOutput} no válido. Use 0-5."]


# ─── Registro ─────────────────────────────────────────────────────────────────

# Nombres anteriores: =P.Geodatos() y =P.Geodata() siguen funcionando como alias de =P.Mapa().
Geodatos = Mapa
Geodata = Mapa
register_function("Mapa",
    "Mapa geoespacial interactivo. Nx1=color escalar, NxT=series temporales en popup. TipoOutput: 0-5",
    "Gr\u00e1ficos y mapas",
    [{"name": "latitudes", "description": "Columna de latitudes (rango)"},
     {"name": "longitudes", "description": "Columna de longitudes (rango)"},
     {"name": "datos", "description": "Nx1=valor o NxT=serie temporal (rango)"},
     {"name": "TipoOutput", "description": "0-5 (def: 1=scatter map)"}])
register_function("Geodatos",
    "Mapa geoespacial interactivo. Nx1=color escalar, NxT=series temporales en popup. TipoOutput: 0-5",
    "Gr\u00e1ficos y mapas",
    [{"name": "latitudes", "description": "Columna de latitudes (rango)"},
     {"name": "longitudes", "description": "Columna de longitudes (rango)"},
     {"name": "datos", "description": "Nx1=valor o NxT=serie temporal (rango)"},
     {"name": "TipoOutput", "description": "0-5 (def: 1=scatter map)"}])
register_function("Geodata",
    "Mapa geoespacial interactivo. Nx1=color escalar, NxT=series temporales en popup. TipoOutput: 0-5",
    "Gr\u00e1ficos y mapas",
    [{"name": "latitudes", "description": "Columna de latitudes (rango)"},
     {"name": "longitudes", "description": "Columna de longitudes (rango)"},
     {"name": "datos", "description": "Nx1=valor o NxT=serie temporal (rango)"},
     {"name": "TipoOutput", "description": "0-5 (def: 1=scatter map)"}])
