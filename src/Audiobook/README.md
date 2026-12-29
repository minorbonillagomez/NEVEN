# NEVEN Audiobook

Generador de audiolibros de NEVEN Studio. Convierte EPUB y PDF a M4B con capítulos navegables y portada, usando síntesis de voz. Studio arranca este servidor desde el botón Audiobook.

## Características

- Parseo de EPUB y PDF con detección de capítulos.
- Voces de Windows (SAPI) sin conexión: Sabina, Raúl, David, Zira u otras que tenga instaladas.
- Empaquetado M4B con capítulos navegables y portada.
- Procesamiento por capítulos.

## Qué usa Internet y qué no

- Las voces de Windows (SAPI) funcionan sin conexión.
- Edge TTS usa el servicio en la nube de Microsoft.
- Piper descarga su modelo de voz de Hugging Face la primera vez que se usa.
- Argos Translate descarga sus modelos de traducción.
- DeepL es un servicio en la nube y necesita su clave.

## Dependencias

NEVEN no instala estos paquetes. Los instala el usuario con su Python.

Obligatorios (Python 3.12):

```
flask ebooklib lxml PyMuPDF markitdown pyttsx3 edge-tts
```

Opcionales, según la función:

```
qrcode         # código QR para descargar el M4B desde el teléfono
piper-tts      # voz neural sin conexión
argostranslate # traducción sin conexión
deepl          # traducción con el servicio DeepL
marker-pdf     # OCR y PDF complejos (pesado)
```

Comando para una consola (el usuario lo ejecuta):

```
python -m pip install flask ebooklib lxml PyMuPDF markitdown pyttsx3 edge-tts
```

Desde Excel: `=P.Instalar("flask ebooklib lxml PyMuPDF markitdown pyttsx3 edge-tts")`.

Además:

- **FFmpeg**, obligatorio para generar el M4B: `winget install Gyan.FFmpeg`. El servidor lo busca en el PATH y en la carpeta de paquetes de WinGet.
- **Voces de Windows** instaladas (Windows 11).

`requirements.txt` documenta la misma lista; ningún instalador de NEVEN lo ejecuta.

## Estructura

```
Audiobook/
├── neven_audiobook_server.py  # servidor Flask que Studio arranca
├── pipeline.py                # orquestador principal
├── api/                       # rutas HTTP
├── parsers/                   # EPUB, PDF, Markdown, Marker
├── tts/                       # motores de voz (Windows, Edge, Piper)
├── translator/                # traducción (Argos, DeepL)
├── muxer/                     # FFmpeg para el M4B
└── server/                    # servidor HTTP anterior
```

Carpetas de trabajo que crea el servidor bajo `Audiobook-Outputs\`, junto a `Audiobook\`: `Audiobook-Outputs\uploads`, `Audiobook-Outputs\output` y `Audiobook-Outputs\models`. En el primer arranque mueve a ellas los `uploads`, `output` y `models` de versiones anteriores (solo si la carpeta nueva esta vacia; de `models` solo los modelos de Piper). Los M4B y los Markdown que genera quedan en `Audiobook-Outputs\output`; la interfaz muestra la ruta completa.

## Aplicación complementaria

**Nevem Player** (Android) reproduce audiolibros M4B con navegación por capítulos nativos, retroceso automático, temporizador de sueño y biblioteca visual con portadas.

---
*Parte del ecosistema NEVEN*
