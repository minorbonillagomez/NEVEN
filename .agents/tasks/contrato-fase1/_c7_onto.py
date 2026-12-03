import sys
p = sys.argv[1]
t = open(p, encoding="utf-8", newline="").read()
assert "\r\n" in t
t = t.replace("\r\n", "\n")


def rep(old, new):
    global t
    assert t.count(old) == 1, old[:50]
    t = t.replace(old, new)


rep('  version: "1.0"\n  paquete: 2', '  version: "1.1"\n  paquete: 2')
rep('ultima_actualizacion: "2026-08-19"', 'ultima_actualizacion: "2026-12-01"')
rep('''          Nombrar los argumentos de NevenX es Fase 2.
        como_verificar: "Leer codigo de .nevenx_dispatch: TipoOutput <- .nevenx_as_scalar(a2, ...)"
''', '''          Nombrar los argumentos de NevenX es Fase 2.
          Contrato unico (D3, CONTRATO_FUNCIONES.md): las funciones nuevas y las adaptadas
          NO pasan por NevenX. Se llaman directo =R.Procedimiento(...) con las 7 posiciones
          estandar fijas (SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput en la
          posicion 6, SetDatosPredecir) y los extras desde la posicion 8. Desde d6d2d91 la
          entrada R de neven-languages.json lleva named_arguments=true: ControlR omite los
          huecos y llama a la funcion con los argumentos por nombre, asi que un hueco toma
          el valor por defecto de la firma. La regla "TipoOutput en a2" aplica solo a las
          funciones legacy que se invocan por NevenX.
        como_verificar: >
          Leer codigo de .nevenx_dispatch: TipoOutput <- .nevenx_as_scalar(a2, ...).
          Para una funcion del contrato: formals(Funcion)[6] debe llamarse TipoOutput y
          python src/scripts/neven_lint.py --enforce no debe reportar CF-02/CF-03.
''')
old = t[t.index("      - id: INV-LR-03"):t.index("      - id: INV-LR-04")]
new = '''      - id: INV-LR-03
        descripcion: >
          RETORNO Y ERRORES. Una funcion retorna un data.frame (o una matriz/vector que
          ControlR sepa serializar); ControlR serializa el ultimo valor evaluado a
          _parse_slots_from_variable(). El prefijo R4XCL_ en las columnas es convencion de
          las funciones legacy (MR_*, ST_*), no es obligatorio en las del contrato unico.
          ERRORES (D5): una funcion del contrato lanza stop("mensaje claro") y ControlR
          devuelve en la celda "#NEVEN! R.Procedimiento: mensaje" (una linea, maximo 300
          caracteres). NO debe devolver data.frame(R4XCL_Error = ...) en codigo nuevo.
          R4XCL_Error queda solo por compatibilidad en funciones legacy y en NevenX.R.
          TipoOutput = 0 devuelve la ayuda con las salidas (R4XCL_INT_SALIDAS) sin leer datos.
        como_verificar: >
          Select-String -Path 'archivo.R' -Pattern 'R4XCL_Error' en una funcion nueva
          debe dar 0 resultados. Llamar la funcion con un TipoOutput inexistente y comprobar
          en Excel que la celda empieza con "#NEVEN! R.".

'''
t = t.replace(old, new)
i = t.index("      - id: INV-LR-04")
j = t.index("    deploy:", i)
add = '''      - id: INV-LR-05
        descripcion: >
          UNA SOLA UBICACION Y LINT OBLIGATORIO (F1-3, Fase 1). El codigo de una funcion
          vive solo en src/libreria; no se copia a src/Install/functions (alli quedan los
          sidecars JSON). Toda funcion, sidecar, alias o fichero nuevo debe cumplir
          CF-01..CF-10 y CF-12 de CONTRATO_FUNCIONES.md: neven_lint.py --enforce falla ante
          cualquier violacion que no este en src/scripts/neven_lint_allowlist.json (linea
          base congelada, que solo puede encogerse). La plantilla de partida es
          src/libreria/PLANTILLAS/Plantilla.R (y .jl, .py con sus sidecars).
        como_verificar: >
          python src/scripts/neven_lint.py --enforce  # codigo de salida 0
          python -m pytest src/tests/test_neven_lint_enforce.py -q

'''
t = t[:j].rstrip("\n") + "\n\n" + add + t[j:]
i = t.index("      - id: INV-SJ-05")
j = t.index("    deploy:", i)
add = '''      - id: INV-SJ-06
        descripcion: >
          CONTRATO UNICO (D6, D7). function_name_xll es el nombre corto oficial de la
          funcion de Excel (R.ACP: "ACP"; R.FGLS: "FGLS"), sin prefijo de familia: el
          nombre largo (AD_ACP.C, RG_FGLS) pasa a alias en aliases.json y en la tabla
          .neven_aliases de NevenX.R, editadas a la vez. La familia se declara como
          metadato (family/categoria). tipo_outputs incluye id 0 (ayuda) y los ids reales
          de la funcion. nevenx_positions solo describe las posiciones a0..aN que NevenX
          compacta; las funciones del contrato no dependen de el. Un sidecar cuyo
          function_name_xll no existe en el codigo es "fantasma" (CF-05) y no se agrega.
        como_verificar: >
          python src/scripts/neven_lint.py --enforce  # CF-05 y CF-06 sin violaciones nuevas

'''
t = t[:j].rstrip("\n") + "\n\n" + add + t[j:]
rep('"INV-LR-03: todos los TipoOutput retornan data.frame con R4XCL_"',
    '"INV-LR-03: errores con stop() (formato #NEVEN!), TipoOutput=0 devuelve la ayuda; R4XCL_Error solo legacy"')
rep('''      - "INV-SJ-05: campo 'id' unico entre todos los sidecars"''',
    '''      - "INV-SJ-05: campo 'id' unico entre todos los sidecars"
      - "INV-SJ-06: function_name_xll es el nombre corto oficial y existe como funcion (python src/scripts/neven_lint.py --enforce)"''')
open(p, "w", encoding="utf-8", newline="").write(t.replace("\n", "\r\n"))
import yaml
d = yaml.safe_load(open(p, encoding="utf-8"))
print("YAML OK", len(d["componentes"]), d["meta"]["version"])
