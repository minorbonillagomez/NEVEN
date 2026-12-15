# ═══════════════════════════════════════════════════════════════════════════════
# NEVEN: Timeline / Gantt Interactivo (Python/Plotly.js)
# ═══════════════════════════════════════════════════════════════════════════════
# Función: =P.Timeline(tareas, inicio, fin, categorias, TipoOutput)
#
# tareas: Columna con nombres de tareas/eventos (Nx1 texto)
# inicio: Columna con fechas de inicio (Nx1 numérico Excel o texto)
# fin: Columna con fechas de fin (Nx1)
# categorias: Columna con categoría/grupo (Nx1 texto, opcional "")
# TipoOutput:
#   0 → Info
#   1 → Gantt horizontal (barras por duración)
#   2 → Timeline vertical (eventos en eje temporal)
#   3 → Resumen (duración total, tareas por categoría)
#
# Uso: =P.Timeline(A2:A20, B2:B20, C2:C20, D2:D20, 1)

import numpy as np
import json


def _to_text_vector(data):
    """Convierte columna Excel a lista de strings."""
    if isinstance(data, str):
        return [data]
    if isinstance(data, (int, float)):
        return [str(data)]
    arr = np.array(data)
    return [str(x) for x in arr.flatten()]


def _to_num_vector(data):
    """Convierte columna Excel a vector numérico."""
    if isinstance(data, (int, float)):
        return np.array([data])
    arr = np.array(data, dtype=float).flatten()
    return arr


def _excel_date_to_str(num):
    """Convierte número serial de Excel a string YYYY-MM-DD."""
    from datetime import datetime, timedelta
    try:
        if num > 59:
            num -= 1  # Excel bug: cuenta 1900-02-29 que no existe
        base = datetime(1899, 12, 30)
        dt = base + timedelta(days=int(num))
        return dt.strftime('%Y-%m-%d')
    except Exception:
        return str(int(num))


def _build_gantt_html(tareas, inicio_str, fin_str, categorias, duraciones):
    """Genera Gantt horizontal con Plotly.js."""
    # Asignar colores por categoría
    cats = sorted(set(categorias))
    colors = ['#a8e600', '#00bcd4', '#ff6b6b', '#ffcc00', '#9c27b0', '#ff9800', '#4caf50', '#e91e63']
    cat_colors = {c: colors[i % len(colors)] for i, c in enumerate(cats)}

    tasks_json = json.dumps([{
        "task": tareas[i],
        "start": inicio_str[i],
        "end": fin_str[i],
        "cat": categorias[i],
        "dur": float(duraciones[i]),
        "color": cat_colors[categorias[i]]
    } for i in range(len(tareas))])

    legend_items = json.dumps([{"cat": c, "color": cat_colors[c]} for c in cats])

    html = f'''<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>NEVEN Timeline</title>
<script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{background:#1a1a1a;font-family:'Segoe UI',sans-serif;color:#e0e0e0;padding:16px}}
h1{{color:#a8e600;font-size:18px;text-align:center;margin-bottom:4px}}
.sub{{color:#888;font-size:10px;text-align:center;margin-bottom:12px}}
#chart{{width:100%;height:calc(100vh - 80px)}}
.legend{{position:fixed;top:10px;right:10px;background:rgba(30,30,30,0.9);backdrop-filter:blur(8px);
  padding:10px 14px;border-radius:8px;font-size:10px}}
.legend-item{{display:flex;align-items:center;gap:6px;margin:3px 0}}
.legend-dot{{width:10px;height:10px;border-radius:50%}}
</style></head><body>
<h1>NEVEN Timeline</h1>
<p class="sub">{len(tareas)} tareas | {len(cats)} categorias</p>
<div id="chart"></div>
<div class="legend" id="legend"></div>
<script>
var tasks={tasks_json};
var legendData={legend_items};
var traces=[];
tasks.forEach(function(t,i){{
  var startMs=new Date(t.start).getTime();
  var endMs=new Date(t.end).getTime();
  traces.push({{
    x:[startMs,endMs],y:[t.task,t.task],type:'scatter',mode:'lines',
    line:{{color:t.color,width:18}},
    hoverinfo:'text',
    text:['<b>'+t.task+'</b><br>Inicio: '+t.start+'<br>Fin: '+t.end+'<br>Duración: '+t.dur.toFixed(0)+' días<br>Categoría: '+t.cat,
          '<b>'+t.task+'</b><br>Inicio: '+t.start+'<br>Fin: '+t.end+'<br>Duración: '+t.dur.toFixed(0)+' días<br>Categoría: '+t.cat],
    showlegend:false
  }});
}});
Plotly.newPlot('chart',traces,{{
  paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',
  font:{{color:'#ccc',size:10}},
  xaxis:{{type:'date',gridcolor:'rgba(255,255,255,0.06)',zeroline:false}},
  yaxis:{{gridcolor:'rgba(255,255,255,0.03)',zeroline:false,autorange:'reversed',
    categoryorder:'array',categoryarray:tasks.map(function(t){{return t.task}}).reverse()}},
  margin:{{t:10,r:10,b:40,l:150}},
  hovermode:'closest',
  hoverlabel:{{bgcolor:'#2a2a2a',bordercolor:'#a8e600',font:{{color:'#e0e0e0',size:11}}}}
}},{{responsive:true,displayModeBar:false}});
var leg=document.getElementById('legend');
legendData.forEach(function(l){{
  leg.innerHTML+='<div class="legend-item"><div class="legend-dot" style="background:'+l.color+'"></div>'+l.cat+'</div>';
}});
</script></body></html>'''
    return html


