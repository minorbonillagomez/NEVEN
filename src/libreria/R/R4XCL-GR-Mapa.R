#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# MAPA ISO3
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++

MapaISO <- function(NombrePaises, Valores, Titulo )
  {

  #-------------------------->>>
  # VALIDACIONES
  #-------------------------->>>
  # if (missing(NombrePaises)) {
  #   stop("Error: NombrePaises es un parámetro obligatorio.")
  # }
  # if (missing(Valores)) {
  #   stop("Error: Valores es un parámetro obligatorio.")
  # }
  # if (missing(Titulo)) {
  #   stop("Error: Titulo es un parámetro obligatorio.")
  # }
  # if (!is.character(NombrePaises)) {
  #   stop("Error: NombrePaises debe ser un vector de caracteres.")
  # }
  # if (!is.numeric(Valores)) {
  #   stop("Error: Valores debe ser un vector numérico.")
  # }
  # if (length(NombrePaises)!= length(Valores)) {
  #   stop("Error: NombrePaises y Valores deben tener la misma longitud.")
  # }
  
  #-------------------------->>>
  # PREPARACION DE DATOS Y PARAMETROS
  #-------------------------->>>
  
  paises  <- as.character(unlist(NombrePaises))
  valores <- as.numeric(unlist(Valores))
  if (length(paises) != length(valores)) {
    stop("NombrePaises y Valores deben tener la misma longitud.")
  }
  titulo <- as.character(unlist(Titulo))[1]
  if (is.na(titulo) || !nzchar(titulo)) titulo <- "Mapa por pais (ISO3)"
  fig <- list(
    data = list(list(type = "choropleth", locationmode = "ISO-3",
                     locations = I(paises), z = I(valores),
                     colorscale = "Viridis", colorbar = list(title = list(text = "Valor")))),
    layout = list(title = list(text = titulo), geo = list(showframe = FALSE, projection = list(type = "natural earth"))))
  #-------------------------->>>
  # RESULTADO FINAL
  #-------------------------->>>
  return(.neven_visor(fig, nombre = "MP_MapaISO03", titulo = titulo, huella = c("ISO3", "Valor")))
}
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# FIN DE PROCEDIMIENTO
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
attr(MapaISO, "description") <- list(
  Detalle = "Dibuja un mapa mundial coloreado seg\u00fan un valor num\u00e9rico por pa\u00eds",
  NombrePaises = "C\u00f3digos ISO3 de los pa\u00edses (ej: CRI, USA)",
  Valores = "Valor num\u00e9rico de cada pa\u00eds, en el mismo orden",
  Titulo = "T\u00edtulo del mapa"
)
attr(MapaISO, "category") <- "Gr\u00e1ficos y mapas"
# Nombre anterior (D6): =R.MP_MapaISO03() sigue funcionando como alias de =R.MapaISO().
MP_MapaISO03 <- MapaISO
