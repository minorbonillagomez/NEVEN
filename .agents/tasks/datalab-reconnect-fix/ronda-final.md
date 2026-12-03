# Ronda final (pedida por el usuario)

Los puntos (1) y (2) del replace_remaining YA estan hechos en 43935b7. Lo que falta es el hallazgo 2 de review.json:

- Tras un fallo de reconexion (KeyError / _discover_pipe sin pipe vivo) la factory de pipe (pipe_client_factory / pipe_factory de start_studio.py) conserva el cliente ya cerrado. Arreglarlo: invalidar esa entrada (o hacer que la factory deje de devolver un cliente cerrado) para que la siguiente peticion redescubra sin depender de reconocer el error 6.
- Test que falle sin este cambio (p. ej. la siguiente peticion falla con un codigo NO listado o con _handle=None y aun asi debe reconectar).
- De paso, si es trivial: test propio del endpoint /api/{lang} y los detalles menores del test (rama redundante en _Client.send_code, salto de linea final).
