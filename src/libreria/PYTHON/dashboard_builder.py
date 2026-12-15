# ═══════════════════════════════════════════════════════════════════════════════
# NEVEN: Dashboard Builder (Python/Plotly.js)
# ═══════════════════════════════════════════════════════════════════════════════
# Función: =P.Dashboard(datos, encabezados, layout, TipoOutput)
#
# datos: Rango rectangular NxM (N filas, M columnas de datos)
# encabezados: Fila con nombres de columnas (1xM) o "" para auto
# layout: "2x2", "1x3", "3x1", "2x1", "1x2", "auto" (def: "auto")
# TipoOutput:
#   0 → Lista de opciones
#   1 → Dashboard paneles (auto-detectado)
#   2 → Dashboard barras
#   3 → Dashboard líneas
#   4 → Correlaciones (heatmap clickeable + scatter)
#   5 → Resumen estadístico
#
# Tabs en el viewer: Paneles | Correlaciones | Scatter Matrix
#
# Uso: =P.Dashboard(A1:F101, A1:F1, "2x2", 1)

import numpy as np
import json


def _to_matrix_d(data):
    """Convierte rango Excel a matriz 2D."""
    if isinstance(data, (int, float)):
        return np.array([[data]])
    arr = np.array(data, dtype=float)
    if arr.ndim == 1:
        arr = arr.reshape(-1, 1)
    return arr


def _get_headers(enc, ncols):
    """Extrae nombres de columnas."""
    if enc is None or (isinstance(enc, str) and enc.strip() == ""):
        return [f"Var {i+1}" for i in range(ncols)]
    if isinstance(enc, (list, np.ndarray)):
        arr = np.array(enc).flatten()
        return [str(x) for x in arr[:ncols]]
    return [f"Var {i+1}" for i in range(ncols)]


def _detect_chart_type(col):
    """Auto-detecta tipo de gráfico ideal para una columna."""
    n = len(col)
    valid = col[np.isfinite(col)]
    if len(valid) == 0:
        return "bar"
    unique = len(np.unique(valid))
    if unique <= 10 and n > 10:
        return "bar"
    diffs = np.diff(valid)
    if len(diffs) > 3:
        trend = abs(np.corrcoef(np.arange(len(valid)), valid)[0, 1])
        if trend > 0.5:
            return "line"
    return "bar"


def _parse_layout(layout, n_cols):
    """Parse layout string to grid dimensions."""
    if not isinstance(layout, str) or layout.strip() == "" or layout == "auto":
        if n_cols <= 2:
            return 1, n_cols
        elif n_cols <= 4:
            return 2, 2
        elif n_cols <= 6:
            return 2, 3
        else:
            return 3, 3
    parts = layout.lower().replace(" ", "").split("x")
    grid_r = int(parts[0]) if len(parts) > 0 and parts[0].isdigit() else 2
    grid_c = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 2
    return grid_r, grid_c


