# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# NEVEN: AnÃ¡lisis de Texto â€” ExtracciÃ³n, NLP y VisualizaciÃ³n
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# Funciones disponibles desde Excel:
#   =P.LeerPDF("ruta.pdf")                â†’ Extrae texto de PDF
#   =P.LeerDOCX("ruta.docx")             â†’ Extrae texto de DOCX
#   =P.AnalizarTexto("ruta_o_texto", 1)  â†’ AnÃ¡lisis + WordCloud en Viewer
#   =P.Sentimiento(texto)                 â†’ AnÃ¡lisis de sentimiento bÃ¡sico
#   =P.ResumirTexto(texto, N)            â†’ Resumen extractivo (N oraciones)
#   =P.FrecuenciaPalabras(texto, N)      â†’ Top N palabras mÃ¡s frecuentes
#   =P.BuscarEnTexto(texto, patron)      â†’ Busca patrÃ³n en texto

import os
import re
import json
import subprocess
from collections import Counter
try:
    from neven_visor import neven_visor
except ImportError:
    pass  # ControlPython carga neven_visor.py en el mismo espacio de nombres


# â”€â”€â”€ Stopwords espaÃ±ol + inglÃ©s (embebidos, sin NLTK) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

STOPWORDS_ES = set("de la que el en y a los del se las por un para con no una su al lo como mÃ¡s pero sus le ya o este sÃ­ porque esta entre cuando muy sin sobre tambiÃ©n me hasta hay donde quien desde todo nos durante todos uno les ni contra otros ese eso ante ellos e esto mÃ­ antes algunos quÃ© unos yo otro otra Ã©l fue can has had been would could should each which their there been have from this that with were are been".split())
STOPWORDS_EN = set("the be to of and a in that have i it for not on with he as you do at this but his by from they we say her she or an will my one all would there their what so up out if about who get which go me when make can like time no just him know take people into year your good some could them see other than then now look only come its over think also back after use two how our work first well way even new want because any these give day most us".split())
STOPWORDS = STOPWORDS_ES | STOPWORDS_EN


def _get_python_exe():
    """Obtiene ruta de python.exe."""
    import ctypes
    try:
        h = ctypes.windll.kernel32.GetModuleHandleA(b"python3.dll")
        if h:
            buf = ctypes.create_string_buffer(260)
            ctypes.windll.kernel32.GetModuleFileNameA(h, buf, 260)
            dll_path = buf.value.decode()
            python_dir = os.path.dirname(dll_path)
            candidate = os.path.join(python_dir, "python.exe")
            if os.path.isfile(candidate):
                return candidate
    except Exception:
        pass
    return "python.exe"


