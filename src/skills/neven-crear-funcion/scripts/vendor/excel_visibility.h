#pragma once
/**
 * @file excel_visibility.h
 * @brief Pure rules that decide which language functions are NOT registered in Excel.
 *
 * Hidden functions stay callable by name (NevenX, Studio, DataLab). Only the
 * xlfRegister call is skipped. The list is mirrored in src/scripts/neven_lint.py
 * (is_hidden_from_excel); keep both in sync.
 */
#include <algorithm>
#include <cctype>
#include <map>
#include <string>
#include <utility>
#include <vector>

namespace rj2xcl {

/// One exported function as seen by the registration loop.
struct ExcelFunctionRef {
  std::string prefix;  ///< Engine prefix: "R", "J", "P".
  std::string name;    ///< Real function name.
  std::string alias;   ///< Alias shown in Excel (empty = name).
};

namespace excel_visibility_detail {

inline bool StartsWith(const std::string& s, const char* p) { return s.rfind(p, 0) == 0; }

inline bool EndsWith(const std::string& s, const std::string& suffix) {
  return s.size() >= suffix.size() &&
         s.compare(s.size() - suffix.size(), suffix.size(), suffix) == 0;
}

inline std::string Lower(std::string s) {
  std::transform(s.begin(), s.end(), s.begin(),
                 [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
  return s;
}

}  // namespace excel_visibility_detail

/// True when the function must not be registered in Excel (internal, system or helper).
inline bool IsHiddenFromExcel(const std::string& prefix, const std::string& name) {
  using namespace excel_visibility_detail;
  if (name.empty()) return true;
  // Filters that already existed in excel_api_functions.cc.
  if (name.find("R4XCL_INT") != std::string::npos ||
      name == "BERT.graphics.device" || name == "NEVEN.last.plot" ||
      name == "Extraer_outputs" || name == "AD_plot_rolcor_estim_heatmap" ||
      StartsWith(name, ".neven_") || StartsWith(name, "_neven_") || name[0] == '_') {
    return true;
  }
  // Studio wrappers and helpers of the other layers.
  if (EndsWith(name, ".Studio") || EndsWith(name, "_Studio")) return true;
  if (name == "r_object_to_slots" || name == "AD_prueba") return true;
  // Hidden by the author (depuracion-2): still callable by name. GraficoInteractivo is covered by Studio.
  if (name == "GraficoInteractivo" || name == "GR_GraficoInteractivo" ||
      name == "JML_Clasificacion" || name == "Clasificacion") {
    return true;
  }
  if (StartsWith(name, "NEVEN.pluto_") || StartsWith(name, "UT_INSTALACION_") ||
      StartsWith(name, "UC_Ejemplo")) {
    return true;
  }
  if (prefix == "P") {
    if (name == "render_plot" || name == "check_package" || name == "get_available_packages") return true;
    if (StartsWith(name, "quarto_") || StartsWith(name, "ai_")) return true;
  }
  return false;
}

/**
 * @brief Computes, for each entry, whether it is hidden from Excel.
 *
 * Applies IsHiddenFromExcel and then the case-collision rule: Excel does not
 * distinguish upper and lower case, so two visible functions of the same engine
 * whose displayed names differ only by case would clash (R.instalar / R.Instalar).
 * The one starting with an upper-case letter is registered; the others are hidden.
 * If none starts in upper case, the first one is kept.
 * The result has the same size and order as the input.
 */
inline std::vector<bool> ComputeHiddenFlags(const std::vector<ExcelFunctionRef>& entries) {
  using namespace excel_visibility_detail;
  std::vector<bool> hidden(entries.size(), false);
  std::map<std::string, std::vector<size_t>> groups;  // "prefix\x1flower(display)" -> indexes
  for (size_t i = 0; i < entries.size(); ++i) {
    const auto& e = entries[i];
    if (IsHiddenFromExcel(e.prefix, e.name)) {
      hidden[i] = true;
      continue;
    }
    const std::string& shown = e.alias.empty() ? e.name : e.alias;
    groups[e.prefix + '\x1f' + Lower(shown)].push_back(i);
  }
  for (const auto& kv : groups) {
    const auto& idx = kv.second;
    if (idx.size() < 2) continue;
    size_t keep = idx[0];
    for (size_t i : idx) {
      const auto& e = entries[i];
      const std::string& shown = e.alias.empty() ? e.name : e.alias;
      if (!shown.empty() && std::isupper(static_cast<unsigned char>(shown[0]))) {
        keep = i;
        break;
      }
    }
    for (size_t i : idx) {
      const auto& e = entries[i];
      const auto& a = entries[keep];
      const std::string& s1 = e.alias.empty() ? e.name : e.alias;
      const std::string& s2 = a.alias.empty() ? a.name : a.alias;
      // Exact duplicates (same spelling) are not a case collision: leave them as before.
      if (i != keep && s1 != s2) hidden[i] = true;
    }
  }
  return hidden;
}

}  // namespace rj2xcl