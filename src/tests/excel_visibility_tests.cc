// Tests de las reglas de visibilidad de funciones en Excel (excel_visibility.h, FEAT-005).
#include <gtest/gtest.h>
#include <string>
#include <utility>
#include <vector>
#include "excel_visibility.h"

using rj2xcl::ComputeHiddenFlags;
using rj2xcl::ExcelFunctionRef;
using rj2xcl::ExcelMacroType;
using rj2xcl::IsHiddenFromExcel;
using rj2xcl::IsLegacyAlias;

TEST(ExcelVisibility, HidesStudioWrappersAndHelpers) {
  for (const char* p : {"R", "J", "P"}) {
    EXPECT_TRUE(IsHiddenFromExcel(p, "Regresion.Studio")) << p;
    EXPECT_TRUE(IsHiddenFromExcel(p, "ECM_Studio")) << p;
    EXPECT_TRUE(IsHiddenFromExcel(p, "r_object_to_slots")) << p;
    EXPECT_TRUE(IsHiddenFromExcel(p, "NEVEN.pluto_start")) << p;
    EXPECT_TRUE(IsHiddenFromExcel(p, "UT_INSTALACION_R")) << p;
    EXPECT_TRUE(IsHiddenFromExcel(p, "UC_EjemploIMC")) << p;
    EXPECT_TRUE(IsHiddenFromExcel(p, "AD_prueba")) << p;
  }
}

TEST(ExcelVisibility, HidesFunctionsHiddenByTheAuthor) {
  EXPECT_TRUE(IsHiddenFromExcel("R", "GraficoInteractivo"));
  EXPECT_TRUE(IsHiddenFromExcel("R", "GR_GraficoInteractivo"));
  // J.Clasificacion y J.JML_Clasificacion se registran (macro type 0), ya no se omiten.
  EXPECT_FALSE(IsHiddenFromExcel("J", "JML_Clasificacion"));
  EXPECT_FALSE(IsHiddenFromExcel("J", "Clasificacion"));
  EXPECT_FALSE(IsHiddenFromExcel("J", "KNN"));
  EXPECT_FALSE(IsHiddenFromExcel("R", "Grafico"));
}

TEST(ExcelVisibility, LegacyAliasesAreRegisteredWithMacroTypeZero) {
  const std::vector<std::pair<const char*, const char*>> legacy = {
      {"R", "MR_Lineal"},         {"R", "ST_SeriesTemporales"}, {"R", "AD_KMedias.C"},
      {"R", "MM_Cholesky"},       {"J", "JML_Regresion"},       {"J", "Clasificacion"},
      {"J", "JML_Clasificacion"}, {"J", "Calculo"},             {"P", "LogisticRegression"},
      {"P", "PM_Cholesky"},       {"P", "distancia"},           {"J", "JC_Archivos"},
      {"J", "JC_Utilidades"},     {"J", "JM_Algebra"},          {"J", "JM_Calculo"},
      {"R", "MM_Algebra.C"}};
  for (const auto& e : legacy) {
    EXPECT_TRUE(IsLegacyAlias(e.first, e.second)) << e.first << "." << e.second;
    EXPECT_EQ(ExcelMacroType(e.first, e.second), 0) << e.first << "." << e.second;
    EXPECT_FALSE(IsHiddenFromExcel(e.first, e.second)) << e.first << "." << e.second;
  }
}

TEST(ExcelVisibility, FinalNamesAreVisibleInTheWizard) {
  for (const char* p : {"R", "J", "P"}) {
    for (const char* n : {"RegresionLineal", "SeriesTemporales", "KMedias", "Cholesky", "Instalar",
                          "ACP", "RegresionBinaria", "KNN", "Distancias", "EDO", "Descomposicion",
                          "PropiedadesMatriz", "ResolverSistema"}) {
      EXPECT_FALSE(IsLegacyAlias(p, n)) << p << "." << n;
      EXPECT_EQ(ExcelMacroType(p, n), 1) << p << "." << n;
    }
  }
}

TEST(ExcelVisibility, ClosingNamesAreFinalOnlyInTheirEngine) {
  // J.Archivos y J.Utilidades son las funciones; J.JC_Archivos y J.JC_Utilidades son los alias ocultos.
  for (const char* n : {"Archivos", "Utilidades", "Derivada", "Integral", "Raices", "Interpolacion", "Taylor"}) {
    EXPECT_FALSE(IsLegacyAlias("J", n)) << n;
    EXPECT_EQ(ExcelMacroType("J", n), 1) << n;
  }
  EXPECT_FALSE(IsLegacyAlias("R", "JM_Algebra"));
  EXPECT_FALSE(IsLegacyAlias("J", "MM_Algebra.C"));
  EXPECT_FALSE(IsLegacyAlias("P", "JC_Archivos"));
  EXPECT_EQ(ExcelMacroType("J", "JM_Calculo"), 0);
}
TEST(ExcelVisibility, LegacyAliasListIsPerEngine) {
  EXPECT_TRUE(IsLegacyAlias("P", "PM_Cholesky"));
  EXPECT_FALSE(IsLegacyAlias("R", "PM_Cholesky"));
  EXPECT_TRUE(IsLegacyAlias("P", "KMeans"));
  EXPECT_FALSE(IsLegacyAlias("R", "KMeans"));
  EXPECT_FALSE(IsLegacyAlias("J", "MR_Lineal"));
  EXPECT_FALSE(IsLegacyAlias("X", "MR_Lineal"));
  EXPECT_EQ(ExcelMacroType("P", "Cholesky"), 1);
}

