# ─── Ejemplo: Indice de Masa Corporal ────────────────────────
# Uso en Excel: =R.IMC(70, 1.75)

IMC <- function(peso_kg, altura_m) {
  resultado <- peso_kg / (altura_m ^ 2)
  round(resultado, 2)
}

attr(IMC, "description") <- list(
  "Calcula el \u00cdndice de Masa Corporal (IMC) a partir del peso y la altura",
  peso_kg  = "Peso de la persona en kilogramos (ej: 70)",
  altura_m = "Altura de la persona en metros (ej: 1.75)"
)
attr(IMC, "category") <- "Ejemplos"
