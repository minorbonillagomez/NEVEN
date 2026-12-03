/**
 * plotly-palette.js - aplica la paleta de colores de NEVEN Studio (ColorPalettes) a una figura Plotly.
 *
 * Funcion pura: apply(fig, palette) devuelve una copia tematizada y no modifica la figura original,
 * de modo que el Visor puede guardar el JSON recibido y volver a tematizarlo cuando el usuario cambia
 * de paleta, sin ejecutar otra vez la funcion de Excel.
 *
 * Convencion de declaracion (identica en R, Julia y Python; es JSON Plotly normal, el campo `meta`
 * de Plotly admite cualquier valor):
 *   trace.meta = { neven: { color: "categorical" | "sequential" | "fixed", index: <entero, opcional> } }
 *   layout.meta = { neven: { annotations: { color: "categorical", index: <entero, opcional> } } }
 *
 *  - "categorical": la traza toma un color de la paleta (index base 0, con vuelta al inicio; si falta,
 *    el orden entre las trazas categoricas). Sustituye marker.color y line.color cuando son un solo color.
 *  - "sequential": la traza toma una escala continua de la paleta (colores ordenados de oscuro a claro)
 *    en colorscale / marker.colorscale (mapas de calor, escalas de color).
 *  - "fixed" o sin declarar: no se toca ningun color de la traza (alertas rojo/verde, colores con
 *    significado). Es la regla por omision, asi los graficos existentes no cambian.
 *  - layout.meta.neven.annotations: las anotaciones (flechas, etiquetas) toman un color categorico.
 *  - Siempre se fija layout.colorway con la paleta, que solo afecta a las trazas sin color propio.
 */
(function (root) {
  'use strict';

  function clone(o) { return JSON.parse(JSON.stringify(o)); }

  function declared(meta) {
    return meta && typeof meta === 'object' && meta.neven && typeof meta.neven === 'object' ? meta.neven : null;
  }

  function luminance(hex) {
    var m = /^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(String(hex));
    if (!m) { return 0; }
    return 0.2126 * parseInt(m[1], 16) + 0.7152 * parseInt(m[2], 16) + 0.0722 * parseInt(m[3], 16);
  }

  /** Escala secuencial [[0,c],...,[1,c]] con los colores de la paleta de oscuro a claro. */
  function sequentialScale(colors) {
    var sorted = colors.slice().sort(function (a, b) { return luminance(a) - luminance(b); });
    if (sorted.length === 1) { return [[0, sorted[0]], [1, sorted[0]]]; }
    return sorted.map(function (c, i) { return [i / (sorted.length - 1), c]; });
  }

  function pick(colors, index) {
    var n = colors.length;
    return colors[((index % n) + n) % n];
  }

  function isSingleColor(c) { return c === undefined || c === null || typeof c === 'string'; }

  function themeCategorical(trace, color) {
    var hasMarker = trace.marker && typeof trace.marker === 'object';
    var hasLine = trace.line && typeof trace.line === 'object';
    if (hasMarker && isSingleColor(trace.marker.color)) { trace.marker.color = color; }
    if (hasLine && isSingleColor(trace.line.color)) { trace.line.color = color; }
    if (!hasMarker && !hasLine) { trace.marker = { color: color }; }
  }

  function themeSequential(trace, scale) {
    if (trace.colorscale !== undefined || /^(heatmap|contour|surface|histogram2d|heatmapgl)/.test(trace.type || '')) {
      trace.colorscale = scale;
    }
    if (trace.marker && typeof trace.marker === 'object' &&
        (trace.marker.colorscale !== undefined || Array.isArray(trace.marker.color))) {
      trace.marker.colorscale = scale;
    }
  }

  /**
   * @param {Object} fig     figura Plotly { data: [...], layout: {...} }
   * @param {Object} palette paleta de ColorPalettes ({ colors: [...] })
   * @returns {Object} copia tematizada
   */
  function apply(fig, palette) {
    var out = clone(fig || {});
    var colors = palette && Array.isArray(palette.colors) && palette.colors.length ? palette.colors : null;
    if (!colors) { return out; }
    out.layout = out.layout || {};
    out.layout.colorway = colors.slice();
    var scale = sequentialScale(colors);
    var next = 0;
    (out.data || []).forEach(function (trace) {
      var d = declared(trace && trace.meta);
      if (!d) { return; }
      if (d.color === 'categorical') {
        var idx = typeof d.index === 'number' ? d.index : next;
        next += 1;
        themeCategorical(trace, pick(colors, idx));
      } else if (d.color === 'sequential') {
        themeSequential(trace, scale);
      }
    });
    var ld = declared(out.layout.meta);
    var an = ld && ld.annotations;
    if (an && an.color === 'categorical' && Array.isArray(out.layout.annotations)) {
      var c = pick(colors, typeof an.index === 'number' ? an.index : next);
      out.layout.annotations.forEach(function (a) {
        a.arrowcolor = c;
        a.font = a.font || {};
        a.font.color = c;
      });
    }
    return out;
  }

  var api = { apply: apply, sequentialScale: sequentialScale };
  root.NEVENPlotlyPalette = api;
  if (typeof module !== 'undefined' && module.exports) { module.exports = api; }
})(typeof window !== 'undefined' ? window : globalThis);
