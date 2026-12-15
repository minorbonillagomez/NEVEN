#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# CLUSTERING JERARQUICO: FUNCION DE EXCEL SOBRE EL .Studio.R
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
# Forma oficial (CONTRATO_FUNCIONES.md):
#   =R.Jerarquico(SetDatosX, SetDatosY, Escala, Categorica, Filtro,
#                 TipoOutput, SetDatosPredecir, K, Metodo, Distancia)
# SetDatosY y SetDatosPredecir estan reservadas y este procedimiento no las usa.
# El escalado lo hace la propia funcion .Studio con Escala (1 = estandarizar).
# TipoOutput = 0 devuelve la lista de salidas sin necesitar datos.
#+++++++++++++++++++++++++++++++++++++++++++++++++++++++
Jerarquico <- function(
    SetDatosX,
    SetDatosY = NULL,
    Escala = 0,
    Categorica = 0,
    Filtro = NULL,
    TipoOutput = 0,
    SetDatosPredecir = NULL,
    K = 3,
    Metodo = 1,
    Distancia = 1
)
{
  Salidas <- c("asignaciones", "resumen_clusters", "centroides", "alturas_fusion")
  if (TipoOutput <= 0) return(R4XCL_INT_SALIDAS(Salidas))
  DT <- R4XCL_INT_DATOS(SetDatosX = SetDatosX, Escala = 0, Filtro = Filtro, Categorica = Categorica)
  Slots <- AD_ClusteringJerarquico.Studio(DT, K, isTRUE(as.numeric(Escala) == 1), Metodo, Distancia)
  return(R4XCL_INT_SLOTS(Slots, TipoOutput))
}
DialogosXCL <- R4XCL_INT_DIALOGOS()
attr(Jerarquico, "description") <- list(
  Detalle = "Agrupa observaciones con clustering jer\u00e1rquico aglomerativo",
  SetDatosX = "Datos num\u00e9ricos a agrupar, encabezado en la fila 1",
  SetDatosY = "Reservado, este procedimiento no lo usa",
  Escala = DialogosXCL$Escala,
  Categorica = DialogosXCL$Categorica,
  Filtro = DialogosXCL$Filtro,
  TipoOutput = "0:Lista de salidas, 1:Asignaciones, 2:Resumen de clusters, 3:Centroides, 4:Alturas de fusi\u00f3n",
  SetDatosPredecir = "Reservado, este procedimiento no lo usa",
  K = "Cantidad de clusters requeridos (3:Default)",
  Metodo = "M\u00e9todo de enlace. 1:Ward.D2, 2:Completo, 3:Promedio, 4:Simple (1:Default)",
  Distancia = "Medida de distancia. 1:Euclidiana, 2:Manhattan (1:Default)"
)
attr(Jerarquico, "category") <- "An\u00e1lisis de datos"
attr(Jerarquico, "tipo_outputs") <- c("Ayuda", "asignaciones", "resumen_clusters", "centroides", "alturas_fusion")