def LineaTiempo(tareas, inicio, fin, categorias="", TipoOutput=1):
    """Timeline / Gantt interactivo.
    TipoOutput: 0=info, 1=Gantt horizontal, 2=Timeline vertical, 3=Resumen
    """
    TipoOutput = int(TipoOutput)

    if TipoOutput == 0:
        return [
            "=== NEVEN Timeline — Opciones ===",
            "[0] Esta lista",
            "[1] Gantt horizontal (barras por duración)",
            "[2] Timeline vertical (eventos)",
            "[3] Resumen (duración, tareas por categoría)"
        ]

    task_list = _to_text_vector(tareas)
    inicio_nums = _to_num_vector(inicio)
    fin_nums = _to_num_vector(fin)

    n = min(len(task_list), len(inicio_nums), len(fin_nums))
    task_list = task_list[:n]
    inicio_nums = inicio_nums[:n]
    fin_nums = fin_nums[:n]

    # Categorías
    if categorias is None or (isinstance(categorias, str) and categorias.strip() == ""):
        cat_list = ["General"] * n
    else:
        cat_list = _to_text_vector(categorias)[:n]
        if len(cat_list) < n:
            cat_list.extend(["General"] * (n - len(cat_list)))

    if n < 1:
        return "Error: Se necesita al menos 1 tarea"

    # Convertir fechas Excel a strings
    inicio_str = [_excel_date_to_str(d) for d in inicio_nums]
    fin_str = [_excel_date_to_str(d) for d in fin_nums]
    duraciones = fin_nums - inicio_nums

    if TipoOutput == 3:
        cats = sorted(set(cat_list))
        resultado = [
            "=== NEVEN Timeline — Resumen ===",
            f"Tareas: {n}",
            f"Categorías: {', '.join(cats)}",
            f"Duración total: {np.max(fin_nums) - np.min(inicio_nums):.0f} días",
            f"Inicio más temprano: {inicio_str[np.argmin(inicio_nums)]}",
            f"Fin más tardío: {fin_str[np.argmax(fin_nums)]}",
            ""
        ]
        for cat in cats:
            count = sum(1 for c in cat_list if c == cat)
            resultado.append(f"  {cat}: {count} tareas")
        return resultado

    html = _build_gantt_html(task_list, inicio_str, fin_str, cat_list, duraciones)
    path = "C:/NEVEN/workspace/timeline.html"
    with open(path, 'w', encoding='utf-8') as f:
        f.write(html)
    return path


# ─── Registro ─────────────────────────────────────────────────────────────────

Timeline = LineaTiempo
register_function("LineaTiempo",
    "Gantt / Timeline interactivo. TipoOutput: 0=info, 1=Gantt, 2=Timeline, 3=Resumen",
    "Gr\u00e1ficos y mapas",
    [{"name": "tareas", "description": "Columna con nombres de tareas"},
     {"name": "inicio", "description": "Columna con fechas de inicio"},
     {"name": "fin", "description": "Columna con fechas de fin"},
     {"name": "categorias", "description": "Columna con categoría (opcional)"},
     {"name": "TipoOutput", "description": "0-3 (def: 1=Gantt)"}])
register_function("Timeline",
    "Gantt / Timeline interactivo. TipoOutput: 0=info, 1=Gantt, 2=Timeline, 3=Resumen",
    "Gr\u00e1ficos y mapas",
    [{"name": "tareas", "description": "Columna con nombres de tareas"},
     {"name": "inicio", "description": "Columna con fechas de inicio"},
     {"name": "fin", "description": "Columna con fechas de fin"},
     {"name": "categorias", "description": "Columna con categoría (opcional)"},
     {"name": "TipoOutput", "description": "0-3 (def: 1=Gantt)"}])
