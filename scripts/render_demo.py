"""Run the bundled demo and draw its real terminal output as docs/demo.svg.

    python scripts/render_demo.py

Needs pytest (the demo's test command uses it). The picture is regenerated
from an actual run, so it always shows what pastbench really prints.
"""

from __future__ import annotations

import html
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = [
    ["mine"],
    ["validate"],
    ["run", "--agent", "careful"],
    ["run", "--agent", "hasty"],
    ["report"],
]


def run_demo() -> list[tuple[str, str]]:
    """Return (kind, text) lines: kind is 'cmd' or 'out'."""
    lines: list[tuple[str, str]] = []
    with tempfile.TemporaryDirectory() as tmp:
        demo = Path(tmp) / "demo"
        subprocess.run([sys.executable, str(ROOT / "examples" / "demo.py"), str(demo)],
                       check=True, capture_output=True)
        for step in STEPS:
            lines.append(("cmd", "$ pastbench " + " ".join(step)))
            proc = subprocess.run([sys.executable, "-m", "pastbench", *step], cwd=demo,
                                  capture_output=True, text=True, check=True)
            text = (proc.stderr + proc.stdout).strip("\n")
            for line in text.splitlines():
                if step == ["report"] and line.startswith("# pastbench report"):
                    continue
                lines.append(("out", line.replace(str(demo), "~/demo")))
            lines.append(("out", ""))
    while lines and lines[-1][1] == "":
        lines.pop()
    return lines


def svg(lines: list[tuple[str, str]]) -> str:
    char_w, line_h, pad = 7.8, 18, 20
    wrapped: list[tuple[str, str]] = []
    width_chars = 118
    for kind, text in lines:
        while len(text) > width_chars:
            cut = text.rfind(" ", 0, width_chars)
            cut = cut if cut > 40 else width_chars
            wrapped.append((kind, text[:cut]))
            text = "  " + text[cut:].lstrip()
        wrapped.append((kind, text))
    w = int(width_chars * char_w + 2 * pad)
    h = int(len(wrapped) * line_h + 2 * pad + 28)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        'role="img" aria-label="pastbench demo: mine, validate, run two agents, report">',
        f'<rect width="{w}" height="{h}" rx="10" fill="#0d1117"/>',
        '<circle cx="22" cy="18" r="6" fill="#ff5f56"/><circle cx="42" cy="18" r="6" fill="#ffbd2e"/>'
        '<circle cx="62" cy="18" r="6" fill="#27c93f"/>',
        '<g font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,DejaVu Sans Mono,Liberation Mono,monospace" font-size="13">',
    ]
    y = pad + 28 + 4
    for kind, text in wrapped:
        if kind == "cmd":
            color = "#7ee787"
        elif "FAIL" in text:
            color = "#ffa198"
        elif text.startswith(("|", "-")) or "pass rate" in text.lower():
            color = "#e6edf3"
        else:
            color = "#8b949e"
        weight = ' font-weight="bold"' if kind == "cmd" or text.startswith("## ") else ""
        out.append(f'<text x="{pad}" y="{y}" fill="{color}"{weight} xml:space="preserve">'
                   f'{html.escape(text)}</text>')
        y += line_h
    out += ["</g>", "</svg>", ""]
    return "\n".join(out)


def main() -> None:
    target = ROOT / "docs" / "demo.svg"
    target.write_text(svg(run_demo()), encoding="utf-8")
    print(f"wrote {target}")


if __name__ == "__main__":
    main()
