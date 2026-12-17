"""Safe evaluation of the formulas a learner writes in a model exercise.

A formula is arithmetic over named cells: numbers, names, + - * / ** %, unary
minus, parentheses and a few functions. It is parsed with `ast` and walked by
hand, so nothing else (attribute access, calls to anything else, comprehensions,
strings) can run.
"""
from __future__ import annotations

import ast
import math
import operator

MAX_LENGTH = 300
_BIN = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Mod: operator.mod, ast.Pow: operator.pow,
}
_FUNCS = {"min": min, "max": max, "abs": abs, "round": round, "sqrt": math.sqrt}


class FormulaError(Exception):
    """The formula is invalid; the message is safe to show to the learner."""


def evaluate(formula: str, names: dict[str, float]) -> float:
    text = formula.strip().lstrip("=").strip()
    if not text:
        raise FormulaError("empty formula")
    if len(text) > MAX_LENGTH:
        raise FormulaError("formula is too long")
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError:
        raise FormulaError("not a valid formula") from None
    value = _eval(tree.body, names)
    if isinstance(value, complex) or not math.isfinite(value):
        raise FormulaError("result is not a finite number")
    return float(value)


def _eval(node: ast.AST, names: dict[str, float]):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.Name):
        if node.id not in names:
            raise FormulaError(f"unknown name '{node.id}'")
        return names[node.id]
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        v = _eval(node.operand, names)
        return -v if isinstance(node.op, ast.USub) else v
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN:
        left, right = _eval(node.left, names), _eval(node.right, names)
        if isinstance(node.op, ast.Pow) and (abs(right) > 64 or abs(left) > 1e12):
            raise FormulaError("exponent is too large")
        try:
            return _BIN[type(node.op)](left, right)
        except ZeroDivisionError:
            raise FormulaError("division by zero") from None
        except (OverflowError, ValueError):
            raise FormulaError("result is out of range") from None
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id in _FUNCS and not node.keywords):
        args = [_eval(a, names) for a in node.args]
        try:
            return _FUNCS[node.func.id](*args)
        except (TypeError, ValueError):
            raise FormulaError(f"bad arguments for {node.func.id}()") from None
    raise FormulaError("only numbers, cell names, + - * / ** % and min/max/abs/round/sqrt are allowed")


def grade_model(model, formulas: dict[str, str]) -> dict:
    """Grade every cell on the visible inputs plus the hidden cases.

    Each cell is checked in isolation: the other cells it refers to take their
    reference values, so one wrong formula does not cascade.
    """
    visible = {i["name"]: float(i["value"]) for i in model.inputs}
    cases = [visible] + [{**visible, **{k: float(v) for k, v in c.items()}} for c in model.cases]

    references = []
    for inputs in cases:
        env = dict(inputs)
        for cell in model.cells:
            env[cell.name] = evaluate(cell.solution, env)
        references.append(env)

    results = []
    for cell in model.cells:
        formula = (formulas.get(cell.name) or "").strip()
        entry = {"name": cell.name, "correct": False, "value": None, "error": None}
        if not formula:
            entry["error"] = "empty"
            results.append(entry)
            continue
        try:
            ok = True
            for i, ref in enumerate(references):
                env = {k: v for k, v in ref.items() if k != cell.name}
                got = evaluate(formula, env)
                if i == 0:
                    entry["value"] = got
                if not math.isclose(got, ref[cell.name], rel_tol=1e-6, abs_tol=1e-6):
                    ok = False
                    if i > 0 and entry["error"] is None:
                        entry["error"] = "right for these inputs, wrong when the inputs change"
            entry["correct"] = ok
        except FormulaError as e:
            entry["error"] = str(e)
        results.append(entry)
    return {
        "cells": results,
        "correct": sum(r["correct"] for r in results),
        "total": len(results),
        "passed": all(r["correct"] for r in results),
    }
