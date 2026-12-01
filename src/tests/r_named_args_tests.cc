// Tests de argumentos nombrados de R (named_arguments), plan de argumentos y formato de error D5.
// Estado rojo previo al fix: r_call_args.h no existia (no compila) y neven-languages.json
// no tenia named_arguments en la entrada de R.
#include <gtest/gtest.h>
#include <fstream>
#include <sstream>
#include "json11/json11.hpp"
#include "r_call_args.h"

#ifndef CMAKE_SOURCE_DIR
#error "CMAKE_SOURCE_DIR must be defined via CMake"
#endif

using RJ2XCLBuffers::CompositeFunctionCall;
using RJ2XCLBuffers::Variable;

namespace {
Variable* AddArr(CompositeFunctionCall &fc, const std::string &name) {
  auto *v = fc.add_arguments();
  v->set_name(name);
  v->mutable_arr()->add_data()->set_real(1.0);
  return v;
}
Variable* AddMissing(CompositeFunctionCall &fc, const std::string &name) {
  auto *v = fc.add_arguments();
  v->set_name(name);
  v->set_missing(true);
  return v;
}
}  // namespace

TEST(NamedArgsConfig, REntryHasNamedArgumentsAndOthersDoNot) {
  std::ifstream in(std::string(CMAKE_SOURCE_DIR) + "/Install/neven-languages.json", std::ios::binary);
  ASSERT_TRUE(in.good());
  std::stringstream ss; ss << in.rdbuf();
  std::string err;
  auto json = json11::Json::parse(ss.str(), err);
  ASSERT_TRUE(err.empty()) << err;
  bool seen_r = false;
  for (const auto &item : json.array_items()) {
    if (item["name"].string_value() == "R") {
      seen_r = true;
      EXPECT_TRUE(item["named_arguments"].bool_value());
    } else if (item["name"].string_value() == "Julia" || item["name"].string_value() == "Python") {
      EXPECT_FALSE(item["named_arguments"].bool_value()) << item["name"].string_value();
    }
  }
  EXPECT_TRUE(seen_r);
}

TEST(NamedArgsPlan, HolesAreOmittedAndNamesKept) {
  CompositeFunctionCall fc;
  fc.set_function("MR_Lineal");
  AddArr(fc, "SetDatosY"); AddArr(fc, "SetDatosX");
  AddMissing(fc, "Categorica"); AddMissing(fc, "Escala");
  AddArr(fc, "Filtro");
  AddMissing(fc, "SetDatosPredecir"); AddMissing(fc, "Constante");
  fc.add_arguments()->set_name("TipoOutput");
  fc.mutable_arguments(7)->set_real(12.0);
  auto plan = rcall::PlanCallArguments(fc);
  ASSERT_EQ(plan.size(), 4u);
  EXPECT_EQ(plan[0].index, 0); EXPECT_EQ(plan[0].name, "SetDatosY");
  EXPECT_EQ(plan[1].index, 1); EXPECT_EQ(plan[1].name, "SetDatosX");
  EXPECT_EQ(plan[2].index, 4); EXPECT_EQ(plan[2].name, "Filtro");
  EXPECT_EQ(plan[3].index, 7); EXPECT_EQ(plan[3].name, "TipoOutput");
}

TEST(NamedArgsPlan, UnnamedStaysPositionalAndDropsOnlyMissing) {
  CompositeFunctionCall fc;
  AddArr(fc, ""); AddMissing(fc, ""); AddArr(fc, "");
  auto plan = rcall::PlanCallArguments(fc);
  ASSERT_EQ(plan.size(), 2u);
  EXPECT_EQ(plan[0].name, ""); EXPECT_EQ(plan[1].name, "");
  EXPECT_EQ(plan[1].index, 2);
}

TEST(NamedArgsPlan, DotsDottedAndExtraArguments) {
  CompositeFunctionCall fc;
  AddArr(fc, "..."); AddArr(fc, "MR_Lineal.C"); AddArr(fc, "");
  auto plan = rcall::PlanCallArguments(fc);
  ASSERT_EQ(plan.size(), 3u);
  EXPECT_EQ(plan[0].name, "");
  EXPECT_EQ(plan[1].name, "MR_Lineal.C");
  EXPECT_EQ(plan[2].name, "");
}

TEST(NamedArgsPlan, AllMissingGivesEmptyPlan) {
  CompositeFunctionCall fc;
  AddMissing(fc, "a"); AddMissing(fc, "b");
  EXPECT_TRUE(rcall::PlanCallArguments(fc).empty());
}

TEST(RCallError, StripsErrorInPrefix) {
  EXPECT_EQ(rcall::FormatRCallError("MR_Lineal", "Error in if (x) { : the condition has length > 1\n"),
            "#NEVEN! R.MR_Lineal: the condition has length > 1");
}
TEST(RCallError, StripsErrorColonPrefix) {
  EXPECT_EQ(rcall::FormatRCallError("f", "Error: boom\n"), "#NEVEN! R.f: boom");
}
TEST(RCallError, KeepsMessageWithoutPrefix) {
  EXPECT_EQ(rcall::FormatRCallError("f", "boom"), "#NEVEN! R.f: boom");
}
TEST(RCallError, CollapsesMultiline) {
  EXPECT_EQ(rcall::FormatRCallError("f", "Error in g(x) : primera\n  segunda\r\ntercera\n"),
            "#NEVEN! R.f: primera segunda tercera");
}
TEST(RCallError, EmptyMessage) {
  EXPECT_EQ(rcall::FormatRCallError("f", ""), "#NEVEN! R.f: error de R sin mensaje");
}
TEST(RCallError, TruncatesLongMessage) {
  std::string out = rcall::FormatRCallError("f", std::string(1000, 'x'));
  EXPECT_EQ(out, "#NEVEN! R.f: " + std::string(300, 'x') + "...");
}
TEST(RCallError, LabelFromQualifiedFunctionAndDispatcher) {
  CompositeFunctionCall fc;
  fc.set_function("NEVEN$MR_Lineal");
  EXPECT_EQ(rcall::ProcedureLabel(fc), "MR_Lineal");
  CompositeFunctionCall d;
  d.set_function("NEVEN$.nevenx_dispatch");
  d.add_arguments()->set_str("Cholesky");
  EXPECT_EQ(rcall::ProcedureLabel(d), "Cholesky");
}