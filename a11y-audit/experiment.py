"""Експеримент: мультиагентна система vs базова лінія (один агент).

  uv run python experiment.py run          # 5 запитів x {mas, baseline}
  uv run python experiment.py blind        # бланк сліпої оцінки (A/B перемішано)
  uv run python experiment.py score        # підсумок після заповнення оцінок
  uv run python experiment.py recall       # повнота за еталоном experiments/gold.json
  uv run python experiment.py coordinator  # крок 12: граф vs координатор, 3 запити x 3 повтори

Сліпу оцінку якості (0-2) виставляє ЛЮДИНА у experiments/blind/scores.csv.
"""

from __future__ import annotations

import asyncio
import csv
import json
import random
import statistics
import sys
from pathlib import Path

from run_cli import run_system

SAMPLES = sorted(Path("samples").glob("q*"))
EXP = Path("experiments")
RESULTS = EXP / "results.json"
BLIND = EXP / "blind"


async def _run_all(systems: list[str], samples: list[Path], repeats: int, out: Path) -> None:
    rows = json.loads(out.read_text(encoding="utf-8")) if out.exists() else []
    done = {(r["sample"], r["system"], r.get("repeat", 1)) for r in rows}
    for rep in range(1, repeats + 1):
        for s in samples:
            for system in systems:
                if (s.name, system, rep) in done:
                    continue
                print(f"> {s.name} {system} #{rep}", flush=True)
                try:
                    r = await run_system(system, s.read_text(encoding="utf-8"))
                except Exception as exc:  # noqa: BLE001
                    print("  ПОМИЛКА:", exc, flush=True)
                    continue
                r.pop("trace")
                rows.append({"sample": s.name, "repeat": rep, **r})
                out.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
                print(
                    f"  {r['status']} calls={r['model_calls']} tokens={r['tokens']['total']} "
                    f"t={r['elapsed_s']}s viol={len((r['report'] or {}).get('violations', []))} "
                    f"fmt_err={len(r['format_errors'])}",
                    flush=True,
                )


def _summary(rows: list[dict], system: str) -> dict:
    rs = [r for r in rows if r["system"] == system]
    if not rs:
        return {}
    return {
        "n": len(rs),
        "model_calls": round(statistics.mean(r["model_calls"] for r in rs), 2),
        "tokens": round(statistics.mean(r["tokens"]["total"] for r in rs)),
        "elapsed_s": round(statistics.mean(r["elapsed_s"] for r in rs), 1),
        "violations": round(statistics.mean(len((r["report"] or {}).get("violations", [])) for r in rs), 1),
        "format_errors": sum(len(r["format_errors"]) for r in rs),
        "statuses": {s: sum(1 for r in rs if r["status"] == s) for s in {r["status"] for r in rs}},
    }


def recall(report: dict | None, sample: str) -> float | None:
    """Частка еталонних груп порушень, знайдених у звіті."""
    gold = json.loads((EXP / "gold.json").read_text(encoding="utf-8")).get(sample)
    if not gold or not report:
        return None
    found = {v["criterion"] for v in report.get("violations", [])}
    return round(sum(1 for g in gold if found & set(g)) / len(gold), 2)


def recall_table() -> None:
    for f in (RESULTS, EXP / "coordinator_results.json"):
        if not f.exists():
            continue
        rows = json.loads(f.read_text(encoding="utf-8"))
        print(f"\n{f.name}")
        by: dict[str, list[float]] = {}
        for r in rows:
            rc = recall(r["report"], r["sample"])
            print(f"  {r['sample']:22} {r['system']:12} #{r.get('repeat', 1)} recall={rc}")
            if rc is not None:
                by.setdefault(r["system"], []).append(rc)
        for s, vals in by.items():
            print(f"  СЕРЕДНЄ {s}: {statistics.mean(vals):.2f} (n={len(vals)})")


def make_blind() -> None:
    rows = json.loads(RESULTS.read_text(encoding="utf-8"))
    BLIND.mkdir(parents=True, exist_ok=True)
    rng = random.Random(2026)
    key, sheet = [], []
    for s in SAMPLES:
        pair = [r for r in rows if r["sample"] == s.name and r["system"] in ("mas", "baseline")]
        if len(pair) != 2:
            continue
        rng.shuffle(pair)
        doc = [f"# {s.name}\n\n## Вхід\n\n```\n{s.read_text(encoding='utf-8')}\n```\n"]
        for label, r in zip("AB", pair, strict=True):
            key.append({"sample": s.name, "label": label, "system": r["system"]})
            sheet.append({"sample": s.name, "label": label, "score_0_2": "", "comment": ""})
            doc.append(f"## Звіт {label}\n\n```json\n{json.dumps(r['report'], ensure_ascii=False, indent=2)}\n```\n")
        (BLIND / f"{s.stem}.md").write_text("\n".join(doc), encoding="utf-8")
    (BLIND / "_key.json").write_text(json.dumps(key, ensure_ascii=False, indent=2), encoding="utf-8")
    with (BLIND / "scores.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["sample", "label", "score_0_2", "comment"])
        w.writeheader()
        w.writerows(sheet)
    print(f"Бланк: {BLIND}/scores.csv (ключ у _key.json — не відкривати до оцінки)")


def score() -> None:
    key = {(k["sample"], k["label"]): k["system"] for k in json.loads((BLIND / "_key.json").read_text(encoding="utf-8"))}
    by_sys: dict[str, list[float]] = {}
    with (BLIND / "scores.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["score_0_2"].strip():
                by_sys.setdefault(key[(row["sample"], row["label"])], []).append(float(row["score_0_2"]))
    for system, vals in by_sys.items():
        print(f"{system}: середня якість {statistics.mean(vals):.2f} (n={len(vals)})")


def main() -> None:
    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8")
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    EXP.mkdir(exist_ok=True)
    if cmd == "run":
        asyncio.run(_run_all(["mas", "baseline"], SAMPLES, 1, RESULTS))
        rows = json.loads(RESULTS.read_text(encoding="utf-8"))
        print(json.dumps({s: _summary(rows, s) for s in ("mas", "baseline")}, ensure_ascii=False, indent=2))
    elif cmd == "coordinator":
        out = EXP / "coordinator_results.json"
        asyncio.run(_run_all(["mas", "coordinator"], SAMPLES[:3], 3, out))
        rows = json.loads(out.read_text(encoding="utf-8"))
        print(json.dumps({s: _summary(rows, s) for s in ("mas", "coordinator")}, ensure_ascii=False, indent=2))
    elif cmd == "summary":
        for f in (RESULTS, EXP / "coordinator_results.json"):
            if f.exists():
                rows = json.loads(f.read_text(encoding="utf-8"))
                print(f.name, json.dumps({s: _summary(rows, s) for s in ("mas", "baseline", "coordinator")}, ensure_ascii=False, indent=2))
    elif cmd == "blind":
        make_blind()
    elif cmd == "recall":
        recall_table()
    elif cmd == "score":
        score()


if __name__ == "__main__":
    main()
