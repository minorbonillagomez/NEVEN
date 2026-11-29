#pragma once
// Resolucion de nombres con punto ("Modulo.Funcion") sin depender de la API de Julia,
// para poder probarla sin libjulia. Si un elemento intermedio no existe o no es un
// modulo, devuelve el valor "nothing" en lugar de desreferenciar un modulo nulo
// (que terminaba el proceso ControlJulia).
#include <string>
#include <vector>

// Ops debe ofrecer:
//   Value nothing();
//   Value main_module();
//   Value get_function(const std::string &name);          // nombre simple en Main, puede ser NULL
//   Value get_global(Value module, const std::string &n);  // puede ser NULL
//   bool  is_module(Value v);
template <typename Value, typename Ops>
Value ResolveDottedName(const std::vector<std::string> &elements, Ops &ops) {
  Value result = ops.nothing();
  if (elements.empty()) return result;
  if (elements.size() == 1) return ops.get_function(elements[0]);
  Value current = ops.get_global(ops.main_module(), elements[0]);
  for (size_t i = 1; i < elements.size(); i++) {
    if (current == nullptr || !ops.is_module(current)) return ops.nothing();
    current = ops.get_global(current, elements[i]);
  }
  if (current == nullptr) return ops.nothing();
  return current;
}