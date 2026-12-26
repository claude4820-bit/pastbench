"""Turn result files into a short, honest summary."""

from __future__ import annotations

import json
import math
from collections import defaultdict
from dataclasses import asdict, dataclass
from itertools import combinations
from statistics import median

from . import stats


@dataclass
class AgentSummary:
    agent: str
    tasks: int
    runs: int
    pass_rate: float
    low: float
    high: float
    interval: str
    agent_timeouts: int
    touched_tests: int
    errors: int
    median_seconds: float


def per_task(rows: list[dict]) -> dict[str, float]:
    by_task: dict[str, list[bool]] = defaultdict(list)
    for r in rows:
        by_task[r["task"]].append(bool(r["passed"]))
    return {t: sum(v) / len(v) for t, v in by_task.items()}


def summarize(agent: str, rows: list[dict]) -> AgentSummary:
    rates = per_task(rows)
    n = len(rates)
    runs = len(rows)
    rate = sum(rates.values()) / n if n else math.nan
    one_run_each = runs == n
    if one_run_each:
        lo, hi = stats.wilson(sum(1 for v in rates.values() if v == 1.0), n)
        how = "Wilson 95%"
    else:
        lo, hi = stats.bootstrap_mean_ci(list(rates.values()))
        how = "bootstrap over tasks, 95%"
    secs = [r["agent_seconds"] for r in rows if r.get("agent_seconds")]
    return AgentSummary(
        agent=agent, tasks=n, runs=runs, pass_rate=rate, low=lo, high=hi, interval=how,
        agent_timeouts=sum(1 for r in rows if r.get("agent_timed_out")),
        touched_tests=sum(1 for r in rows if r.get("touched_tests")),
        errors=sum(1 for r in rows if str(r.get("note", "")).startswith(("error", "setup"))),
        median_seconds=round(median(secs), 1) if secs else 0.0,
    )


def build(results: dict[str, list[dict]]) -> dict:
    summaries = [summarize(a, rows) for a, rows in sorted(results.items())]
    rates = {a: per_task(rows) for a, rows in results.items()}
    comps = [stats.compare(a, rates[a], b, rates[b]) for a, b in combinations(sorted(rates), 2)]
    detect = None
    if summaries:
        n = min(s.tasks for s in summaries)
        base = sum(s.pass_rate for s in summaries) / len(summaries)
        if n and not math.isnan(base) and base < 1:
            detect = {"tasks": n, "base": round(base, 3),
                      "smallest_gain": stats.smallest_detectable(n, base)}
    return {"agents": [asdict(s) for s in summaries],
            "comparisons": [asdict(c) for c in comps],
            "detectable": detect}


def _table(header: list[str], rows: list[list[str]], right: list[bool]) -> list[str]:
    """A Markdown table padded so it also lines up in a terminal."""
    widths = [max(len(r[i]) for r in [header, *rows]) for i in range(len(header))]

    def line(cells: list[str]) -> str:
        parts = [c.rjust(w) if r else c.ljust(w) for c, w, r in zip(cells, widths, right)]
        return "| " + " | ".join(parts) + " |"

    rule = "|" + "|".join(("-" * (w + 1) + ":") if r else ("-" * (w + 2))
                          for w, r in zip(widths, right)) + "|"
    return [line(header), rule, *(line(r) for r in rows)]


def pct(x: float) -> str:
    return "n/a" if math.isnan(x) else f"{100 * x:.0f}%"


def pts(x: float) -> str:
    return "n/a" if math.isnan(x) else f"{100 * x:+.0f} pts"


def to_markdown(rep: dict) -> str:
    out = ["# pastbench report", ""]
    if not rep["agents"]:
        return "# pastbench report\n\nNo results yet. Run `pastbench run --agent NAME` first.\n"
    header = ["Agent", "Tasks", "Runs", "Pass rate", "95% interval", "Agent timeouts",
              "Edited hidden tests", "Median agent time"]
    right = [False, True, True, True, False, True, True, True]
    rows = [[s["agent"], str(s["tasks"]), str(s["runs"]), pct(s["pass_rate"]),
             f"{pct(s['low'])} to {pct(s['high'])}", str(s["agent_timeouts"]),
             str(s["touched_tests"]), f"{s['median_seconds']}s"] for s in rep["agents"]]
    out += _table(header, rows, right)
    out.append("")
    if rep["comparisons"]:
        out += ["## Paired comparisons", "",
                "Each pair is compared only on tasks both agents ran.", ""]
        for c in rep["comparisons"]:
            verdict = ("a real difference at the 5% level" if c["p_value"] < 0.05
                       else "not distinguishable from noise with these tasks")
            out.append(
                f"- **{c['a']} vs {c['b']}:** {pct(c['a_rate'])} vs {pct(c['b_rate'])} on "
                f"{c['tasks']} tasks, difference {pts(c['diff'])} "
                f"(95% interval {pts(c['diff_low'])} to {pts(c['diff_high'])}), "
                f"p = {c['p_value']:.3f} ({c['method']}); "
                f"{c['only_a']} tasks favour {c['a']}, {c['only_b']} favour {c['b']}. "
                f"That is {verdict}.")
        out.append("")
    d = rep.get("detectable")
    if d:
        if d["smallest_gain"] is None:
            line = (f"With {d['tasks']} tasks, no gain over a {pct(d['base'])} pass rate "
                    "can be reliably detected. Mine more tasks.")
        else:
            line = (f"With {d['tasks']} tasks and a pass rate near {pct(d['base'])}, only gains "
                    f"of about {100 * d['smallest_gain']:.0f} points or more are reliably "
                    "detectable (80% power, 5% level, independent agents assumed).")
        out += ["## How much can these tasks tell apart?", "", line, ""]
    return "\n".join(out)


def to_json(rep: dict) -> str:
    def clean(o):
        if isinstance(o, float) and math.isnan(o):
            return None
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items()}
        if isinstance(o, list):
            return [clean(v) for v in o]
        return o
    return json.dumps(clean(rep), indent=2)
