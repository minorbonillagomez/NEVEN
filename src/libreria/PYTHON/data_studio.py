# ═══════════════════════════════════════════════════════════════════════════════
# NEVEN: Data Studio — Análisis de archivos grandes (Python/DuckDB)
# ═══════════════════════════════════════════════════════════════════════════════
import numpy as np
import json

_ds_last_file = None


def _detect_format(path):
    p = path.lower().strip()
    if p.endswith('.parquet') or p.endswith('.pq'): return 'parquet'
    if p.endswith('.json') or p.endswith('.jsonl'): return 'json'
    if p.endswith('.tsv'): return 'tsv'
    return 'csv'


def _load_with_duckdb(path):
    import duckdb
    con = duckdb.connect()
    fmt = _detect_format(path)
    if fmt == 'parquet': con.execute(f"CREATE TABLE dataset AS SELECT * FROM read_parquet('{path}')")
    elif fmt == 'json': con.execute(f"CREATE TABLE dataset AS SELECT * FROM read_json_auto('{path}')")
    elif fmt == 'tsv': con.execute(f"CREATE TABLE dataset AS SELECT * FROM read_csv_auto('{path}', delim='\\t')")
    else: con.execute(f"CREATE TABLE dataset AS SELECT * FROM read_csv_auto('{path}')")
    n_rows = con.execute("SELECT COUNT(*) FROM dataset").fetchone()[0]
    cols_info = con.execute("DESCRIBE dataset").fetchall()
    columns = []
    for c in cols_info:
        dtype = c[1].upper()
        is_num = any(t in dtype for t in ['INT','FLOAT','DOUBLE','DECIMAL','NUMERIC','BIGINT','SMALLINT','TINYINT','REAL'])
        columns.append({"name": c[0], "type": c[1], "numeric": is_num})
    return con, n_rows, columns


def _compute_summary(con, columns):
    summaries = []
    for col in columns:
        name = col["name"]
        stats = {"name": name, "type": col["type"], "numeric": col["numeric"]}
        na = con.execute(f'SELECT COUNT(*) - COUNT("{name}") FROM dataset').fetchone()[0]
        total = con.execute("SELECT COUNT(*) FROM dataset").fetchone()[0]
        stats["na"] = int(na)
        stats["na_pct"] = round(na / max(total, 1) * 100, 2)
        stats["n"] = int(total)
        if col["numeric"]:
            r = con.execute(f'''SELECT MIN("{name}"),MAX("{name}"),AVG("{name}"),MEDIAN("{name}"),
                STDDEV("{name}"),VARIANCE("{name}"),
                PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY "{name}"),
                PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY "{name}"),
                PERCENTILE_CONT(0.10) WITHIN GROUP (ORDER BY "{name}"),
                PERCENTILE_CONT(0.90) WITHIN GROUP (ORDER BY "{name}"),
                MODE("{name}"),COUNT(DISTINCT "{name}"),
                SKEWNESS("{name}"),KURTOSIS("{name}")
                FROM dataset WHERE "{name}" IS NOT NULL''').fetchone()
            stats.update({"min":float(r[0] or 0),"max":float(r[1] or 0),"mean":float(r[2] or 0),
                "median":float(r[3] or 0),"std":float(r[4] or 0),"var":float(r[5] or 0),
                "q1":float(r[6] or 0),"q3":float(r[7] or 0),
                "p10":float(r[8] or 0),"p90":float(r[9] or 0),
                "mode":float(r[10] or 0),"unique":int(r[11] or 0),
                "skew":float(r[12] or 0),"kurt":float(r[13] or 0)})
        else:
            r = con.execute(f'SELECT COUNT(DISTINCT "{name}"),MODE("{name}") FROM dataset WHERE "{name}" IS NOT NULL').fetchone()
            stats.update({"unique":int(r[0] or 0),"mode":str(r[1] or "")})
        summaries.append(stats)
    return summaries


