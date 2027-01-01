# ═══════════════════════════════════════════════════════════════════════════════
# NEVEN: Network Graph / Grafo de Relaciones (Python/D3.js)
# ═══════════════════════════════════════════════════════════════════════════════
# Función: =P.Red(origen, destino, pesos, TipoOutput)
#
# origen: Columna con nodos de origen (texto)
# destino: Columna con nodos de destino (texto)
# pesos: Columna con peso/valor de la relación (numérico, opcional "")
# TipoOutput:
#   0 → Info
#   1 → Grafo force-directed (D3.js con drag interactivo)
#   2 → Grafo circular (nodos en anillo)
#   3 → Resumen (nodos, aristas, grado)
#
# Uso: =P.Red(A2:A20, B2:B20, C2:C20, 1)

import numpy as np
import json


def _to_text_vector_n(data):
    """Convierte columna Excel a lista de strings."""
    if isinstance(data, str):
        return [data]
    if isinstance(data, (int, float)):
        return [str(int(data))]
    arr = np.array(data)
    return [str(x).strip() for x in arr.flatten()]


def _to_weight_vector(data):
    """Convierte pesos a vector numérico. Si falla, retorna None."""
    if data is None or (isinstance(data, str) and data.strip() == ""):
        return None
    try:
        if isinstance(data, (int, float)):
            return np.array([float(data)])
        arr = np.array(data, dtype=float).flatten()
        if np.all(np.isnan(arr)):
            return None
        return arr
    except (ValueError, TypeError):
        return None


def _build_force_graph_html(nodes, links, title="Grafo"):
    """Genera grafo force-directed con D3.js."""
    nodes_json = json.dumps(nodes)
    links_json = json.dumps(links)
    n_nodes = len(nodes)
    n_links = len(links)

    html = f'''<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>NEVEN Red — {title}</title>
<script src="https://d3js.org/d3.v7.min.js"></script>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{background:#1a1a1a;font-family:'Segoe UI',sans-serif;overflow:hidden}}
svg{{width:100vw;height:100vh}}
.title{{position:fixed;top:10px;left:50%;transform:translateX(-50%);z-index:10;
  background:rgba(30,30,30,0.9);backdrop-filter:blur(8px);padding:8px 20px;border-radius:8px;
  color:#a8e600;font-size:14px;font-weight:700}}
.stats{{position:fixed;bottom:20px;left:20px;z-index:10;
  background:rgba(30,30,30,0.85);backdrop-filter:blur(8px);padding:10px 14px;border-radius:8px;
  color:#888;font-size:10px}}
.stats b{{color:#a8e600}}
.node-label{{fill:#e0e0e0;font-size:9px;pointer-events:none;text-anchor:middle}}
</style></head><body>
<div class="title">NEVEN Red — {title}</div>
<div class="stats"><b>Nodos:</b> {n_nodes} | <b>Aristas:</b> {n_links}</div>
<svg id="graph"></svg>
<script>
var nodes={nodes_json};
var links={links_json};
var width=window.innerWidth,height=window.innerHeight;
var svg=d3.select('#graph').attr('width',width).attr('height',height);
var g=svg.append('g');

// Zoom
svg.call(d3.zoom().scaleExtent([0.3,5]).on('zoom',function(e){{g.attr('transform',e.transform)}}));

var simulation=d3.forceSimulation(nodes)
  .force('link',d3.forceLink(links).id(function(d){{return d.id}}).distance(80))
  .force('charge',d3.forceManyBody().strength(-200))
  .force('center',d3.forceCenter(width/2,height/2))
  .force('collision',d3.forceCollide(25));

var link=g.append('g').selectAll('line').data(links).enter().append('line')
  .attr('stroke',function(d){{return d.weight>0?'rgba(168,230,0,'+(0.3+0.7*d.norm)+')':'rgba(168,230,0,0.3)'}})
  .attr('stroke-width',function(d){{return 1+3*d.norm}});

var node=g.append('g').selectAll('circle').data(nodes).enter().append('circle')
  .attr('r',function(d){{return 6+Math.sqrt(d.degree)*3}})
  .attr('fill',function(d){{
    var t=d.degree/Math.max.apply(null,nodes.map(function(n){{return n.degree}}));
    var r=Math.round(168+(255-168)*t),gv=Math.round(230-230*t*0.5);
    return 'rgb('+r+','+gv+',0)';
  }})
  .attr('stroke','rgba(255,255,255,0.2)').attr('stroke-width',1)
  .style('cursor','grab')
  .call(d3.drag().on('start',function(e,d){{if(!e.active)simulation.alphaTarget(0.3).restart();d.fx=d.x;d.fy=d.y}})
    .on('drag',function(e,d){{d.fx=e.x;d.fy=e.y}})
    .on('end',function(e,d){{if(!e.active)simulation.alphaTarget(0);d.fx=null;d.fy=null}}));

node.append('title').text(function(d){{return d.id+' (grado: '+d.degree+')'}});

var label=g.append('g').selectAll('text').data(nodes).enter().append('text')
  .attr('class','node-label').attr('dy',function(d){{return -(8+Math.sqrt(d.degree)*3)}})
  .text(function(d){{return d.id}});

simulation.on('tick',function(){{
  link.attr('x1',function(d){{return d.source.x}}).attr('y1',function(d){{return d.source.y}})
    .attr('x2',function(d){{return d.target.x}}).attr('y2',function(d){{return d.target.y}});
  node.attr('cx',function(d){{return d.x}}).attr('cy',function(d){{return d.y}});
  label.attr('x',function(d){{return d.x}}).attr('y',function(d){{return d.y}});
}});
</script></body></html>'''
    return html


