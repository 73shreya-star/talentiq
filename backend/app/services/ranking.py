"""Step 7: explainable ranking and comparison. Used by HR only. Candidates never see rankings."""

COMPONENT_ORDER = ["required", "preferred", "experience", "projects", "ats"]


def _contribution_map(result: dict) -> dict:
    return {component["key"]: component["contribution"] for component in result["components"]}


def rank_results(results: list[dict]) -> list[dict]:
    """Highest score first. Equal scores are ordered by name, so the order never changes between runs."""
    ordered = sorted(results, key=lambda r: (-r["overall_score"], (r.get("candidate_name") or "").lower()))
    for position, result in enumerate(ordered, start=1):
        result["rank"] = position
    for position, result in enumerate(ordered):
        result["ranking_reason"] = _reason(ordered, position)
    return ordered


def _reason(ordered: list[dict], position: int) -> str:
    current = ordered[position]
    if position == len(ordered) - 1:
        if len(ordered) == 1:
            return "Only candidate screened for this job."
        return "Lowest score among the candidates screened for this job."
    below = ordered[position + 1]
    gap = round(current["overall_score"] - below["overall_score"], 1)
    if gap == 0:
        return "Same overall score as the next candidate. Ordered by name."

    mine, theirs = _contribution_map(current), _contribution_map(below)
    differences = {key: round(mine.get(key, 0.0) - theirs.get(key, 0.0), 1) for key in COMPONENT_ORDER}
    biggest = max(differences, key=lambda key: abs(differences[key]))
    labels = {c["key"]: c["label"] for c in current["components"]}
    return (f"{gap} points ahead of the next candidate. The biggest difference is "
            f"{labels.get(biggest, biggest)} ({differences[biggest]:+} points).")


def comparison_table(results: list[dict]) -> dict:
    """Rows are scoring parts; columns are candidates. Ready to display as a table."""
    labels = {c["key"]: c["label"] for c in results[0]["components"]} if results else {}
    rows = []
    for key in COMPONENT_ORDER:
        if key not in labels:
            continue
        cells = []
        for result in results:
            component = next(c for c in result["components"] if c["key"] == key)
            cells.append({"candidate": result["candidate_name"], "score": component["score"],
                          "weight_percent": component["weight_percent"],
                          "contribution": component["contribution"]})
        rows.append({"key": key, "label": labels[key], "cells": cells})
    return {"candidates": [r["candidate_name"] for r in results], "rows": rows}
