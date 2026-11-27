"""Safe calculator tool — restricted AST-based arithmetic, NO eval()."""
from __future__ import annotations

import ast
import math
import operator
from typing import Any

from forgeai.tools.registry import ToolSchema

CALCULATOR_SCHEMA = ToolSchema(
    tool_id="calculator",
    name="Calculator",
    description="Safe arithmetic calculator. Supports +, -, *, /, **, %, parentheses, and basic math functions.",
    category="computation",
    input_schema={"type": "object", "properties": {"expression": {"type": "string"}}, "required": ["expression"]},
    output_schema={"type": "object", "properties": {"result": {"type": "number"}, "expression": {"type": "string"}}},
    capabilities=["math", "arithmetic", "calculate", "computation", "formula", "numeric"],
    risk_level="low",
)

SAFE_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}

SAFE_FUNCTIONS = {
    "abs": abs, "round": round, "min": min, "max": max,
    "sqrt": math.sqrt, "ceil": math.ceil, "floor": math.floor,
    "log": math.log, "log10": math.log10,
    "sin": math.sin, "cos": math.cos, "tan": math.tan,
    "pi": math.pi, "e": math.e,
}


class SafeEvaluator(ast.NodeVisitor):
    """AST-based safe math expression evaluator — no eval() ever."""

    def visit_Expression(self, node):
        return self.visit(node.body)

    def visit_Constant(self, node):
        if isinstance(node.value, bool):
            raise ValueError(f"Unsupported boolean constant: {node.value}")
        if isinstance(node.value, int):
            return node.value
        if isinstance(node.value, float):
            return node.value
        raise ValueError(f"Unsupported constant: {node.value}")

    def visit_Num(self, node):
        return float(node.n)

    def visit_BinOp(self, node):
        op_type = type(node.op)
        if op_type not in SAFE_OPS:
            raise ValueError(f"Unsupported operator: {op_type.__name__}")
        left = self.visit(node.left)
        right = self.visit(node.right)
        if op_type == ast.Pow and abs(right) > 100:
            raise ValueError(f"Exponent too large: {right}")
        return SAFE_OPS[op_type](left, right)

    def visit_UnaryOp(self, node):
        op_type = type(node.op)
        if op_type not in SAFE_OPS:
            raise ValueError(f"Unsupported unary operator: {op_type.__name__}")
        return SAFE_OPS[op_type](self.visit(node.operand))

    def visit_Call(self, node):
        if isinstance(node.func, ast.Name) and node.func.id in SAFE_FUNCTIONS:
            func = SAFE_FUNCTIONS[node.func.id]
            if callable(func):
                args = [self.visit(a) for a in node.args]
                return float(func(*args))
            return float(func)
        raise ValueError(f"Unknown function: {getattr(node.func, 'id', '?')}")

    def visit_Name(self, node):
        if node.id in SAFE_FUNCTIONS and not callable(SAFE_FUNCTIONS[node.id]):
            return float(SAFE_FUNCTIONS[node.id])
        raise ValueError(f"Unknown variable: {node.id}")

    def generic_visit(self, node):
        raise ValueError(f"Unsupported expression element: {type(node).__name__}")


def safe_calculate(expression: str) -> float:
    """Safely evaluate a math expression using AST parsing. NEVER uses eval()."""
    if not expression or len(expression) > 1000:
        raise ValueError("Expression empty or too long (max 1000 chars)")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as e:
        raise ValueError(f"Invalid expression: {e}")
    result = SafeEvaluator().visit(tree)
    if not isinstance(result, (int, float)):
        raise ValueError(f"Non-numeric result: {type(result)}")
    if math.isnan(result) or math.isinf(result):
        raise ValueError("Result is NaN or infinity")
    return result


def calculator_tool(expression: str) -> dict[str, Any]:
    """Execute the calculator tool."""
    return {"result": safe_calculate(expression), "expression": expression}

