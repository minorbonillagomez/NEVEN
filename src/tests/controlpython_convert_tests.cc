/**
 * Copyright (c) 2026 NEVEN Project
 *
 * Unit tests for PyObjectToVariable (ControlPython/src/python_convert.cc).
 * Embeds CPython and checks the protobuf Variable produced for Python results.
 * Matrices are column-major: data[c * rows + r], as read by VariableToXLOPER.
 */
#include <gtest/gtest.h>
#include <Python.h>
#include "python_compat.h"
#include "python_convert.h"
#include <cstdlib>
#include <string>

using RJ2XCLBuffers::Variable;

class ControlPythonConvertTest : public ::testing::Test {
protected:
  static void SetUpTestSuite() {
    _putenv_s("PYTHONHOME", NEVEN_TEST_PYTHON_HOME);
    if (!Py_IsInitialized()) Py_Initialize();
  }

  // Evaluate a Python expression/statements defining `_r`, convert it.
  static Variable Convert(const std::string& code) {
    EXPECT_EQ(0, neven_PyRun_SimpleString(code.c_str())) << code;
    PyObject* main_dict = PyModule_GetDict(PyImport_AddModule("__main__"));
    PyObject* r = PyDict_GetItemString(main_dict, "_r");  // borrowed
    Variable v;
    PyObjectToVariable(&v, r);
    return v;
  }
};

TEST_F(ControlPythonConvertTest, ListOfLists3x3IsMatrixColumnMajor) {
  Variable v = Convert("_r = [[2.0, 0.0, 0.0], [6.0, 1.0, 0.0], [-8.0, 5.0, 3.0]]");
  ASSERT_EQ(Variable::kArr, v.value_case());
  const auto& a = v.arr();
  EXPECT_EQ(3, a.rows());
  EXPECT_EQ(3, a.cols());
  ASSERT_EQ(9, a.data_size());
  const double expected_rows[3][3] = { {2, 0, 0}, {6, 1, 0}, {-8, 5, 3} };
  for (int r = 0; r < 3; r++)
    for (int c = 0; c < 3; c++) {
      ASSERT_EQ(Variable::kReal, a.data(c * 3 + r).value_case());
      EXPECT_DOUBLE_EQ(expected_rows[r][c], a.data(c * 3 + r).real());
    }
}

TEST_F(ControlPythonConvertTest, NonSquareMatrixKeepsRowsAndCols) {
  Variable v = Convert("_r = [[1, 2, 3], [4, 5, 6]]");
  const auto& a = v.arr();
  EXPECT_EQ(2, a.rows());
  EXPECT_EQ(3, a.cols());
  ASSERT_EQ(6, a.data_size());
  EXPECT_EQ(1, a.data(0).integer());
  EXPECT_EQ(4, a.data(1).integer());
  EXPECT_EQ(2, a.data(2).integer());
  EXPECT_EQ(6, a.data(5).integer());
}

TEST_F(ControlPythonConvertTest, FlatListStaysColumn) {
  Variable v = Convert("_r = [1.5, 2.5, 3.5]");
  const auto& a = v.arr();
  EXPECT_EQ(3, a.rows());
  EXPECT_EQ(1, a.cols());
  ASSERT_EQ(3, a.data_size());
  EXPECT_DOUBLE_EQ(2.5, a.data(1).real());
}

TEST_F(ControlPythonConvertTest, NestedTupleIsMatrix) {
  Variable v = Convert("_r = ((1, 2), (3, 4))");
  const auto& a = v.arr();
  EXPECT_EQ(2, a.rows());
  EXPECT_EQ(2, a.cols());
  ASSERT_EQ(4, a.data_size());
  EXPECT_EQ(1, a.data(0).integer());
  EXPECT_EQ(3, a.data(1).integer());
  EXPECT_EQ(2, a.data(2).integer());
  EXPECT_EQ(4, a.data(3).integer());
}