def _build_unified_dashboard(data, headers, layout, chart_types, corr_matrix, active_tab=0):
    """Genera HTML unificado con 3 tabs: Paneles, Correlaciones, Scatter Matrix."""
    n_rows, n_cols = data.shape
    grid_r, grid_c = _parse_layout(layout, n_cols)
    max_panels = grid_r * grid_c
    panels = min(n_cols, max_panels)

    # Panel charts data
    charts_json = []
    for i in range(panels):
        col = data[:, i]
        valid = col[np.isfinite(col)]
        ct = chart_types[i] if i < len(chart_types) else "bar"
        charts_json.append({
            "title": headers[i] if i < len(headers) else f"Var {i+1}",
            "type": ct,
            "values": [float(x) for x in valid],
            "mean": float(np.mean(valid)) if len(valid) > 0 else 0,
            "std": float(np.std(valid)) if len(valid) > 0 else 0,
            "min": float(np.min(valid)) if len(valid) > 0 else 0,
            "max": float(np.max(valid)) if len(valid) > 0 else 0
        })
    charts_data = json.dumps(charts_json)

    # Correlation data
    corr_json = json.dumps(corr_matrix.tolist())
    headers_json = json.dumps(headers[:n_cols])
    data_json = json.dumps(data.tolist())

    html = f'''<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>NEVEN Dashboard</title>
<script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{background:#1a1a1a;font-family:'Segoe UI',sans-serif;color:#e0e0e0;overflow:hidden}}
.tabs{{display:flex;gap:0;padding:8px 12px 0;background:#111}}
.tab{{padding:8px 18px;border-radius:6px 6px 0 0;cursor:pointer;font-size:11px;font-weight:600;
  color:#888;background:#222;border:1px solid #333;border-bottom:none;transition:all 0.2s}}
.tab:hover{{color:#a8e600}}
.tab.active{{background:#1a1a1a;color:#a8e600;border-color:#a8e600;border-bottom:1px solid #1a1a1a}}
.tab-content{{display:none;height:calc(100vh - 44px);padding:12px;overflow:auto}}
.tab-content.active{{display:block}}
.header{{text-align:center;margin-bottom:10px}}
.header h2{{color:#a8e600;font-size:14px;font-weight:700}}
.header p{{color:#666;font-size:9px}}
/* Tab 1: Paneles */
.grid-panels{{display:grid;grid-template-columns:repeat({grid_c},1fr);grid-template-rows:repeat({grid_r},1fr);
  gap:10px;height:calc(100% - 40px)}}
.panel{{background:rgba(40,40,40,0.8);border-radius:8px;padding:10px;display:flex;flex-direction:column;
  border:1px solid rgba(168,230,0,0.1)}}
.panel-title{{color:#a8e600;font-size:10px;text-transform:uppercase;letter-spacing:1px;margin-bottom:4px;font-weight:600}}
.panel-stats{{color:#888;font-size:9px;margin-bottom:4px}}
.panel-chart{{flex:1;min-height:0}}
/* Tab 2: Correlaciones */
.corr-container{{display:grid;grid-template-columns:1fr 1fr;gap:12px;height:calc(100% - 40px)}}
.corr-panel{{background:rgba(40,40,40,0.8);border-radius:8px;padding:12px;display:flex;flex-direction:column;
  border:1px solid rgba(168,230,0,0.1)}}
.corr-panel-title{{color:#a8e600;font-size:10px;text-transform:uppercase;letter-spacing:1px;margin-bottom:6px;font-weight:600}}
.corr-chart{{flex:1;min-height:0}}
.eq-bar{{text-align:center;color:#ff6b6b;font-size:11px;margin-top:4px;font-weight:600}}
/* Tab 3 removed */
</style></head><body>
<div class="tabs">
  <div class="tab{' active' if active_tab==0 else ''}" onclick="switchTab(0)">Paneles</div>
  <div class="tab{' active' if active_tab==1 else ''}" onclick="switchTab(1)">Correlaciones</div>
</div>

<!-- TAB 1: Paneles -->
<div class="tab-content{'  active' if active_tab==0 else ''}" id="tab0">
  <div class="header"><h2>Dashboard</h2><p>{panels} variables | {n_rows} obs | {grid_r}x{grid_c}</p></div>
  <div class="grid-panels" id="panels-grid"></div>
</div>

<!-- TAB 2: Correlaciones -->
<div class="tab-content{' active' if active_tab==1 else ''}" id="tab1">
  <div class="header"><h2>Explorador de Correlaciones</h2><p>Click celda del heatmap para ver scatter</p></div>
  <div class="corr-container">
    <div class="corr-panel"><div class="corr-panel-title">Matriz r</div><div class="corr-chart" id="heatmap"></div></div>
    <div class="corr-panel"><div class="corr-panel-title" id="scatter-title">Seleccione un par</div><div class="corr-chart" id="scatter"></div><div class="eq-bar" id="eq-bar"></div></div>
  </div>
</div>

<script>
var charts={charts_data};
var corr={corr_json};
var headers={headers_json};
var rawData={data_json};
var nVars=headers.length;
var rendered=[false,false];

function switchTab(idx){{
  document.querySelectorAll('.tab').forEach(function(t,i){{t.classList.toggle('active',i===idx)}});
  document.querySelectorAll('.tab-content').forEach(function(t,i){{t.classList.toggle('active',i===idx)}});
  if(!rendered[idx])renderTab(idx);
}}

function renderTab(idx){{
  rendered[idx]=true;
  if(idx===0)renderPanels();
  if(idx===1)renderCorrelations();
}}

function getColor(v,vmin,vmax){{
  var t=(vmax===vmin)?0.5:(v-vmin)/(vmax-vmin);
  t=Math.max(0,Math.min(1,t));
  var r,g,b;
  if(t<0.5){{r=Math.round(168+(255-168)*(t*2));g=Math.round(230+(204-230)*(t*2));b=0;}}
  else{{r=255;g=Math.round(204-204*((t-0.5)*2));b=Math.round(68*((t-0.5)*2));}}
  return 'rgb('+r+','+g+','+b+')';
}}

// ─── TAB 1: Paneles ───
function renderPanels(){{
  var grid=document.getElementById('panels-grid');
  charts.forEach(function(c,i){{
    var panel=document.createElement('div');panel.className='panel';
    panel.innerHTML='<div class="panel-title">'+c.title+'</div>'
      +'<div class="panel-stats">\u03bc='+c.mean.toFixed(2)+' | \u03c3='+c.std.toFixed(2)+' | ['+c.min.toFixed(1)+','+c.max.toFixed(1)+']</div>'
      +'<div class="panel-chart" id="ch-'+i+'"></div>';
    grid.appendChild(panel);
  }});
  charts.forEach(function(c,i){{
    var el=document.getElementById('ch-'+i);
    var x=[];for(var j=0;j<c.values.length;j++)x.push(j+1);
    var trace;
    if(c.type==='line')trace={{x:x,y:c.values,type:'scatter',mode:'lines',line:{{color:'#a8e600',width:2}},fill:'tozeroy',fillcolor:'rgba(168,230,0,0.1)'}};
    else trace={{x:x,y:c.values,type:'bar',marker:{{color:'rgba(168,230,0,0.7)',line:{{color:'#a8e600',width:0.5}}}}}};
    Plotly.newPlot(el,[trace],{{paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',font:{{color:'#888',size:8}},
      xaxis:{{gridcolor:'rgba(255,255,255,0.05)',zeroline:false}},yaxis:{{gridcolor:'rgba(255,255,255,0.08)',zeroline:false}},
      margin:{{t:4,r:8,b:20,l:35}},bargap:0.2}},{{responsive:true,displayModeBar:false}});
  }});
}}

// ─── TAB 2: Correlaciones ───
function renderCorrelations(){{
  var zText=corr.map(function(row){{return row.map(function(v){{return v.toFixed(2)}});}});
  var fontColors=corr.map(function(row){{return row.map(function(v){{
    return Math.abs(v)<0.4?'#ffffff':'#1a1a1a';
  }});}});
  Plotly.newPlot('heatmap',[{{z:corr,x:headers,y:headers.slice().reverse(),type:'heatmap',
    colorscale:[[0,'#ff4444'],[0.25,'#ff8866'],[0.5,'#333333'],[0.75,'#66cc88'],[1,'#a8e600']],
    zmin:-1,zmax:1,text:zText,texttemplate:'%{{text}}',
    textfont:{{size:nVars>8?9:12,color:fontColors}},
    hovertemplate:'%{{x}} vs %{{y}}<br>r = %{{z:.4f}}<extra></extra>',
    showscale:true,colorbar:{{title:'r',titlefont:{{color:'#888',size:10}},tickfont:{{color:'#888',size:9}},outlinewidth:0,thickness:12}}
  }}],{{paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',font:{{color:'#ccc',size:9}},
    xaxis:{{side:'bottom',tickangle:-45}},yaxis:{{}},margin:{{t:5,r:60,b:60,l:60}},
    hoverlabel:{{bgcolor:'#2a2a2a',bordercolor:'#a8e600',font:{{color:'#e0e0e0',size:11}}}}
  }},{{responsive:true,displayModeBar:false}});

  document.getElementById('heatmap').on('plotly_click',function(ev){{
    var pt=ev.points[0];var xi=headers.indexOf(pt.x);
    var yi=headers.indexOf(headers[nVars-1-pt.pointIndex[0]]);
    if(xi<0||yi<0||xi===yi)return;showScatter(xi,yi,pt.z);
  }});
}}

function showScatter(xi,yi,r){{
  var xData=rawData.map(function(row){{return row[xi]}});
  var yData=rawData.map(function(row){{return row[yi]}});
  document.getElementById('scatter-title').textContent=headers[xi]+' vs '+headers[yi];
  var n=xData.length,sx=0,sy=0,sxx=0,sxy=0;
  for(var i=0;i<n;i++){{sx+=xData[i];sy+=yData[i];sxx+=xData[i]*xData[i];sxy+=xData[i]*yData[i];}}
  var slope=(n*sxy-sx*sy)/(n*sxx-sx*sx);var intercept=(sy-slope*sx)/n;
  var xMin=Math.min.apply(null,xData),xMax=Math.max.apply(null,xData);
  var eqText='y = '+slope.toFixed(3)+'x '+(intercept>=0?'+ ':'- ')+Math.abs(intercept).toFixed(3)+'  |  r\u00b2 = '+(r*r).toFixed(4);
  document.getElementById('eq-bar').textContent=eqText;

  Plotly.newPlot('scatter',[
    {{x:xData,y:yData,type:'scatter',mode:'markers',marker:{{color:'#a8e600',size:6,opacity:0.7}},
      hovertemplate:headers[xi]+': %{{x:.2f}}<br>'+headers[yi]+': %{{y:.2f}}<extra></extra>'}},
    {{x:[xMin,xMax],y:[intercept+slope*xMin,intercept+slope*xMax],type:'scatter',mode:'lines',
      line:{{color:'#ff6b6b',width:2,dash:'dash'}},hoverinfo:'skip',showlegend:false}}
  ],{{paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',font:{{color:'#888',size:9}},
    xaxis:{{title:headers[xi],gridcolor:'rgba(255,255,255,0.06)',zeroline:false}},
    yaxis:{{title:headers[yi],gridcolor:'rgba(255,255,255,0.08)',zeroline:false}},
    margin:{{t:10,r:10,b:40,l:45}},showlegend:false,
    hoverlabel:{{bgcolor:'#2a2a2a',bordercolor:'#a8e600',font:{{color:'#e0e0e0',size:11}}}}
  }},{{responsive:true,displayModeBar:false}});
}}

// Render active tab on load
renderTab({active_tab});
</script></body></html>'''
    return html


