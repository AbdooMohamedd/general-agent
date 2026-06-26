from agent.tools.calculator import _evaluate


def test_basic_arithmetic():
    assert _evaluate("2 + 2") == "4"


def test_power_and_precedence():
    assert _evaluate("2**10 + 7") == "1031"


def test_float_result():
    assert _evaluate("10 / 4") == "2.5"


def test_symbolic_solve():
    # sympy returns a list of roots
    assert _evaluate("solve(x**2 - 4, x)") in ("[-2, 2]", "[2, -2]")


def test_symbolic_derivative():
    assert _evaluate("diff(x**2, x)") == "2*x"


def test_empty_expression():
    assert _evaluate("") == "Error: empty expression."


def test_garbage_expression_is_handled():
    assert _evaluate("this is not math").startswith("Error")
