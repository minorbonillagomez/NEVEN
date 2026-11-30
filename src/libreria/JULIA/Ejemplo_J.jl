"""
    InteresCompuesto(capital, tasa, periodos)

Calcula el interes compuesto.
- capital: Monto inicial en la moneda local (ej: 1000)
- tasa: Tasa de interes por periodo como decimal (ej: 0.05 = 5%)
- periodos: Numero de periodos de capitalizacion (ej: 12 meses)

Uso en Excel: =J.InteresCompuesto(1000, 0.05, 12)
"""
function InteresCompuesto(capital, tasa, periodos)
    return round(capital * (1 + tasa) ^ periodos, digits=2)
end