TEST_F(ControlPythonConvertTest, RaggedRowsArePaddedWithNil) {
  Variable v = Convert("_r = [[1, 2, 3], [4], [5, 6]]");
  const auto& a = v.arr();
  EXPECT_EQ(3, a.rows());
  EXPECT_EQ(3, a.cols());
  ASSERT_EQ(9, a.data_size());
  EXPECT_EQ(1, a.data(0).integer());
  EXPECT_EQ(4, a.data(1).integer());
  EXPECT_EQ(5, a.data(2).integer());
  EXPECT_EQ(2, a.data(3).integer());
  EXPECT_EQ(Variable::kNil, a.data(4).value_case());
  EXPECT_EQ(6, a.data(5).integer());
  EXPECT_EQ(3, a.data(6).integer());
  EXPECT_EQ(Variable::kNil, a.data(7).value_case());
  EXPECT_EQ(Variable::kNil, a.data(8).value_case());
}

TEST_F(ControlPythonConvertTest, EmptyListIsEmptyArray) {
  Variable v = Convert("_r = []");
  ASSERT_EQ(Variable::kArr, v.value_case());
  EXPECT_EQ(0, v.arr().rows());
  EXPECT_EQ(1, v.arr().cols());
  EXPECT_EQ(0, v.arr().data_size());
}

TEST_F(ControlPythonConvertTest, ListOfDictsKeepsColumnOfArrays) {
  Variable v = Convert("_r = [{'a': 1}, {'b': 2}]");
  const auto& a = v.arr();
  EXPECT_EQ(2, a.rows());
  EXPECT_EQ(1, a.cols());
  ASSERT_EQ(2, a.data_size());
  EXPECT_EQ(Variable::kArr, a.data(0).value_case());
}

TEST_F(ControlPythonConvertTest, MixedListAndScalarKeepsColumn) {
  Variable v = Convert("_r = [[1, 2], 3]");
  EXPECT_EQ(2, v.arr().rows());
  EXPECT_EQ(1, v.arr().cols());
}

TEST_F(ControlPythonConvertTest, DictStaysKeyValueRows) {
  Variable v = Convert("_r = {'x': 1, 'y': 2}");
  EXPECT_EQ(2, v.arr().rows());
  EXPECT_EQ(2, v.arr().cols());
  ASSERT_EQ(4, v.arr().data_size());
  EXPECT_EQ("x", v.arr().data(0).str());
  EXPECT_EQ(1, v.arr().data(1).integer());
}

TEST_F(ControlPythonConvertTest, ObjectWithToListIsConverted) {
  Variable v = Convert(
    "class _Arr:\n"
    "    def tolist(self): return [[1.0, 2.0], [3.0, 4.0]]\n"
    "_r = _Arr()\n");
  const auto& a = v.arr();
  EXPECT_EQ(2, a.rows());
  EXPECT_EQ(2, a.cols());
  ASSERT_EQ(4, a.data_size());
  EXPECT_DOUBLE_EQ(3.0, a.data(1).real());
  EXPECT_DOUBLE_EQ(2.0, a.data(2).real());
}

TEST_F(ControlPythonConvertTest, ObjectWithToNumpyIsConverted) {
  Variable v = Convert(
    "class _Inner:\n"
    "    def tolist(self): return [[1, 2], [3, 4]]\n"
    "class _Df:\n"
    "    def to_numpy(self): return _Inner()\n"
    "_r = _Df()\n");
  EXPECT_EQ(2, v.arr().rows());
  EXPECT_EQ(2, v.arr().cols());
  EXPECT_EQ(3, v.arr().data(1).integer());
}

TEST_F(ControlPythonConvertTest, SelfReferentialToListDoesNotRecurseForever) {
  Variable v = Convert(
    "class _Loop:\n"
    "    def tolist(self): return self\n"
    "_r = _Loop()\n");
  EXPECT_EQ(Variable::kStr, v.value_case());
}