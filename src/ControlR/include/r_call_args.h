/**
 * Copyright (c) 2026 NEVEN Project
 *
 * Helpers de RCall sin dependencia de la API C de R (testeables en rj2xcl_tests).
 *  - PlanCallArguments: argumentos que se envian a R (omite kMissing, conserva el nombre).
 *  - ProcedureLabel / FormatRCallError: error visible "#NEVEN! R.<funcion>: <mensaje>" (D5).
 * Julia y Python adoptaran el mismo formato en la Fase 2.
 */
#pragma once
#include <string>
#include <vector>
#include "variable.pb.h"

namespace rcall {

struct ArgSlot {
  int index;
  std::string name;
};

inline std::vector<ArgSlot> PlanCallArguments(const RJ2XCLBuffers::CompositeFunctionCall &fc) {
  std::vector<ArgSlot> plan;
  const int len = fc.arguments_size();
  for (int i = 0; i < len; i++) {
    const auto &argument = fc.arguments(i);
    if (argument.value_case() == RJ2XCLBuffers::Variable::ValueCase::kMissing) continue;
    plan.push_back({i, argument.name() == "..." ? std::string() : argument.name()});
  }
  return plan;
}

inline std::string ProcedureLabel(const RJ2XCLBuffers::CompositeFunctionCall &fc) {
  std::string fn = fc.function();
  const size_t pos = fn.rfind('$');
  if (pos != std::string::npos) fn = fn.substr(pos + 1);
  if (fn == ".nevenx_dispatch" && fc.arguments_size() > 0 &&
      fc.arguments(0).value_case() == RJ2XCLBuffers::Variable::ValueCase::kStr &&
      !fc.arguments(0).str().empty()) {
    return fc.arguments(0).str();
  }
  return fn;
}

inline std::string FormatRCallError(const std::string &label, std::string rmsg) {
  const std::string kErrIn = "Error in ";
  const std::string kErr = "Error: ";
  if (rmsg.compare(0, kErrIn.size(), kErrIn) == 0) {
    size_t cut = rmsg.find(" : ");
    if (cut != std::string::npos) rmsg = rmsg.substr(cut + 3);
    else rmsg = rmsg.substr(kErrIn.size());
  } else if (rmsg.compare(0, kErr.size(), kErr) == 0) {
    rmsg = rmsg.substr(kErr.size());
  }
  std::string msg;
  bool pending_space = false;
  for (char c : rmsg) {
    if (c == '\r' || c == '\n' || c == '\t' || c == ' ') {
      pending_space = !msg.empty();
    } else {
      if (pending_space) msg.push_back(' ');
      pending_space = false;
      msg.push_back(c);
    }
  }
  if (msg.empty()) msg = "error de R sin mensaje";
  else if (msg.size() > 300) msg = msg.substr(0, 300) + "...";
  return "#NEVEN! R." + label + ": " + msg;
}

}  // namespace rcall