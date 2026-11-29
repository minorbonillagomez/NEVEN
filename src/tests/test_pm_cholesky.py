"""Tests de PM_Cholesky (libreria/PYTHON/neven_linalg_functions.py)."""
import importlib.util
import pathlib

import pytest

_PATH = pathlib.Path(__file__).resolve().parent.parent / "libreria" / "PYTHON" / "neven_linalg_functions.py"
_spec = importlib.util.spec_from_file_location("neven_linalg_functions", _PATH)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
PM_Cholesky = _mod.PM_Cholesky

A = [[4, 12, -16], [12, 37, -43], [-16, -43, 98]]
L0 = [[2, 0, 0], [6, 1, 0], [-8, 5, 3]]


def _close(x, y, tol=1e-12):
    return all(abs(a - b) <= tol for fx, fy in zip(x, y) for a, b in zip(fx, fy))


def test_reference_matrix():
    assert _close(PM_Cholesky(A, 1), L0)
    assert _close(PM_Cholesky(A, 2), [list(c) for c in zip(*L0)])
    assert _close(PM_Cholesky(A, 3), A)
    assert PM_Cholesky(A, 4) < 1e-12


def test_default_output_is_l():
    assert _close(PM_Cholesky(A), L0)


def test_matches_numpy():
    np = pytest.importorskip("numpy")
    rng = np.random.default_rng(0)
    m = rng.standard_normal((5, 5))
    a = m @ m.T + 5 * np.eye(5)
    got = PM_Cholesky(a.tolist(), 1)
    assert np.allclose(np.array(got), np.linalg.cholesky(a), atol=1e-10)


@pytest.mark.parametrize("bad", [
    [[1, 2], [3, 4]],
    [[1, 2], [2, 1]],
    [[1, 2, 3], [4, 5, 6]],
    [[4, None], [None, 4]],
    [],
])
def test_errors(bad):
    assert str(PM_Cholesky(bad, 1)).startswith("Error")


def test_help_and_invalid_output():
    assert len(PM_Cholesky(A, 0)) == 4
    assert PM_Cholesky(A, 7).startswith("Error")