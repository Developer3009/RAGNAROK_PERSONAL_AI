"""
ragnarok/workflow/engine.py
───────────────────────────
Cycle-checked DAG WorkflowGraph & parallel WorkflowEngine with safe AST-only
condition expression evaluation (zero `eval()`). Adapted from OpenUltron's
workflow/graph.py & workflow/engine.py.
"""

from __future__ import annotations

import ast
import operator
from collections import deque
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout
from dataclasses import dataclass, field
from typing import Any, Callable, Literal

NodeType = Literal["agent", "tool", "condition", "transform"]


class CycleError(ValueError):
    """Raised when a workflow DAG contains a dependency cycle."""


_SAFE_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.In: lambda a, b: a in b,
    ast.NotIn: lambda a, b: a not in b,
}
_SAFE_UNARY_OPS = {
    ast.Not: operator.not_,
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def safe_eval_expr(expr: str, variables: dict[str, Any] | None = None) -> Any:
    """Safely evaluate simple boolean/comparison/arithmetic expressions via AST allowlist."""
    env = dict(variables or {})
    tree = ast.parse(expr, mode="eval")

    def _eval(node: ast.AST) -> Any:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in env:
                return env[node.id]
            raise ValueError(f"Unknown variable '{node.id}' in workflow expression.")
        if isinstance(node, ast.BoolOp):
            if isinstance(node.op, ast.And):
                return all(_eval(v) for v in node.values)
            if isinstance(node.op, ast.Or):
                return any(_eval(v) for v in node.values)
            raise ValueError(f"Unsupported boolean op: {type(node.op).__name__}")
        if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_UNARY_OPS:
            return _SAFE_UNARY_OPS[type(node.op)](_eval(node.operand))
        if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_BIN_OPS:
            return _SAFE_BIN_OPS[type(node.op)](_eval(node.left), _eval(node.right))
        if isinstance(node, ast.Compare):
            left = _eval(node.left)
            for op, comp in zip(node.ops, node.comparators):
                fn = _SAFE_BIN_OPS.get(type(op))
                if fn is None:
                    raise ValueError(f"Unsupported comparison op: {type(op).__name__}")
                right = _eval(comp)
                if not fn(left, right):
                    return False
                left = right
            return True
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
            obj = _eval(node.value)
            key = _eval(node.slice)
            return obj[key]
        if isinstance(node, (ast.List, ast.Tuple)):
            return [_eval(elt) for elt in node.elts]
        raise ValueError(f"Disallowed AST node in workflow expression: {type(node).__name__}")

    return _eval(tree)


@dataclass
class WorkflowNode:
    node_id: str
    node_type: NodeType = "transform"
    depends_on: list[str] = field(default_factory=list)
    config: dict[str, Any] = field(default_factory=dict)


class WorkflowGraph:
    """DAG with cycle detection and parallel execution stage partitioning."""

    def __init__(self, nodes: list[WorkflowNode] | None = None) -> None:
        self.nodes: dict[str, WorkflowNode] = {}
        for n in nodes or []:
            self.add_node(n)

    def add_node(self, node: WorkflowNode) -> None:
        self.nodes[node.node_id] = node

    def execution_stages(self) -> list[list[str]]:
        """
        Return Kahn-sorted parallel execution stages.
        Raises CycleError if the graph contains any cycle or unknown dependency.
        """
        in_degree: dict[str, int] = {nid: 0 for nid in self.nodes}
        children: dict[str, list[str]] = {nid: [] for nid in self.nodes}

        for nid, node in self.nodes.items():
            for dep in node.depends_on:
                if dep not in self.nodes:
                    raise ValueError(f"Node '{nid}' depends on unknown node '{dep}'.")
                children[dep].append(nid)
                in_degree[nid] += 1

        queue: deque[str] = deque(sorted(nid for nid, deg in in_degree.items() if deg == 0))
        stages: list[list[str]] = []
        visited = 0

        while queue:
            stage = list(queue)
            queue.clear()
            stages.append(stage)
            visited += len(stage)
            next_ready: list[str] = []
            for nid in stage:
                for child in children[nid]:
                    in_degree[child] -= 1
                    if in_degree[child] == 0:
                        next_ready.append(child)
            queue.extend(sorted(next_ready))

        if visited != len(self.nodes):
            remaining = sorted(nid for nid, deg in in_degree.items() if deg > 0)
            raise CycleError(f"Workflow DAG contains a cycle involving: {remaining}")
        return stages


class WorkflowEngine:
    """Executes a WorkflowGraph stage-by-stage with bounded thread parallelism."""

    def __init__(self, max_workers: int = 4, node_timeout_sec: float = 30.0) -> None:
        self.max_workers = max(1, max_workers)
        self.node_timeout_sec = node_timeout_sec

    def execute(
        self,
        graph: WorkflowGraph,
        handlers: dict[str, Callable[[WorkflowNode, dict[str, Any]], Any]],
        initial_context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        stages = graph.execution_stages()
        results: dict[str, Any] = {}
        context = dict(initial_context or {})

        for stage in stages:
            if len(stage) == 1:
                nid = stage[0]
                node = graph.nodes[nid]
                results[nid] = self._run_node(node, handlers, results, context)
            else:
                with ThreadPoolExecutor(max_workers=min(self.max_workers, len(stage))) as pool:
                    futures = {
                        nid: pool.submit(self._run_node, graph.nodes[nid], handlers, dict(results), dict(context))
                        for nid in stage
                    }
                    for nid, fut in futures.items():
                        try:
                            results[nid] = fut.result(timeout=self.node_timeout_sec)
                        except FuturesTimeout as exc:
                            raise TimeoutError(f"Workflow node '{nid}' timed out after {self.node_timeout_sec}s.") from exc
        return results

    @staticmethod
    def _run_node(
        node: WorkflowNode,
        handlers: dict[str, Callable[[WorkflowNode, dict[str, Any]], Any]],
        results: dict[str, Any],
        context: dict[str, Any],
    ) -> Any:
        if node.node_type == "condition":
            expr = str(node.config.get("expr", "True"))
            return bool(safe_eval_expr(expr, {**context, "results": results}))
        fn = handlers.get(node.node_id) or handlers.get(node.node_type)
        if fn is None:
            raise KeyError(f"No handler registered for node '{node.node_id}' (type={node.node_type}).")
        return fn(node, {**context, "results": results})
