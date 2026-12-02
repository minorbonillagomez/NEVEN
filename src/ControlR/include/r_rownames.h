/**
 * Copyright (c) 2026 NEVEN Project
 *
 * Regla de nombres de fila hacia Excel (sin dependencia de la API C de R, testeable en rj2xcl_tests).
 * Los nombres de fila que son solo numeracion (enteros positivos en texto, sin ceros a la izquierda,
 * estrictamente crecientes: "1".."n" o ids con huecos como "1","2","4") no se emiten, para que Excel
 * no muestre una columna de ids. Cualquier otro nombre se conserva.
 */
#pragma once
#include <string>
#include <vector>
namespace rownames {
inline bool IsDefaultRowNames(const std::vector<std::string> &names) {
  unsigned long long previous = 0;
  for (const auto &name : names) {
    if (name.empty() || name.size() > 15 || name[0] == '0') return false;
    unsigned long long value = 0;
    for (char c : name) {
      if (c < '0' || c > '9') return false;
      value = value * 10 + static_cast<unsigned long long>(c - '0');
    }
    if (value <= previous) return false;
    previous = value;
  }
  return !names.empty();
}
}  // namespace rownames