TEST(ExcelVisibility, HiddenNamesAreNotLegacyAliases) {
  for (const char* p : {"R", "J", "P"}) {
    for (const char* n : {"GraficoInteractivo", "GR_GraficoInteractivo", "Regresion.Studio", "AD_prueba"}) {
      EXPECT_FALSE(IsLegacyAlias(p, n)) << p << "." << n;
    }
  }
}
TEST(ExcelVisibility, HidesPythonOnlyHelpers) {
  for (const char* n : {"render_plot", "check_package", "get_available_packages",
                        "quarto_render", "ai_chat"}) {
    EXPECT_TRUE(IsHiddenFromExcel("P", n)) << n;
    EXPECT_FALSE(IsHiddenFromExcel("R", n)) << n;
  }
}

TEST(ExcelVisibility, KeepsPreviousFilters) {
  EXPECT_TRUE(IsHiddenFromExcel("R", "foo_R4XCL_INT_bar"));
  EXPECT_TRUE(IsHiddenFromExcel("R", "BERT.graphics.device"));
  EXPECT_TRUE(IsHiddenFromExcel("R", "NEVEN.last.plot"));
  EXPECT_TRUE(IsHiddenFromExcel("R", "Extraer_outputs"));
  EXPECT_TRUE(IsHiddenFromExcel("R", "AD_plot_rolcor_estim_heatmap"));
  EXPECT_TRUE(IsHiddenFromExcel("R", ".neven_helper"));
  EXPECT_TRUE(IsHiddenFromExcel("J", "_neven_x"));
  EXPECT_TRUE(IsHiddenFromExcel("J", "_privada"));
  EXPECT_TRUE(IsHiddenFromExcel("R", ""));
}

TEST(ExcelVisibility, DoesNotHideNewNames) {
  for (const char* p : {"R", "J", "P"}) {
    for (const char* n : {"ACP", "KMedias", "RegresionLineal", "RegresionBinaria", "Regresion2SLS",
                          "PruebaRESET", "ARIMA", "Descomposicion", "Cholesky", "Instalar",
                          "Paquetes", "Verificar", "Grafico", "Mapa", "AnalizarTexto", "Dashboard",
                          "MR_Lineal", "AD_KMedias.C", "Studio", "Estudio"}) {
      EXPECT_FALSE(IsHiddenFromExcel(p, n)) << p << "." << n;
    }
  }
  EXPECT_FALSE(IsHiddenFromExcel("R", "quarto_algo"));
  EXPECT_FALSE(IsHiddenFromExcel("J", "ai_algo"));
}

TEST(ExcelVisibility, CaseCollisionRegistersUppercaseInitial) {
  std::vector<ExcelFunctionRef> v = {
      {"R", "instalar", ""}, {"R", "Instalar", ""}, {"R", "paquetes", ""}, {"R", "Paquetes", ""}};
  auto h = ComputeHiddenFlags(v);
  ASSERT_EQ(h.size(), v.size());
  EXPECT_TRUE(h[0]);
  EXPECT_FALSE(h[1]);
  EXPECT_TRUE(h[2]);
  EXPECT_FALSE(h[3]);
}

TEST(ExcelVisibility, CaseCollisionIndependentOfOrder) {
  std::vector<ExcelFunctionRef> v = {{"P", "Instalar", ""}, {"P", "instalar", ""}};
  auto h = ComputeHiddenFlags(v);
  EXPECT_FALSE(h[0]);
  EXPECT_TRUE(h[1]);
}

TEST(ExcelVisibility, CaseCollisionIsPerEngine) {
  std::vector<ExcelFunctionRef> v = {{"R", "instalar", ""}, {"J", "Instalar", ""}, {"P", "Instalar", ""}};
  auto h = ComputeHiddenFlags(v);
  EXPECT_FALSE(h[0]);
  EXPECT_FALSE(h[1]);
  EXPECT_FALSE(h[2]);
}

TEST(ExcelVisibility, CaseCollisionUsesDisplayedAlias) {
  std::vector<ExcelFunctionRef> v = {{"R", "f_interna", "verificar"}, {"R", "Verificar", ""}};
  auto h = ComputeHiddenFlags(v);
  EXPECT_TRUE(h[0]);
  EXPECT_FALSE(h[1]);
}

TEST(ExcelVisibility, HiddenEntriesDoNotCauseCollisions) {
  // La oculta no compite: la visible en minuscula se conserva.
  std::vector<ExcelFunctionRef> v = {{"P", "quarto_x", ""}, {"P", "Quarto_x", ""}};
  auto h = ComputeHiddenFlags(v);
  EXPECT_TRUE(h[0]);
  EXPECT_FALSE(h[1]);
}

TEST(ExcelVisibility, NoCollisionWhenNamesDiffer) {
  std::vector<ExcelFunctionRef> v = {{"R", "MR_Lineal", ""}, {"R", "RegresionLineal", ""}, {"R", "ACP", ""}};
  auto h = ComputeHiddenFlags(v);
  for (bool b : h) EXPECT_FALSE(b);
}