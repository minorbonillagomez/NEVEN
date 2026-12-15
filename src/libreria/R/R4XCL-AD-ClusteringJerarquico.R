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
attr(Jerarquico, "description") <- "Clustering jerarquico aglomerativo. TipoOutput: 0=ayuda"
attr(Jerarquico, "category") <- "An\u00e1lisis de datos"
attr(Jerarquico, "tipo_outputs") <- c("Ayuda", "asignaciones", "resumen_clusters", "centroides", "alturas_fusion")
