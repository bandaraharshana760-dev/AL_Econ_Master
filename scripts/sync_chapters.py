#!/usr/bin/env python3
"""Auto-enable live chapters in index.html based on output/chapter_XX.json or output/chXX_mcqs.json."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "output"
HTML_PATH = ROOT / "index.html"

START_MARKER = "/* AUTO-CHAPTERS:START */"
END_MARKER = "/* AUTO-CHAPTERS:END */"


def detect_live_chapters() -> set[str]:
    live = {"01"}
    if not OUTPUT_DIR.exists():
        return live
    # Enable if either chapter_XX.json (with sections) OR chXX_mcqs.json exists
    for p in OUTPUT_DIR.glob("chapter_*.json"):
        m = re.match(r"chapter_(\d{2})\.json$", p.name)
        if m:
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(data, dict) and data.get("sections"):
                    live.add(m.group(1))
            except Exception:
                pass
    for p in OUTPUT_DIR.glob("ch*_mcqs.json"):
        m = re.match(r"ch(\d{2})_mcqs\.json$", p.name)
        if m:
            live.add(m.group(1))
    return live


def main() -> None:
    if not HTML_PATH.exists():
        print("index.html not found, skipping.")
        return

    live_ids = detect_live_chapters()
    content = HTML_PATH.read_text(encoding="utf-8")

    if START_MARKER not in content or END_MARKER not in content:
        print("AUTO-CHAPTERS markers not found in index.html, skipping.")
        return

    pattern = re.compile(
        re.escape(START_MARKER) + r"(.*?)" + re.escape(END_MARKER),
        re.DOTALL,
    )

    def repl(match: re.Match) -> str:
        block = match.group(1)

        def line_repl(lm: re.Match) -> str:
            ch_id = lm.group(1)
            is_live = "true" if ch_id in live_ids else "false"
            return f"{lm.group(0).rsplit('live:', 1)[0]}live: {is_live} }}"

        return START_MARKER + re.sub(r"\{\s*id:\s*'(\d{2})'[^}]*\}", line_repl, block) + END_MARKER

    updated = pattern.sub(repl, content, count=1)
    if updated != content:
        HTML_PATH.write_text(updated, encoding="utf-8")
        print(f"Updated live chapters in index.html: {sorted(live_ids)}")
    else:
        print(f"No chapter status changes needed. Live: {sorted(live_ids)}")


if __name__ == "__main__":
    main()
