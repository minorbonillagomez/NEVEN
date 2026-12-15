#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# PLOTLY + WEBVIEW2 VIEWER                              +
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++

# .neven_webview_dir() is defined in R4XCL-0-Shared-WebView.R

Plotly <- function(SetDatosX, SetDatosY=NULL, TipoGrafico=0, Titulo="RJ2XCL Chart", TipoOutput=0)
{
  if (TipoOutput <= 0){
    return(c("[01] Lineas","[02] Barras","[03] Scatter","[04] Area","[05] Combinado"))
  }

  if (!requireNamespace("plotly", quietly=TRUE)) {
    return("Paquete plotly no instalado. Ejecute: =R.instalar(\"plotly\")")
  }
  if (!requireNamespace("htmlwidgets", quietly=TRUE)) {
    return("Paquete htmlwidgets no instalado. Ejecute: =R.instalar(\"htmlwidgets\")")
  }
  library(plotly)
  library(htmlwidgets)

  nombres <- as.character(SetDatosX[1,])
  datos <- data.frame(SetDatosX[-1,, drop=FALSE], stringsAsFactors=FALSE)
  colnames(datos) <- nombres

  # First column = labels (keep as character), rest = numeric values
  x_vals <- as.character(datos[,1])
  for (i in 2:ncol(datos)) datos[,i] <- as.numeric(datos[,i])
  p <- plot_ly()

  if (TipoOutput == 1){
    for (i in 2:ncol(datos)) p <- add_trace(p, x=x_vals, y=datos[,i], type='scatter', mode='lines+markers', name=nombres[i])
  } else if (TipoOutput == 2){
    for (i in 2:ncol(datos)) p <- add_trace(p, x=x_vals, y=datos[,i], type='bar', name=nombres[i])
  } else if (TipoOutput == 3){
    p <- add_trace(p, x=x_vals, y=datos[,2], type='scatter', mode='markers', name=nombres[2])
  } else if (TipoOutput == 4){
    for (i in 2:ncol(datos)) p <- add_trace(p, x=x_vals, y=datos[,i], type='scatter', mode='lines', fill='tozeroy', name=nombres[i])
  } else if (TipoOutput == 5){
    p <- add_trace(p, x=x_vals, y=datos[,2], type='scatter', mode='lines+markers', name=nombres[2])
    if (ncol(datos) >= 3) for (i in 3:ncol(datos)) p <- add_trace(p, x=x_vals, y=datos[,i], type='bar', name=nombres[i])
  }

  p <- layout(p, title=Titulo, xaxis=list(title=nombres[1]), yaxis=list(title="Valor"))

  # Publica el JSON de Plotly en el visor (decenas de KB en lugar de un HTML autocontenido)
  return(.neven_visor(p, nombre = paste0("GR_PlotlyView.", TipoOutput), titulo = Titulo, huella = nombres))
}

attr(Plotly, "description") = list(
  "Genera gr\u00e1ficos Plotly interactivos para WebView2",
  SetDatosX="Rango con encabezados",
  SetDatosY="No utilizado",
  TipoGrafico="No utilizado",
  Titulo="T\u00edtulo del gr\u00e1fico",
  TipoOutput="0:Procedimientos, 1:L\u00edneas, 2:Barras, 3:Scatter, 4:\u00c1rea, 5:Combinado"
)
attr(Plotly, "category") <- "Gr\u00e1ficos y mapas"
# Nombre anterior (D6): =R.GR_PlotlyView() sigue funcionando como alias de =R.Plotly().
GR_PlotlyView <- Plotly
