// Tests de la regla de nombres de fila hacia Excel: la numeracion por defecto no se emite.
// Estado rojo previo al fix: r_rownames.h no existia (no compila).
#include <gtest/gtest.h>
#include <string>
#include <vector>
#include "r_rownames.h"
using rownames::IsDefaultRowNames;
using Names = std::vector<std::string>;

TEST(RowNamesTest, ConsecutiveNumberingIsDefault) {
  EXPECT_TRUE(IsDefaultRowNames(Names{"1", "2", "3"}));
}
TEST(RowNamesTest, SingleRowNumberingIsDefault) {
  EXPECT_TRUE(IsDefaultRowNames(Names{"1"}));
}
TEST(RowNamesTest, ZeroRowsIsNotEmitted) {
  EXPECT_FALSE(IsDefaultRowNames(Names{}));
}
TEST(RowNamesTest, GapsFromDroppedRowsAreDefault) {
  EXPECT_TRUE(IsDefaultRowNames(Names{"1", "2", "4", "5"}));
}
TEST(RowNamesTest, MeaningfulNamesAreKept) {
  EXPECT_FALSE(IsDefaultRowNames(Names{"a", "b", "c"}));
  EXPECT_FALSE(IsDefaultRowNames(Names{"(Intercept)", "x1"}));
  EXPECT_FALSE(IsDefaultRowNames(Names{"Variabilidad TOTAL"}));
}
TEST(RowNamesTest, MixedNumericAndTextAreKept) {
  EXPECT_FALSE(IsDefaultRowNames(Names{"1", "2", "total"}));
}
TEST(RowNamesTest, UnorderedRepeatedZeroOrNegativeAreKept) {
  EXPECT_FALSE(IsDefaultRowNames(Names{"2", "1", "3"}));
  EXPECT_FALSE(IsDefaultRowNames(Names{"1", "1", "2"}));
  EXPECT_FALSE(IsDefaultRowNames(Names{"0", "1", "2"}));
  EXPECT_FALSE(IsDefaultRowNames(Names{"-1", "1"}));
  EXPECT_FALSE(IsDefaultRowNames(Names{"01", "02"}));
  EXPECT_FALSE(IsDefaultRowNames(Names{"1.5", "2.5"}));
  EXPECT_FALSE(IsDefaultRowNames(Names{"1", ""}));
}