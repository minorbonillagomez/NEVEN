"""
Calcula el monto final con interés compuesto, redondeado a 2 decimales.

# Arguments
- `capital`: Monto inicial en la moneda local, por ejemplo 1000.
- `tasa`: Tasa de interés por período como decimal, por ejemplo 0.05 para 5%.
- `periodos`: Número de períodos de capitalización, por ejemplo 12 meses.
"""
function InteresCompuesto(capital, tasa, periodos)
    return round(capital * (1 + tasa) ^ periodos, digits=2)
end
