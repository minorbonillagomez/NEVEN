#pragma once
#include "variable.pb.h"

struct _object;
typedef struct _object PyObject;

/**
 * @brief Convert a Python object to a Protobuf Variable.
 *
 * Scalars map to nil/boolean/integer/real/str. A non-empty list/tuple whose
 * items are all scalars becomes an n x 1 column. A non-empty list/tuple whose
 * items are all list/tuple of scalars becomes a rows x cols matrix stored
 * column-major (same as ControlR/ControlJulia and VariableToXLOPER). Rows
 * shorter than the longest row are padded with nil (empty cells). Other
 * lists keep the n x 1 column of recursively converted items. dict becomes
 * [key, value] rows. Objects exposing a callable tolist() (numpy.ndarray,
 * numpy scalars, pandas.Series) are converted through the result of tolist().
 */
void PyObjectToVariable(RJ2XCLBuffers::Variable* variable, PyObject* obj);