def _extract_pdf(path):
    """Extrae texto de un PDF usando PyPDF2."""
    try:
        import PyPDF2
    except ImportError:
        # Intentar instalar
        python_exe = _get_python_exe()
        subprocess.run([python_exe, "-m", "pip", "install", "PyPDF2", "--quiet"],
                       capture_output=True, timeout=60)
        import PyPDF2

    text = ""
    with open(path, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        for page in reader.pages:
            t = page.extract_text()
            if t:
                text += t + "\n"
    return text.strip()


def _extract_docx(path):
    """Extrae texto de un DOCX usando python-docx."""
    try:
        import docx
    except ImportError:
        python_exe = _get_python_exe()
        subprocess.run([python_exe, "-m", "pip", "install", "python-docx", "--quiet"],
                       capture_output=True, timeout=60)
        import docx

    doc = docx.Document(path)
    text = "\n".join([p.text for p in doc.paragraphs if p.text.strip()])
    return text.strip()


def _tokenize(text):
    """Tokeniza texto en palabras (lowercase, sin puntuaciÃ³n)."""
    words = re.findall(r'[a-zÃ¡Ã©Ã­Ã³ÃºÃ±Ã¼]+', text.lower())
    return [w for w in words if len(w) > 2 and w not in STOPWORDS]


def _sentences(text):
    """Divide texto en oraciones."""
    sents = re.split(r'[.!?]+', text)
    return [s.strip() for s in sents if len(s.strip()) > 20]


def _get_text(input_data):
    """Obtiene texto de un path (PDF/DOCX) o texto directo."""
    if isinstance(input_data, str) and len(input_data) < 500:
        # PodrÃ­a ser un path
        path = input_data.strip().strip('"').strip("'")
        if os.path.isfile(path):
            ext = os.path.splitext(path)[1].lower()
            if ext == '.pdf':
                return _extract_pdf(path)
            elif ext in ('.docx', '.doc'):
                return _extract_docx(path)
            elif ext == '.txt':
                with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                    return f.read()
    # Es texto directo
    if isinstance(input_data, list):
        return " ".join(str(x) for x in input_data if x)
    return str(input_data)


# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
# FUNCIONES PÃšBLICAS
# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•

def LeerPDF(ruta):
    """Extrae texto completo de un archivo PDF.
    
    Retorna el texto como string. Instala PyPDF2 automÃ¡ticamente si es necesario.
    """
    path = str(ruta).strip().strip('"')
    if not os.path.isfile(path):
        return f"Error: Archivo no encontrado: {path}"
    try:
        text = _extract_pdf(path)
        if not text:
            return "Error: No se pudo extraer texto del PDF (puede ser imagen/escaneado)"
        return text
    except Exception as e:
        return f"Error: {str(e)}"


def LeerDOCX(ruta):
    """Extrae texto completo de un archivo DOCX.
    
    Retorna el texto como string. Instala python-docx automÃ¡ticamente si es necesario.
    """
    path = str(ruta).strip().strip('"')
    if not os.path.isfile(path):
        return f"Error: Archivo no encontrado: {path}"
    try:
        text = _extract_docx(path)
        if not text:
            return "Error: Documento vacÃ­o"
        return text
    except Exception as e:
        return f"Error: {str(e)}"


def AnalizarTexto(input_data, reporte=0):
    """AnÃ¡lisis completo de texto con WordCloud en el Viewer.
    
    input_data: texto directo o ruta a PDF/DOCX/TXT
    reporte: 1 = abrir WordCloud en Viewer, 0 = solo estadÃ­sticas
    """
    text = _get_text(input_data)
    if text.startswith("Error:"):
        return text

    words = _tokenize(text)
    sents = _sentences(text)
    freq = Counter(words)
    top_words = freq.most_common(30)

    total_words = len(text.split())
    unique_words = len(set(words))
    n_sentences = len(sents)

    resultado = [
        "=== ANÃLISIS DE TEXTO ===",
        f"Total palabras: {total_words}",
        f"Palabras Ãºnicas (sin stopwords): {unique_words}",
        f"Oraciones: {n_sentences}",
        f"Longitud promedio oraciÃ³n: {total_words // max(1, n_sentences)} palabras",
        f"Vocabulario/Total: {unique_words/max(1,total_words)*100:.1f}%",
        "",
        "--- Top 15 Palabras ---"
    ]
    for word, count in top_words[:15]:
        bar = "â–ˆ" * min(20, count * 20 // top_words[0][1])
        resultado.append(f"  {word:15s} {count:4d} {bar}")

    # Generar reporte visual si se solicita
    if int(reporte) == 1:
        _generate_wordcloud_html(top_words, text, total_words, unique_words, n_sentences, sents)

    return resultado


def FrecuenciaPalabras(input_data, N=20):
    """Retorna las N palabras mÃ¡s frecuentes con su conteo."""
    text = _get_text(input_data)
    if text.startswith("Error:"):
        return text

    words = _tokenize(text)
    freq = Counter(words)
    top = freq.most_common(int(N))

    resultado = ["Palabra | Frecuencia"]
    for word, count in top:
        resultado.append(f"{word} | {count}")
    return resultado


def Sentimiento(input_data):
    """AnÃ¡lisis de sentimiento bÃ¡sico (lÃ©xico positivo/negativo).
    
    Retorna: puntuaciÃ³n [-1, +1] y clasificaciÃ³n.
    """
    text = _get_text(input_data)
    if text.startswith("Error:"):
        return text

    # LÃ©xico bÃ¡sico de sentimiento
    positivas = set("bueno excelente genial perfecto mejor increible fantastico positivo exitoso logro avance crecimiento beneficio oportunidad ventaja facil rapido eficiente good great excellent amazing best success growth benefit opportunity easy fast efficient".split())
    negativas = set("malo peor terrible horrible negativo fracaso perdida problema riesgo dificil lento ineficiente error fallo crisis caida reduccion bad worst terrible horrible failure loss problem risk difficult slow inefficient error crisis decline".split())

    words = re.findall(r'[a-zÃ¡Ã©Ã­Ã³ÃºÃ±Ã¼]+', text.lower())
    pos_count = sum(1 for w in words if w in positivas)
    neg_count = sum(1 for w in words if w in negativas)
    total = pos_count + neg_count

    if total == 0:
        score = 0.0
        label = "Neutro"
    else:
        score = (pos_count - neg_count) / total
        if score > 0.2:
            label = "Positivo"
        elif score < -0.2:
            label = "Negativo"
        else:
            label = "Neutro"

    return [
        "=== ANÃLISIS DE SENTIMIENTO ===",
        f"PuntuaciÃ³n: {score:.3f} (rango: -1 a +1)",
        f"ClasificaciÃ³n: {label}",
        f"Palabras positivas: {pos_count}",
        f"Palabras negativas: {neg_count}",
        f"Total palabras analizadas: {len(words)}"
    ]


def ResumirTexto(input_data, N=5):
    """Resumen extractivo: selecciona las N oraciones mÃ¡s importantes.
    
    Usa TF para rankear oraciones por relevancia.
    """
    text = _get_text(input_data)
    if text.startswith("Error:"):
        return text

    sents = _sentences(text)
    if len(sents) == 0:
        return "Error: No se encontraron oraciones en el texto"

    n = min(int(N), len(sents))
    words = _tokenize(text)
    freq = Counter(words)

    # Puntuar cada oraciÃ³n por suma de frecuencias de sus palabras
    scores = []
    for sent in sents:
        sent_words = _tokenize(sent)
        if len(sent_words) == 0:
            scores.append(0)
        else:
            score = sum(freq.get(w, 0) for w in sent_words) / len(sent_words)
            scores.append(score)

    # Top N oraciones (mantener orden original)
    top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:n]
    top_indices.sort()  # Orden original

    resultado = [f"=== RESUMEN ({n} oraciones) ===", ""]
    for idx in top_indices:
        resultado.append(f"â€¢ {sents[idx][:200]}")
    return resultado


def BuscarEnTexto(input_data, patron):
    """Busca un patrÃ³n (regex o texto) en el documento.
    
    Retorna las coincidencias con contexto.
    """
    text = _get_text(input_data)
    if text.startswith("Error:"):
        return text

    try:
        matches = list(re.finditer(str(patron), text, re.IGNORECASE))
    except re.error:
        # Si no es regex vÃ¡lido, buscar como texto literal
        matches = list(re.finditer(re.escape(str(patron)), text, re.IGNORECASE))

    if not matches:
        return f"Sin coincidencias para: {patron}"

    resultado = [f"=== BÃšSQUEDA: '{patron}' ===",
                 f"Coincidencias: {len(matches)}", ""]
    for i, m in enumerate(matches[:20]):
        start = max(0, m.start() - 30)
        end = min(len(text), m.end() + 30)
        contexto = text[start:end].replace('\n', ' ')
        resultado.append(f"  [{i+1}] ...{contexto}...")
    return resultado


# â”€â”€â”€ GeneraciÃ³n de HTML con WordCloud â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def _generate_wordcloud_html(top_words, text, total_words, unique_words, n_sentences, sents):
    """Genera HTML con analisis completo + resumen IA (si disponible) y lo publica en el visor."""
    
    # Preparar datos
    word_data = json.dumps([[w, c] for w, c in top_words[:30]])
    bar_words = json.dumps([w for w, _ in top_words[:20]])
    bar_counts = json.dumps([c for _, c in top_words[:20]])
    
    # Resumen extractivo (TF-IDF)
    words_all = _tokenize(text)
    freq_all = Counter(words_all)
    sent_scores = []
    for s in sents[:200]:
        sw = _tokenize(s)
        score = sum(freq_all.get(w, 0) for w in sw) / max(1, len(sw))
        sent_scores.append((score, s))
    sent_scores.sort(reverse=True)
    resumen_extractivo = [s[:200] for _, s in sent_scores[:5]]
    
    # Resumen IA (si modelo instalado)
    resumen_ia = ""
    try:
        from ai_summarizer import _load_summarizer
        summarizer = _load_summarizer()
        if summarizer:
            chunk = text[:3000]
            result = summarizer(chunk, max_length=120, min_length=30, do_sample=False)
            resumen_ia = result[0]['summary_text']
    except Exception:
        pass
    
    # N-gramas
    bigrams = {}
    for i in range(len(words_all)-1):
        bg = words_all[i] + " " + words_all[i+1]
        bigrams[bg] = bigrams.get(bg, 0) + 1
    top_bigrams = sorted(bigrams.items(), key=lambda x: x[1], reverse=True)[:15]
    bigrams_json = json.dumps(top_bigrams, ensure_ascii=False)
    
    # Sentimiento
    pos_words = set("bueno excelente genial perfecto mejor increible positivo exitoso logro avance crecimiento beneficio oportunidad good great excellent amazing success growth benefit opportunity".split())
    neg_words = set("malo peor terrible horrible negativo fracaso perdida problema riesgo dificil error crisis bad worst failure loss problem risk difficult crisis decline".split())
    pos_count = sum(1 for w in words_all if w in pos_words)
    neg_count = sum(1 for w in words_all if w in neg_words)
    sent_total = pos_count + neg_count or 1
    sent_score = (pos_count - neg_count) / sent_total
    sent_label = "POSITIVO" if sent_score > 0.2 else "NEGATIVO" if sent_score < -0.2 else "NEUTRO"
    
    resumen_ia_html = ""
    if resumen_ia:
        resumen_ia_html = f'<div style="background:#4a4a4a;border-radius:6px;padding:12px;margin:12px 0;border-left:3px solid #a8e600"><h3 style="color:#a8e600;font-size:12px;margin-bottom:6px">RESUMEN IA (distilBART)</h3><p style="font-size:13px;line-height:1.7">{resumen_ia}</p></div>'
    else:
        resumen_ia_html = '<div style="background:#4a4a4a;border-radius:6px;padding:10px;margin:12px 0;font-size:11px;color:#b0b0b0"><b style="color:#8bc34a">Tip:</b> Para resumen con IA use =P.InstalarResumidor() y luego =P.Resumir(texto)</div>'

    resumen_list = "".join([f'<li style="margin:6px 0;padding:8px;border-left:3px solid #8bc34a;background:#4a4a4a;border-radius:0 6px 6px 0;font-size:12px;line-height:1.5;color:#b0b0b0">{s}</li>' for s in resumen_extractivo])

    html = f'''<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>NEVEN - Analisis de Texto</title>
<script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:'Segoe UI',sans-serif;background:#2d2d2d;color:#e0e0e0;padding:20px}}
h1{{color:#a8e600;font-size:18px;margin-bottom:4px}}
.sub{{color:#b0b0b0;font-size:11px;margin-bottom:14px}}
.stats{{display:flex;gap:10px;flex-wrap:wrap;margin:12px 0}}
.st{{background:#4a4a4a;border-radius:6px;padding:10px 14px;text-align:center;min-width:80px}}
.st .v{{font-size:16px;font-weight:700;color:#a8e600}}
.st .l{{font-size:9px;color:#b0b0b0;margin-top:2px}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:14px}}
.card{{background:#383838;border-radius:8px;padding:14px}}
.card h2{{color:#8bc34a;font-size:11px;text-transform:uppercase;margin-bottom:8px}}
.chart{{height:280px}}
.sent-bar{{height:20px;border-radius:10px;overflow:hidden;display:flex;margin:8px 0}}
.sent-pos{{background:#a8e600;height:100%}}
.sent-neg{{background:#f44336;height:100%}}
</style></head><body>
<h1>NEVEN - Analisis de Texto</h1>
<p class="sub">Documento: {total_words} palabras | {n_sentences} oraciones | Sentimiento: {sent_label} ({sent_score:.2f})</p>

<div class="stats">
<div class="st"><div class="v">{total_words:,}</div><div class="l">Palabras</div></div>
<div class="st"><div class="v">{unique_words:,}</div><div class="l">Vocabulario</div></div>
<div class="st"><div class="v">{n_sentences}</div><div class="l">Oraciones</div></div>
<div class="st"><div class="v">{total_words//max(1,n_sentences)}</div><div class="l">Pal/Oracion</div></div>
<div class="st"><div class="v">{sent_label}</div><div class="l">Sentimiento</div></div>
</div>

{resumen_ia_html}

<div class="card" style="margin:12px 0">
<h2>Resumen Extractivo (Top 5 oraciones por TF-IDF)</h2>
<ul style="list-style:none;padding:0">{resumen_list}</ul>
</div>

<div class="grid">
<div class="card"><h2>Word Cloud</h2><div class="chart" id="wc"></div></div>
<div class="card"><h2>Top 20 Palabras</h2><div class="chart" id="bar"></div></div>
</div>

<div class="grid" style="margin-top:12px">
<div class="card"><h2>Bigramas Frecuentes</h2><div id="bigrams" style="font-size:11px;line-height:2"></div></div>
<div class="card"><h2>Sentimiento</h2>
<div style="font-size:24px;font-weight:700;color:{"#a8e600" if sent_score>0.2 else "#f44336" if sent_score<-0.2 else "#b0b0b0"}">{sent_label}</div>
<div class="sent-bar"><div class="sent-pos" style="width:{pos_count*100//sent_total}%"></div><div class="sent-neg" style="width:{neg_count*100//sent_total}%"></div></div>
<div style="font-size:10px;color:#b0b0b0">Positivo: {pos_count} | Negativo: {neg_count}</div>
</div>
</div>

<script>
var wc={word_data}, bw={bar_words}, bc={bar_counts}, bg={bigrams_json};
// Word cloud
var mx=wc[0]?wc[0][1]:1;var wx=[],wy=[],wt=[],ws=[],wcolor=[];
wc.forEach(function(w,i){{var a=i*0.7,r=5+i*3;wx.push(Math.cos(a)*r);wy.push(Math.sin(a)*r);wt.push(w[0]);ws.push(10+w[1]/mx*40);wcolor.push(['#a8e600','#8bc34a','#cddc39','#e0e0e0','#7cb342'][i%5])}});
Plotly.newPlot('wc',[{{x:wx,y:wy,mode:'text',type:'scatter',text:wt,textfont:{{size:ws,color:wcolor}},hoverinfo:'text',hovertext:wc.map(function(w){{return w[0]+': '+w[1]}})}}],{{paper_bgcolor:'#383838',plot_bgcolor:'#383838',xaxis:{{visible:false}},yaxis:{{visible:false}},margin:{{t:5,r:5,b:5,l:5}},showlegend:false}},{{responsive:true}});
// Bar
Plotly.newPlot('bar',[{{y:bw.reverse(),x:bc.reverse(),type:'bar',orientation:'h',marker:{{color:'#a8e600',opacity:0.85}}}}],{{paper_bgcolor:'#383838',plot_bgcolor:'#383838',font:{{color:'#b0b0b0',size:10}},xaxis:{{gridcolor:'#4a4a4a'}},yaxis:{{gridcolor:'#4a4a4a'}},margin:{{t:5,r:10,b:30,l:80}}}},{{responsive:true}});
// Bigrams
document.getElementById('bigrams').innerHTML=bg.map(function(b){{return '<span style="background:#4a4a4a;padding:2px 8px;border-radius:3px;margin:2px;display:inline-block">'+b[0]+' <b style="color:#a8e600">('+b[1]+')</b></span>'}}).join('');
</script></body></html>'''

    # El informe sale por el visor; AnalizarTexto sigue devolviendo las estadisticas a la celda
    neven_visor(html, nombre="AnalisisTexto", titulo="Analisis de texto")
register_function("AnalizarTexto",
    "Análisis de texto: estadísticas léxicas y 15 palabras más frecuentes. Acepta texto o la ruta de un PDF, DOCX o TXT.",
    "Miner\u00eda de texto",
    [{"name": "input_data", "description": "Texto directo o ruta a PDF, DOCX o TXT"},
     {"name": "reporte", "description": "1: abre la nube de palabras en el visor; 0: solo estadísticas (def: 0)"}])
