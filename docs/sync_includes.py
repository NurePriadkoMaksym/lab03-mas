"""Оновлює лістинги в REPORT.md: після кожного рядка
<!-- include: шлях [json-trace] --> вставляє (або замінює) блок коду з вмістом файлу.
Шляхи відносні до каталогу docs/. Запуск: python docs/sync_includes.py"""

import json
import re
from pathlib import Path

HERE = Path(__file__).parent
REPORT = HERE / "REPORT.md"
MARK = re.compile(r"^<!-- include: (\S+)(?: (\S+))? -->$")


def render(path: Path, mode: str | None) -> list[str]:
    text = path.read_text(encoding="utf-8")
    if mode == "json-trace":
        d = json.loads(text)
        d.pop("markdown", None)
        if d.get("report"):
            d["report"] = "… (повний звіт див. у файлі трасування) …"
        text = json.dumps(d, ensure_ascii=False, indent=2)
    lang = {"py": "python", "json": "json"}.get(path.suffix.lstrip("."), "")
    return [f"```{lang}", *text.rstrip("\n").splitlines(), "```"]


def main() -> None:
    lines = REPORT.read_text(encoding="utf-8").splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        m = MARK.match(line.strip())
        i += 1
        if not m:
            continue
        # пропустити старий блок коду, якщо він іде одразу після маркера
        if i < len(lines) and lines[i].startswith("```"):
            j = i + 1
            while not lines[j].startswith("```"):
                j += 1
            i = j + 1
        out.extend(render(HERE / m.group(1), m.group(2)))
    REPORT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("synced", REPORT)


if __name__ == "__main__":
    main()
