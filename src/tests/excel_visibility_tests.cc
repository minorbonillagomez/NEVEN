// Tests de las reglas de visibilidad de funciones en Excel (excel_visibility.h, FEAT-005).
#include <gtest/gtest.h>
#include <string>
#include <vector>
#include "excel_visibility.h"

using rj2xcl::ComputeHiddenFlags;
using rj2xcl::ExcelFunctionRef;
using rj2xcl::IsHiddenFromExcel;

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
  EXPECT_TRUE(IsHiddenFromExcel("J", "JML_Clasificacion"));
  EXPECT_TRUE(IsHiddenFromExcel("J", "Clasificacion"));
  EXPECT_FALSE(IsHiddenFromExcel("J", "KNN"));
  EXPECT_FALSE(IsHiddenFromExcel("R", "Grafico"));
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