def _compute_histograms(con, summaries, sample_size=50000):
    histograms = []
    for s in summaries:
        if not s.get("numeric"): continue
        name = s["name"]
        data = con.execute(f'SELECT "{name}" FROM dataset WHERE "{name}" IS NOT NULL USING SAMPLE {sample_size}').fetchnumpy()
        vals = data[name].astype(float)
        if len(vals) == 0: continue
        counts, edges = np.histogram(vals, bins=min(30, max(5, len(np.unique(vals))//2)))
        histograms.append({"name":name,"counts":counts.tolist(),"edges":[float(e) for e in edges]})
    return histograms


def _compute_outliers(con, columns, n_rows, threshold=1.5):
    outliers_summary = []
    outlier_rows = []
    for col in columns:
        if not col["numeric"]: continue
        name = col["name"]
        r = con.execute(f'''SELECT PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY "{name}"),
            PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY "{name}")
            FROM dataset WHERE "{name}" IS NOT NULL''').fetchone()
        q1, q3 = float(r[0]), float(r[1])
        iqr = q3 - q1
        lower, upper = q1 - threshold*iqr, q3 + threshold*iqr
        count = con.execute(f'SELECT COUNT(*) FROM dataset WHERE "{name}" IS NOT NULL AND ("{name}"<{lower} OR "{name}">{upper})').fetchone()[0]
        outliers_summary.append({"name":name,"lower":round(lower,4),"upper":round(upper,4),
            "count":int(count),"q1":q1,"q3":q3,"iqr":round(iqr,4)})
    # Get sample of outlier rows (top 50 across all variables)
    for col in columns:
        if not col["numeric"]: continue
        name = col["name"]
        for os_info in outliers_summary:
            if os_info["name"] == name and os_info["count"] > 0:
                rows = con.execute(f'''SELECT ROWID as _id, * FROM dataset
                    WHERE "{name}" IS NOT NULL AND ("{name}"<{os_info["lower"]} OR "{name}">{os_info["upper"]})
                    LIMIT 20''').fetchall()
                col_names = ["ID"] + [c["name"] for c in columns]
                for row in rows:
                    outlier_rows.append({"var": name, "row": [str(v)[:12] for v in row]})
                break
    return outliers_summary, outlier_rows, ["ID"] + [c["name"] for c in columns]


def _compute_correlations(con, columns, sample_size=50000):
    num_cols = [c["name"] for c in columns if c["numeric"]][:12]
    if len(num_cols) < 2: return [], []
    cols_sql = ", ".join([f'"{c}"' for c in num_cols])
    data = con.execute(f"SELECT {cols_sql} FROM dataset USING SAMPLE {sample_size}").fetchnumpy()
    matrix = np.column_stack([data[c].astype(float) for c in num_cols])
    mask = np.all(np.isfinite(matrix), axis=1)
    matrix = matrix[mask]
    if len(matrix) < 3: return [], num_cols
    corr = np.corrcoef(matrix, rowvar=False)
    return np.nan_to_num(corr, nan=0.0).tolist(), num_cols


def _get_sample_data(con, columns, sample_size=10000):
    """Get sample data for JS-side scatter plots."""
    cols_sql = ", ".join([f'"{c["name"]}"' for c in columns])
    rows = con.execute(f"SELECT {cols_sql} FROM dataset USING SAMPLE {sample_size}").fetchall()
    headers = [c["name"] for c in columns]
    data = []
    for row in rows:
        data.append([float(v) if isinstance(v, (int, float)) and v is not None else (str(v) if v is not None else None) for v in row])
    return data, headers


def _compute_groupby_data(con, columns):
    """Pre-compute GROUP BY results for all categorical × numeric combinations using full dataset."""
    cat_cols = [c["name"] for c in columns if not c["numeric"]]
    num_cols = [c["name"] for c in columns if c["numeric"]]
    if not cat_cols or not num_cols:
        return {}

    results = {}
    for cat in cat_cols:
        results[cat] = {}
        for num in num_cols:
            r = con.execute(f'''SELECT "{cat}" as grp,
                COUNT("{num}") as n,
                SUM("{num}") as s,
                AVG("{num}") as avg,
                MEDIAN("{num}") as med,
                MIN("{num}") as mn,
                MAX("{num}") as mx,
                STDDEV("{num}") as sd,
                VARIANCE("{num}") as vr,
                PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY "{num}") as p25,
                PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY "{num}") as p50,
                PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY "{num}") as p75,
                PERCENTILE_CONT(0.90) WITHIN GROUP (ORDER BY "{num}") as p90
                FROM dataset WHERE "{num}" IS NOT NULL
                GROUP BY "{cat}" ORDER BY s DESC''').fetchall()
            rows = []
            for row in r:
                rows.append({
                    "grp": str(row[0]) if row[0] is not None else "NULL",
                    "n": int(row[1] or 0), "sum": float(row[2] or 0),
                    "mean": float(row[3] or 0), "median": float(row[4] or 0),
                    "min": float(row[5] or 0), "max": float(row[6] or 0),
                    "std": float(row[7] or 0), "var": float(row[8] or 0),
                    "p25": float(row[9] or 0), "p50": float(row[10] or 0),
                    "p75": float(row[11] or 0), "p90": float(row[12] or 0)
                })
            results[cat][num] = rows
    return results


def _build_data_studio_html(file_path, n_rows, columns, summaries, histograms, outliers_summary, outlier_rows, outlier_cols, corr_matrix, corr_headers, sample_data, sample_headers, groupby_data):
    import os
    filename = os.path.basename(file_path)
    n_cols = len(columns)
    n_numeric = sum(1 for s in summaries if s.get("numeric"))

    sj = json.dumps(summaries)
    hj = json.dumps(histograms)
    osj = json.dumps(outliers_summary)
    orj = json.dumps(outlier_rows)
    ocj = json.dumps(outlier_cols)
    cj = json.dumps(corr_matrix)
    chj = json.dumps(corr_headers)
    dj = json.dumps(sample_data)
    dhj = json.dumps(sample_headers)
    gbj = json.dumps(groupby_data)
    cat_cols = json.dumps([c["name"] for c in columns if not c["numeric"]])
    num_cols = json.dumps([c["name"] for c in columns if c["numeric"]])

    html = f'''<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>NEVEN Data Studio</title>
<script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}body{{background:#1a1a1a;font-family:'Segoe UI',sans-serif;color:#e0e0e0;overflow:hidden}}
.tabs{{display:flex;gap:0;padding:8px 12px 0;background:#111}}.tab{{padding:8px 16px;border-radius:6px 6px 0 0;cursor:pointer;font-size:11px;font-weight:600;color:#888;background:#222;border:1px solid #333;border-bottom:none}}.tab:hover{{color:#a8e600}}.tab.active{{background:#1a1a1a;color:#a8e600;border-color:#a8e600;border-bottom:1px solid #1a1a1a}}
.tc{{display:none;height:calc(100vh - 44px);padding:12px;overflow:auto}}.tc.active{{display:block}}
.fi{{background:rgba(40,40,40,0.8);border-radius:8px;padding:10px 16px;margin-bottom:12px;border:1px solid rgba(168,230,0,0.15);display:flex;justify-content:space-between;align-items:center}}.fi h2{{color:#a8e600;font-size:14px}}.fi .m{{color:#888;font-size:10px}}
table.dt{{width:100%;border-collapse:collapse;font-size:clamp(8px,1.2vw,11px)}}table.dt th{{background:#2a2a2a;color:#a8e600;padding:6px 8px;text-align:right;border-bottom:1px solid #333;position:sticky;top:0;white-space:nowrap}}table.dt th:first-child{{text-align:left}}table.dt td{{padding:5px 8px;border-bottom:1px solid #2a2a2a;text-align:right;white-space:nowrap}}table.dt td:first-child{{text-align:left;color:#a8e600;font-weight:600}}table.dt tr:hover td{{background:rgba(168,230,0,0.05)}}
.nb{{display:inline-block;height:6px;border-radius:3px;background:#ff4444;vertical-align:middle;margin-left:4px}}
.dl-btn{{display:inline-block;margin:8px 0;padding:6px 14px;background:#a8e600;color:#1a1a1a;border-radius:4px;font-size:10px;font-weight:700;cursor:pointer;text-decoration:none}}.dl-btn:hover{{background:#8bc34a}}
.hg{{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:10px}}.hp{{background:rgba(40,40,40,0.8);border-radius:8px;padding:10px;border:1px solid rgba(168,230,0,0.1)}}.ht{{color:#a8e600;font-size:10px;font-weight:600;margin-bottom:4px}}.hc{{height:150px}}
.cc{{display:grid;grid-template-columns:1fr 1fr;gap:12px;height:calc(100% - 60px)}}.cp{{background:rgba(40,40,40,0.8);border-radius:8px;padding:12px;border:1px solid rgba(168,230,0,0.1);display:flex;flex-direction:column}}.ct{{color:#a8e600;font-size:10px;text-transform:uppercase;letter-spacing:1px;margin-bottom:6px;font-weight:600}}.cx{{flex:1;min-height:0}}
.gc{{background:rgba(40,40,40,0.8);border-radius:8px;padding:12px;margin-bottom:12px;border:1px solid rgba(168,230,0,0.15);display:flex;gap:12px;align-items:center;flex-wrap:wrap}}.gc label{{color:#a8e600;font-size:10px;font-weight:600}}.gc select,.gc button{{background:#333;color:#e0e0e0;border:1px solid #555;border-radius:4px;padding:5px 10px;font-size:11px}}.gc button{{background:#a8e600;color:#1a1a1a;font-weight:700;cursor:pointer;border:none}}.gc button:hover{{background:#8bc34a}}
</style></head><body>
<div class="tabs"><div class="tab active" onclick="st(0)">Resumen</div><div class="tab" onclick="st(1)">Distribuciones</div><div class="tab" onclick="st(2)">Outliers</div><div class="tab" onclick="st(3)">Correlaciones</div><div class="tab" onclick="st(4)">Agrupaciones</div></div>

<div class="tc active" id="t0"><div class="fi"><div><h2>{filename}</h2></div><div class="m">{n_rows:,} filas | {n_cols} col | {n_numeric} numéricas</div></div><div id="sumtbl"></div></div>
<div class="tc" id="t1"><div class="fi"><h2>Distribuciones</h2><div class="m">Histogramas (sample 50K)</div></div><div class="hg" id="hg"></div></div>
<div class="tc" id="t2"><div class="fi"><h2>Outliers (IQR x1.5)</h2><div class="m">Registros sospechosos con ID</div></div><div id="ol"></div></div>
<div class="tc" id="t3"><div class="fi"><h2>Correlaciones</h2><div class="m">Click celda para scatter con regresion</div></div><div class="cc"><div class="cp"><div class="ct">Matriz r</div><div class="cx" id="hm"></div></div><div class="cp"><div class="ct" id="sct">Seleccione un par</div><div class="cx" id="sc"></div></div></div></div>
<div class="tc" id="t4"><div class="fi"><h2>Agrupaciones</h2><div class="m">GROUP BY sobre datos completos ({n_rows:,} filas)</div></div><div class="gc"><label>Agrupar por:</label><select id="gc" onchange="gb()"></select><label>Metrica:</label><select id="gm" onchange="gb()"><option value="count">Count</option><option value="sum">Suma</option><option value="mean">Media</option><option value="median">Mediana</option><option value="min">Min</option><option value="max">Max</option><option value="std">Desv.Est</option><option value="var">Varianza</option><option value="p25">P25</option><option value="p50">P50</option><option value="p75">P75</option><option value="p90">P90</option></select><label>Sobre:</label><select id="gv" onchange="gb()"></select></div><div id="gch" style="height:220px"></div><div id="gtbl"></div></div>

<script>
var S={sj},H={hj},OS={osj},OR={orj},OC={ocj},C={cj},CH={chj},D={dj},DH={dhj},GB={gbj},catCols={cat_cols},numCols={num_cols},nR={n_rows},R=[1,0,0,0,0];
function st(i){{document.querySelectorAll('.tab').forEach(function(t,j){{t.classList.toggle('active',j===i)}});document.querySelectorAll('.tc').forEach(function(t,j){{t.classList.toggle('active',j===i)}});if(!R[i]){{R[i]=1;rt(i)}}}}
function rt(i){{[r0,r1,r2,r3,r4][i]()}}

function mktbl(headers,rows,id){{var h='<table class="dt"><tr>';headers.forEach(function(c){{h+='<th>'+c+'</th>'}});h+='</tr>';rows.forEach(function(r){{h+='<tr>';r.forEach(function(v){{h+='<td>'+v+'</td>'}});h+='</tr>'}});h+='</table>';document.getElementById(id).innerHTML=h}}

function r0(){{
  var headers=['Variable','Tipo','N','NA%','Min','P10','Q1','Media','Mediana','Q3','P90','Max','&sigma;','Var','Sesgo','Kurt','Moda','Unicos'];
  var rows=[];
  S.forEach(function(s){{
    if(s.numeric)rows.push([s.name,s.type,s.n.toLocaleString(),s.na_pct+'%',s.min.toFixed(2),s.p10.toFixed(2),s.q1.toFixed(2),s.mean.toFixed(2),s.median.toFixed(2),s.q3.toFixed(2),s.p90.toFixed(2),s.max.toFixed(2),s.std.toFixed(2),s.var.toFixed(2),s.skew.toFixed(3),s.kurt.toFixed(3),s.mode,s.unique.toLocaleString()]);
    else rows.push([s.name,s.type,s.n.toLocaleString(),s.na_pct+'%','—','—','—','—','—','—','—','—','—','—','—','—',s.mode,s.unique.toLocaleString()]);
  }});
  mktbl(headers,rows,'sumtbl');
}}

function r1(){{var g=document.getElementById('hg');H.forEach(function(h,i){{var d=document.createElement('div');d.className='hp';d.innerHTML='<div class="ht">'+h.name+'</div><div class="hc" id="h'+i+'"></div>';g.appendChild(d)}});H.forEach(function(h,i){{var x=[];for(var j=0;j<h.counts.length;j++)x.push(((h.edges[j]+h.edges[j+1])/2).toFixed(1));Plotly.newPlot('h'+i,[{{x:x,y:h.counts,type:'bar',marker:{{color:'rgba(168,230,0,0.7)',line:{{color:'#a8e600',width:0.5}}}}}}],{{paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',font:{{color:'#888',size:8}},xaxis:{{gridcolor:'rgba(255,255,255,0.05)'}},yaxis:{{gridcolor:'rgba(255,255,255,0.08)'}},margin:{{t:4,r:8,b:24,l:35}},bargap:0.05}},{{responsive:true,displayModeBar:false}})}})}}

function r2(){{
  var el=document.getElementById('ol');
  if(!OR.length){{el.innerHTML='<p style="color:#888;padding:20px">Sin outliers detectados</p>';return}}
  // Download button
  var csvContent='data:text/csv;charset=utf-8,'+encodeURIComponent(OC.join(',')+',Variable_Outlier\\n'+OR.map(function(o){{return o.row.join(',')+','+o.var}}).join('\\n'));
  var h='<a class="dl-btn" href="'+csvContent+'" download="outliers_neven.csv">Descargar CSV</a>';
  // Summary cards
  h+='<div style="display:flex;gap:8px;flex-wrap:wrap;margin:8px 0">';
  OS.sort(function(a,b){{return b.count-a.count}});
  OS.forEach(function(o){{if(o.count>0)h+='<div style="background:#2a2a2a;border-radius:6px;padding:8px 12px;border:1px solid rgba(255,68,68,0.3)"><div style="color:#e0e0e0;font-size:11px;font-weight:600">'+o.name+'</div><div style="color:#ff6b6b;font-size:14px;font-weight:700">'+o.count.toLocaleString()+'</div><div style="color:#888;font-size:9px">'+(o.count/nR*100).toFixed(1)+'%</div></div>'}});
  h+='</div>';
  // Table
  h+='<table class="dt"><tr>';OC.forEach(function(c){{h+='<th>'+c+'</th>'}});h+='<th>Variable</th></tr>';
  OR.forEach(function(o){{h+='<tr>';o.row.forEach(function(v){{h+='<td>'+v+'</td>'}});h+='<td style="color:#ff6b6b">'+o.var+'</td></tr>'}});
  h+='</table>';
  el.innerHTML=h;
}}

function r3(){{if(!C.length){{document.getElementById('hm').innerHTML='<p style="color:#888;padding:20px">Insuficientes variables</p>';return}}var nV=CH.length;var zT=C.map(function(r){{return r.map(function(v){{return v.toFixed(2)}})}});var fC=C.map(function(r){{return r.map(function(v){{return Math.abs(v)<0.4?'#ffffff':'#1a1a1a'}})}});Plotly.newPlot('hm',[{{z:C,x:CH,y:CH.slice().reverse(),type:'heatmap',colorscale:[[0,'#ff4444'],[0.25,'#ff8866'],[0.5,'#333333'],[0.75,'#66cc88'],[1,'#a8e600']],zmin:-1,zmax:1,text:zT,texttemplate:'%{{text}}',textfont:{{size:nV>8?9:12,color:fC}},hovertemplate:'%{{x}} vs %{{y}}<br>r=%{{z:.4f}}<extra></extra>',showscale:true,colorbar:{{title:'r',titlefont:{{color:'#888'}},tickfont:{{color:'#888'}},outlinewidth:0,thickness:12}}}}],{{paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',font:{{color:'#ccc',size:9}},xaxis:{{side:'bottom',tickangle:-45}},yaxis:{{}},margin:{{t:5,r:60,b:60,l:60}},hoverlabel:{{bgcolor:'#2a2a2a',bordercolor:'#a8e600',font:{{color:'#e0e0e0'}}}}}},{{responsive:true,displayModeBar:false}});document.getElementById('hm').on('plotly_click',function(ev){{var pt=ev.points[0];var xi=CH.indexOf(pt.x);var yi=CH.indexOf(CH[nV-1-pt.pointIndex[0]]);if(xi<0||yi<0||xi===yi)return;ss(xi,yi,pt.z)}})}}

function ss(xi,yi,r){{var xI=DH.indexOf(CH[xi]),yI=DH.indexOf(CH[yi]);if(xI<0||yI<0)return;var xD=D.map(function(row){{return parseFloat(row[xI])}}).filter(function(v){{return!isNaN(v)}});var yD=D.map(function(row){{return parseFloat(row[yI])}}).filter(function(v){{return!isNaN(v)}});var n=Math.min(xD.length,yD.length);xD=xD.slice(0,n);yD=yD.slice(0,n);document.getElementById('sct').textContent=CH[xi]+' vs '+CH[yi];var sx=0,sy=0,sxx=0,sxy=0;for(var i=0;i<n;i++){{sx+=xD[i];sy+=yD[i];sxx+=xD[i]*xD[i];sxy+=xD[i]*yD[i]}}var sl=(n*sxy-sx*sy)/(n*sxx-sx*sx),ic=(sy-sl*sx)/n,xMn=Math.min.apply(null,xD),xMx=Math.max.apply(null,xD);var eq=CH[yi]+' = '+sl.toFixed(3)+' * '+CH[xi]+(ic>=0?' + ':' - ')+Math.abs(ic).toFixed(3)+'  |  r\\u00b2='+(r*r).toFixed(4);Plotly.newPlot('sc',[{{x:xD,y:yD,type:'scatter',mode:'markers',marker:{{color:'#a8e600',size:5,opacity:0.6}},hovertemplate:CH[xi]+': %{{x:.2f}}<br>'+CH[yi]+': %{{y:.2f}}<extra></extra>'}},{{x:[xMn,xMx],y:[ic+sl*xMn,ic+sl*xMx],type:'scatter',mode:'lines',line:{{color:'#ff6b6b',width:2,dash:'dash'}},hoverinfo:'skip',showlegend:false}}],{{paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',font:{{color:'#888',size:9}},xaxis:{{title:CH[xi],gridcolor:'rgba(255,255,255,0.06)',zeroline:false}},yaxis:{{title:CH[yi],gridcolor:'rgba(255,255,255,0.08)',zeroline:false}},margin:{{t:30,r:10,b:40,l:50}},showlegend:false,annotations:[{{x:0.5,y:1.05,xref:'paper',yref:'paper',text:eq,showarrow:false,font:{{color:'#a8e600',size:11}},xanchor:'center'}}],hoverlabel:{{bgcolor:'#2a2a2a',bordercolor:'#a8e600',font:{{color:'#e0e0e0'}}}}}},{{responsive:true,displayModeBar:false}})}}

function r4(){{var gc=document.getElementById('gc'),gv=document.getElementById('gv');catCols.forEach(function(h){{gc.innerHTML+='<option value="'+h+'">'+h+'</option>'}});numCols.forEach(function(h){{gv.innerHTML+='<option value="'+h+'">'+h+'</option>'}});gb()}}

function gb(){{var cat=document.getElementById('gc').value,num=document.getElementById('gv').value,mt=document.getElementById('gm').value;if(!GB[cat]||!GB[cat][num])return;var data=GB[cat][num];var metricKey={{count:'n',sum:'sum',mean:'mean',median:'median',min:'min',max:'max',std:'std',var:'var',p25:'p25',p50:'p50',p75:'p75',p90:'p90'}}[mt]||'mean';var res=data.map(function(r){{return{{k:r.grp,v:r[metricKey],n:r.n}}}});res.sort(function(a,b){{return b.v-a.v}});Plotly.newPlot('gch',[{{x:res.map(function(r){{return r.k}}),y:res.map(function(r){{return r.v}}),type:'bar',marker:{{color:'rgba(168,230,0,0.7)',line:{{color:'#a8e600',width:0.5}}}}}}],{{paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',font:{{color:'#888',size:9}},xaxis:{{gridcolor:'rgba(255,255,255,0.05)',title:cat}},yaxis:{{gridcolor:'rgba(255,255,255,0.08)',title:mt+'('+num+')'}},margin:{{t:8,r:10,b:40,l:60}}}},{{responsive:true,displayModeBar:false}});var headers=[cat,mt+'('+num+')','N'];var rows=res.map(function(r){{return[r.k,r.v.toFixed(4),r.n.toLocaleString()]}});mktbl(headers,rows,'gtbl')}}

r0();
</script></body></html>'''
    return html


def DataStudio(ruta_archivo, TipoOutput=1):
    """Data Studio: analisis de archivos grandes con DuckDB. TipoOutput 0-10."""
    global _ds_last_file
    TipoOutput = int(TipoOutput)
    if TipoOutput == 0:
        return ["=== NEVEN Data Studio (DuckDB) ===","[0] Info","[1] Viewer completo (5 tabs)","[2] Resumen celda","[3] Outliers celda","[4] Calidad","[5] Top 10","[6] Percentiles","[7] Frecuencias","[8] Shape+tipos","[9] Top correlaciones","[10] Duplicados","","SQL: =P.SQL(\"SELECT ... FROM dataset\")"]
    import os
    path = str(ruta_archivo).strip().strip('"').strip("'")
    if not path: return "Error: Ruta requerida"
    if not os.path.isfile(path): return f"Error: No encontrado — {path}"
    try:
        con, n_rows, columns = _load_with_duckdb(path)
        _ds_last_file = path
    except Exception as e:
        return f"Error DuckDB: {e}"

    if TipoOutput == 2:
        summaries = _compute_summary(con, columns)
        r = [f"=== {os.path.basename(path)} ({n_rows:,} filas) ===",""]
        for s in summaries:
            if s["numeric"]: r.append(f"  {s['name']:>15s}: mu={s['mean']:.2f} sigma={s['std']:.2f} [{s['min']:.1f},{s['max']:.1f}] skew={s['skew']:.3f} kurt={s['kurt']:.3f} NA={s['na_pct']}%")
            else: r.append(f"  {s['name']:>15s}: categ unicos={s['unique']} moda={s['mode']} NA={s['na_pct']}%")
        con.close(); return r
    if TipoOutput == 3:
        outliers,_,_ = _compute_outliers(con, columns, n_rows)
        r = [f"=== Outliers: {os.path.basename(path)} ===",""]
        for o in outliers: r.append(f"  {o['name']:>15s}: {o['count']} fuera [{o['lower']:.2f},{o['upper']:.2f}]")
        con.close(); return r
    if TipoOutput == 4:
        summaries = _compute_summary(con, columns)
        total_na = sum(s["na"] for s in summaries)
        total_cells = n_rows * len(columns)
        dups = con.execute("SELECT COUNT(*) - COUNT(DISTINCT *) FROM dataset").fetchone()[0]
        con.close()
        return [f"=== Calidad: {os.path.basename(path)} ===",f"Filas: {n_rows:,}",f"Columnas: {len(columns)}",f"NA: {total_na:,} ({round(total_na/max(total_cells,1)*100,2)}%)",f"Duplicados: {dups:,}"]
    if TipoOutput == 5:
        rows = con.execute("SELECT * FROM dataset LIMIT 10").fetchall()
        r = [" | ".join(c["name"] for c in columns)]
        for row in rows: r.append(" | ".join(str(v)[:15] for v in row))
        con.close(); return r
    if TipoOutput == 6:
        r = [f"=== Percentiles: {os.path.basename(path)} ===","","Variable | P10 | P25 | P50 | P75 | P90"]
        for col in columns:
            if not col["numeric"]: continue
            name = col["name"]
            p = con.execute(f'''SELECT PERCENTILE_CONT(0.1) WITHIN GROUP (ORDER BY "{name}"),PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY "{name}"),PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY "{name}"),PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY "{name}"),PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY "{name}") FROM dataset WHERE "{name}" IS NOT NULL''').fetchone()
            r.append(f"  {name:>12s} | {float(p[0]):.2f} | {float(p[1]):.2f} | {float(p[2]):.2f} | {float(p[3]):.2f} | {float(p[4]):.2f}")
        con.close(); return r
    if TipoOutput == 7:
        r = [f"=== Frecuencias: {os.path.basename(path)} ===",""]
        for col in columns:
            if col["numeric"]: continue
            name = col["name"]
            top = con.execute(f'SELECT "{name}", COUNT(*) as n FROM dataset GROUP BY "{name}" ORDER BY n DESC LIMIT 10').fetchall()
            r.append(f"  {name}:")
            for row in top: r.append(f"    {str(row[0]):>15s}: {row[1]:,}")
            r.append("")
        con.close(); return r
    if TipoOutput == 8:
        size_mb = os.path.getsize(path) / (1024*1024)
        r = [f"=== Info: {os.path.basename(path)} ===",f"Filas: {n_rows:,}",f"Columnas: {len(columns)}",f"Archivo: {size_mb:.1f} MB",f"Formato: {_detect_format(path)}","","Columnas:"]
        for c in columns: r.append(f"  {c['name']:>15s}: {c['type']}")
        con.close(); return r
    if TipoOutput == 9:
        corr_matrix, corr_headers = _compute_correlations(con, columns)
        pairs = []
        for i in range(len(corr_headers)):
            for j in range(i+1, len(corr_headers)):
                rv = corr_matrix[i][j]
                if abs(rv) > 0.5: pairs.append((corr_headers[i], corr_headers[j], rv))
        pairs.sort(key=lambda x: abs(x[2]), reverse=True)
        r = ["=== Top Correlaciones |r|>0.5 ===",""]
        for h1,h2,rv in pairs[:20]: r.append(f"  {h1} vs {h2}: r={rv:+.4f}")
        if not pairs: r.append("  (Ninguna supera |0.5|)")
        con.close(); return r
    if TipoOutput == 10:
        dups = con.execute("SELECT *, COUNT(*) as _n FROM dataset GROUP BY ALL HAVING _n > 1 ORDER BY _n DESC LIMIT 20").fetchall()
        cols = [c["name"] for c in columns]
        r = [f"=== Duplicados: {os.path.basename(path)} ===",""]
        if dups:
            r.append(" | ".join(cols + ["Rep"]))
            for row in dups: r.append(" | ".join(str(v)[:12] for v in row))
        else: r.append("  Sin duplicados")
        con.close(); return r

    # TipoOutput == 1
    summaries = _compute_summary(con, columns)
    histograms = _compute_histograms(con, summaries)
    outliers_summary, outlier_rows, outlier_cols = _compute_outliers(con, columns, n_rows)
    corr_matrix, corr_headers = _compute_correlations(con, columns)
    sample_data, sample_headers = _get_sample_data(con, columns)
    groupby_data = _compute_groupby_data(con, columns)
    con.close()
    html = _build_data_studio_html(path, n_rows, columns, summaries, histograms, outliers_summary, outlier_rows, outlier_cols, corr_matrix, corr_headers, sample_data, sample_headers, groupby_data)
    out_path = "C:/NEVEN/workspace/data-studio.html"
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(html)
    return out_path


def SQL(consulta_sql):
    """SQL sobre ultimo dataset cargado."""
    global _ds_last_file
    if _ds_last_file is None: return "Error: Use =P.DataStudio(ruta,1) primero"
    import os
    if not os.path.isfile(_ds_last_file): return "Error: Archivo no encontrado"
    try:
        import duckdb
        con = duckdb.connect()
        fmt = _detect_format(_ds_last_file)
        if fmt == 'parquet': con.execute(f"CREATE TABLE dataset AS SELECT * FROM read_parquet('{_ds_last_file}')")
        elif fmt == 'json': con.execute(f"CREATE TABLE dataset AS SELECT * FROM read_json_auto('{_ds_last_file}')")
        elif fmt == 'tsv': con.execute(f"CREATE TABLE dataset AS SELECT * FROM read_csv_auto('{_ds_last_file}', delim='\\t')")
        else: con.execute(f"CREATE TABLE dataset AS SELECT * FROM read_csv_auto('{_ds_last_file}')")
        result = con.execute(str(consulta_sql).strip())
        cols = [desc[0] for desc in result.description]
        rows = result.fetchall()
        con.close()
        output = [" | ".join(cols)]
        for row in rows[:200]: output.append(" | ".join(str(v) if v is not None else "NULL" for v in row))
        if len(rows) > 200: output.append(f"... ({len(rows)} filas, mostrando 200)")
        return output
    except Exception as e:
        return f"Error SQL: {e}"


DataSQL = SQL
register_function("DataStudio",
    "Data Studio: analisis de archivos grandes (DuckDB). TipoOutput 0-10.",
    "Gr\u00e1ficos y mapas",
    [{"name": "ruta_archivo", "description": "Ruta CSV/TSV/Parquet/JSON"},
     {"name": "TipoOutput", "description": "0=info,1=viewer,2=resumen,3=outliers,4=calidad,5=top10,6=percentiles,7=freq,8=shape,9=corr,10=dups"}])

register_function("SQL",
    "SQL sobre ultimo dataset. Tabla: dataset.",
    "Manejo de datos",
    [{"name": "consulta_sql", "description": "SELECT ... FROM dataset ..."}])
register_function("DataSQL",
    "SQL sobre ultimo dataset. Tabla: dataset.",
    "Manejo de datos",
    [{"name": "consulta_sql", "description": "SELECT ... FROM dataset ..."}])
