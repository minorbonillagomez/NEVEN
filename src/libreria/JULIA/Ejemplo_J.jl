"""
Calcula el monto final con interes compuesto, redondeado a 2 decimales.

# Arguments
- `capital`: Monto inicial en la moneda local, por ejemplo 1000.
- `tasa`: Tasa de interes por periodo como decimal, por ejemplo 0.05 para 5%.
- `periodos`: Numero de periodos de capitalizacion, por ejemplo 12 meses.
"""
function InteresCompuesto(capital, tasa, periodos)
    return round(capital * (1 + tasa) ^ periodos, digits=2)
end