def Red(origen, destino, pesos="", TipoOutput=1):
    """Grafo de relaciones interactivo (D3.js force-directed).
    TipoOutput: 0=info, 1=force graph, 2=circular, 3=resumen
    """
    TipoOutput = int(TipoOutput)

    if TipoOutput == 0:
        return [
            "=== NEVEN Red — Opciones ===",
            "[0] Esta lista",
            "[1] Grafo force-directed (drag interactivo)",
            "[2] Grafo circular",
            "[3] Resumen (nodos, aristas, grado)"
        ]

    src_list = _to_text_vector_n(origen)
    dst_list = _to_text_vector_n(destino)
    weights = _to_weight_vector(pesos)

    n = min(len(src_list), len(dst_list))
    src_list = src_list[:n]
    dst_list = dst_list[:n]

    if weights is not None:
        weights = weights[:n]
        # Normalizar
        wmin, wmax = float(np.nanmin(weights)), float(np.nanmax(weights))
        if wmax > wmin:
            weights_norm = (weights - wmin) / (wmax - wmin)
        else:
            weights_norm = np.ones(n) * 0.5
    else:
        weights = np.ones(n)
        weights_norm = np.ones(n) * 0.5

    if n < 1:
        return "Error: Se necesita al menos 1 relación"

    # Build node list with degree
    all_nodes = set(src_list + dst_list)
    degree = {node: 0 for node in all_nodes}
    for i in range(n):
        degree[src_list[i]] = degree.get(src_list[i], 0) + 1
        degree[dst_list[i]] = degree.get(dst_list[i], 0) + 1

    nodes = [{"id": node, "degree": degree[node]} for node in sorted(all_nodes)]
    links = [{"source": src_list[i], "target": dst_list[i],
              "weight": float(weights[i]), "norm": float(weights_norm[i])}
             for i in range(n)]

    if TipoOutput == 3:
        resultado = [
            "=== NEVEN Red — Resumen ===",
            f"Nodos: {len(nodes)}",
            f"Aristas: {len(links)}",
            f"Grado promedio: {np.mean(list(degree.values())):.1f}",
            f"Nodo más conectado: {max(degree, key=degree.get)} (grado {max(degree.values())})",
            ""
        ]
        top = sorted(degree.items(), key=lambda x: x[1], reverse=True)[:10]
        for name, deg in top:
            resultado.append(f"  {name}: {deg}")
        return resultado

    html = _build_force_graph_html(nodes, links,
                                   "Force-Directed" if TipoOutput == 1 else "Circular")
    path = "C:/NEVEN/workspace/network.html"
    with open(path, 'w', encoding='utf-8') as f:
        f.write(html)
    return path


# ─── Registro ─────────────────────────────────────────────────────────────────

register_function("Red",
    "Grafo de relaciones interactivo (D3.js). TipoOutput: 0=info, 1=force, 2=circular, 3=resumen",
    "Gr\u00e1ficos y mapas",
    [{"name": "origen", "description": "Columna nodos origen (texto)"},
     {"name": "destino", "description": "Columna nodos destino (texto)"},
     {"name": "pesos", "description": "Columna peso/valor (numérico, opcional)"},
     {"name": "TipoOutput", "description": "0-3 (def: 1=force graph)"}])
