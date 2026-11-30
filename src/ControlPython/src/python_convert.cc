/**
* Copyright (c) 2026 RJ2XCL Project
*
* Python object to protobuf Variable conversion (separated from python_interface.cc so it can be unit tested).
*/
#include "python_convert.h"
#include <Python.h>
#include "python_compat.h"
#include <vector>

/**
 * @brief Convert a Python object to a Protobuf Variable.
 */
static void ConvertImpl(RJ2XCLBuffers::Variable* variable, PyObject* obj, int hops);

static bool IsScalar(PyObject* o) {
  return o == Py_None || PyBool_Check(o) || PyLong_Check(o) || PyFloat_Check(o) || PyUnicode_Check(o);
}

/**
 * @brief Try to convert a non-empty list/tuple of list/tuple rows of scalars
 *        into a rows x cols matrix (column-major). Short rows are padded with
 *        nil. Returns false (and leaves `variable` untouched) otherwise.
 */
static bool TryConvertMatrix(RJ2XCLBuffers::Variable* variable, PyObject* obj) {
  if (!PyList_Check(obj) && !PyTuple_Check(obj)) return false;
  Py_ssize_t nrows = PySequence_Size(obj);
  if (nrows <= 0) { PyErr_Clear(); return false; }
  std::vector<PyObject*> rows;  // owned references
  Py_ssize_t ncols = 0;
  bool ok = true;
  for (Py_ssize_t r = 0; r < nrows && ok; r++) {
    PyObject* row = PySequence_GetItem(obj, r);
    if (!row) { PyErr_Clear(); ok = false; break; }
    rows.push_back(row);
    if (!PyList_Check(row) && !PyTuple_Check(row)) { ok = false; break; }
    Py_ssize_t w = PySequence_Size(row);
    if (w <= 0) { PyErr_Clear(); ok = false; break; }
    for (Py_ssize_t c = 0; c < w && ok; c++) {
      PyObject* e = PySequence_GetItem(row, c);
      if (!e) { PyErr_Clear(); ok = false; break; }
      ok = IsScalar(e);
      Py_DECREF(e);
    }
    if (w > ncols) ncols = w;
  }
  if (ok) {
    auto arr = variable->mutable_arr();
    arr->set_rows((int)nrows);
    arr->set_cols((int)ncols);
    // column-major, same order VariableToXLOPER / ControlR / ControlJulia use
    for (Py_ssize_t c = 0; c < ncols; c++) {
      for (Py_ssize_t r = 0; r < nrows; r++) {
        PyObject* row = rows[(size_t)r];
        if (c < PySequence_Size(row)) {
          PyObject* e = PySequence_GetItem(row, c);
          ConvertImpl(arr->add_data(), e, 0);
          Py_XDECREF(e);
        }
        else {
          arr->add_data()->set_nil(true);
        }
      }
    }
  }
  for (PyObject* row : rows) Py_DECREF(row);
  return ok;
}

void PyObjectToVariable(RJ2XCLBuffers::Variable* variable, PyObject* obj) {
  ConvertImpl(variable, obj, 0);
}

static void ConvertImpl(RJ2XCLBuffers::Variable* variable, PyObject* obj, int hops) {
  if (obj == Py_None || obj == nullptr) {
    variable->set_nil(true);
    return;
  }

  if (PyBool_Check(obj)) {
    variable->set_boolean(obj == Py_True);
    return;
  }

  if (PyLong_Check(obj)) {
    long long val = PyLong_AsLongLong(obj);
    if (val == -1 && PyErr_Occurred()) {
      PyErr_Clear();
      // Overflow — try as float
      double dval = PyLong_AsDouble(obj);
      variable->set_real(dval);
    }
    else {
      variable->set_integer(val);
    }
    return;
  }

  if (PyFloat_Check(obj)) {
    variable->set_real(PyFloat_AsDouble(obj));
    return;
  }

  if (PyUnicode_Check(obj)) {
    Py_ssize_t size;
    const char* str = PyUnicode_AsUTF8AndSize(obj, &size);
    if (str) {
      variable->set_str(std::string(str, size));
    }
    else {
      PyErr_Clear();
      variable->set_str("");
    }
    return;
  }

  if (PyList_Check(obj) || PyTuple_Check(obj)) {
    if (TryConvertMatrix(variable, obj)) return;
    Py_ssize_t len = PySequence_Size(obj);
    auto arr = variable->mutable_arr();
    arr->set_rows((int)len);
    arr->set_cols(1);
    for (Py_ssize_t i = 0; i < len; i++) {
      PyObject* item = PySequence_GetItem(obj, i);
      ConvertImpl(arr->add_data(), item, 0);
      Py_XDECREF(item);
    }
    return;
  }

  if (PyDict_Check(obj)) {
    // Convert dict to a list of [key, value] pairs
    PyObject* items = PyDict_Items(obj);
    Py_ssize_t len = PyList_Size(items);
    auto arr = variable->mutable_arr();
    arr->set_rows((int)len);
    arr->set_cols(2);
    for (Py_ssize_t i = 0; i < len; i++) {
      PyObject* pair = PyList_GetItem(items, i);
      PyObject* key = PyTuple_GetItem(pair, 0);
      PyObject* val = PyTuple_GetItem(pair, 1);
      ConvertImpl(arr->add_data(), key, 0);
      ConvertImpl(arr->add_data(), val, 0);
    }
    Py_DECREF(items);
    return;
  }

  // Objects exposing tolist() (numpy.ndarray, numpy scalars, pandas.Series) or
  // to_numpy() (pandas.DataFrame) are converted through that result. No numpy
  // import is needed here. Column/row headers of a DataFrame are not carried.
  if (hops < 2) {
    static const char* const kConverters[] = { "tolist", "to_numpy" };
    for (const char* name : kConverters) {
      PyObject* fn = PyObject_GetAttrString(obj, name);
      if (!fn) { PyErr_Clear(); continue; }
      PyObject* res = PyCallable_Check(fn) ? PyObject_CallObject(fn, nullptr) : nullptr;
      Py_DECREF(fn);
      if (!res) { PyErr_Clear(); continue; }
      ConvertImpl(variable, res, hops + 1);
      Py_DECREF(res);
      return;
    }
  }
  // Fallback: convert to string representation
  PyObject* repr = PyObject_Repr(obj);
  if (repr) {
    Py_ssize_t size;
    const char* str = PyUnicode_AsUTF8AndSize(repr, &size);
    if (str) variable->set_str(std::string(str, size));
    Py_DECREF(repr);
  }
  else {
    PyErr_Clear();
    variable->set_str("<unconvertible>");
  }
}

