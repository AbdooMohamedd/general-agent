"""Calculator tool — reliable math without the LLM doing arithmetic in its head.

Numeric expressions take a fast, safe path through ``numexpr``; anything
symbolic (algebra, calculus, exact fractions) falls back to ``sympy``. Neither
path uses Python ``eval``, so arbitrary code cannot run here.
"""

from __future__ import annotations

from langchain_core.tools import tool

from agent.config import Settings

from .registry import register_tool


def _evaluate(expression: str) -> str:
    expr = expression.strip()
    if not expr:
        return "Error: empty expression."

    # Fast numeric path (numexpr only understands math operators/functions).
    try:
        import numexpr

        value = numexpr.evaluate(expr)
        # Reject boolean results (e.g. numexpr coerces non-math text to True);
        # let the symbolic path decide instead.
        if value.dtype.kind != "b":
            return str(value.item() if value.shape == () else value)
    except Exception:
        pass

    # Symbolic path for algebra / calculus / exact results.
    try:
        from sympy import N, sympify
        from sympy.logic.boolalg import BooleanAtom

        parsed = sympify(expr)  # safe parser, not eval()

        # Reject non-math input that sympify coerces to a boolean
        # (e.g. "this is not math" -> True).
        if isinstance(parsed, (bool, BooleanAtom)):
            return f"Error: {expression!r} is not a numeric or symbolic expression."

        # solve()/roots() etc. return Python lists/tuples.
        if isinstance(parsed, (list, tuple)):
            return str(parsed)

        if getattr(parsed, "free_symbols", None):
            return str(parsed)  # keep symbols exact (e.g. derivatives)
        return str(N(parsed))  # numeric value
    except Exception as exc:
        return f"Error: could not evaluate {expression!r}: {exc}"


@register_tool
def make_calculator_tool(settings: Settings):
    """Factory for the calculator tool."""

    @tool
    def calculate(expression: str) -> str:
        """Evaluate a mathematical expression and return the result.

        Handles arithmetic ("2**10 + 7"), and symbolic math via SymPy syntax
        ("integrate(x**2, x)", "solve(x**2 - 4, x)", "diff(sin(x), x)").
        Prefer this over computing values yourself.
        """
        return _evaluate(expression)

    return calculate