def Dashboard(datos, encabezados="", layout="auto", TipoOutput=1):
    """Dashboard unificado: Paneles + Correlaciones + Scatter Matrix.
    TipoOutput: 0=info, 1=paneles auto, 2=barras, 3=lineas, 4=correlaciones, 5=resumen
    """
    TipoOutput = int(TipoOutput)

    if TipoOutput == 0:
        return [
            "=== NEVEN Dashboard ===",
            "[0] Esta lista",
            "[1] Paneles auto-detectados (abre Tab Paneles)",
            "[2] Paneles todo barras",
            "[3] Paneles todo lineas",
            "[4] Correlaciones (abre Tab Correlaciones)",
            "[5] Resumen estadistico",
            "",
            "Tabs: Paneles | Correlaciones | Scatter Matrix",
            "Layouts: auto, 1x2, 2x1, 2x2, 2x3, 3x2, 3x3"
        ]

    data = _to_matrix_d(datos)
    n_rows, n_cols = data.shape
    headers = _get_headers(encabezados, n_cols)

    if isinstance(layout, (int, float)):
        TipoOutput = int(layout)
        layout = "auto"
    if not isinstance(layout, str):
        layout = "auto"

    if n_cols < 2 or n_rows < 3:
        return "Error: Se necesitan al menos 2 variables y 3 observaciones"

    if TipoOutput == 5:
        resultado = ["=== NEVEN Dashboard — Resumen ==="]
        for i in range(min(n_cols, 12)):
            col = data[:, i]
            valid = col[np.isfinite(col)]
            if len(valid) > 0:
                resultado.append(f"  {headers[i]}: media={np.mean(valid):.2f}, std={np.std(valid):.2f}, [{np.min(valid):.1f}, {np.max(valid):.1f}]")
        return resultado

    # Chart types
    if TipoOutput == 2:
        chart_types = ["bar"] * n_cols
    elif TipoOutput == 3:
        chart_types = ["line"] * n_cols
    else:
        chart_types = [_detect_chart_type(data[:, i]) for i in range(n_cols)]

    # Correlation matrix
    corr_matrix = np.corrcoef(data, rowvar=False)
    corr_matrix = np.nan_to_num(corr_matrix, nan=0.0)

    # Active tab: 0=paneles, 1=correlaciones
    active_tab = 1 if TipoOutput == 4 else 0

    html = _build_unified_dashboard(data, headers, layout, chart_types, corr_matrix, active_tab)
    path = "C:/NEVEN/workspace/dashboard.html"
    with open(path, 'w', encoding='utf-8') as f:
        f.write(html)
    return path


# ─── Registro ─────────────────────────────────────────────────────────────────

register_function("Dashboard",
    "Dashboard: Paneles + Correlaciones + Scatter. TipoOutput: 0=info, 1=paneles, 2=barras, 3=lineas, 4=correlaciones, 5=resumen",
    "Gr\u00e1ficos y mapas",
    [{"name": "datos", "description": "Rango NxM con datos numéricos"},
     {"name": "encabezados", "description": "Fila con nombres (opcional)"},
     {"name": "layout", "description": "auto, 2x2, 1x3, etc (def: auto)"},
     {"name": "TipoOutput", "description": "0-5 (def: 1=paneles)"}])
