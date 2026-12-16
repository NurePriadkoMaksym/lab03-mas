# lab03-mas — мультиагентний аудит доступності екрана (WCAG 2.2)

Лабораторна робота № 3, **варіант 10**: «Аудит доступності екрана (WCAG 2.2)».
Google ADK 2.x (`google-adk` 2.16.1), графовий `Workflow`, модель Gemini (AI Studio).

## Граф

```mermaid
flowchart TD
    S([START]) --> V[validate_request<br/><i>функція</i>]
    V -- invalid --> B[build_report<br/><i>функція</i>]
    V -- valid --> P[perceivable_auditor<br/>LLM]
    V -- valid --> O[operable_auditor<br/>LLM]
    V -- valid --> U[understandable_auditor<br/>LLM]
    P --> J{{audit_join<br/>JoinNode}}
    O --> J
    U --> J
    J --> W[report_writer<br/>LLM]
    W --> C[check_report<br/><i>функція, лічильник</i>]
    C -- invalid --> W
    C -- give_up --> B
    C -- valid --> R[report_critic<br/>LLM]
    R --> D[decide<br/><i>функція, лічильник</i>]
    D -- revise --> W
    D -- approve / stop --> B
```

Ліміти: `MAX_WRITER_ROUNDS = 3` (спільний для обох циклів), `max_concurrency = 3`.

## Структура

```
a11y-audit/
├── app/
│   ├── schemas.py      # контракти даних (Pydantic)
│   ├── wcag.py         # каталог 86 критеріїв WCAG 2.2
│   ├── agents.py       # build_agents(model): 5 LLM-агентів
│   ├── nodes.py        # детерміновані вузли і чисті функції
│   ├── workflow.py     # build_workflow(model): граф
│   ├── agent.py        # app для agents-cli playground
│   ├── baseline.py     # базова лінія: один агент
│   └── coordinator.py  # крок 12: координатор з експертами (single_turn)
├── tests/              # 23 тести з підмінною моделлю (без API)
├── samples/            # 5 екранів для експерименту
├── traces/             # трасування справжніх запусків
├── experiments/        # результати експерименту і сліпа оцінка
├── run_cli.py          # запуск з термінала + трасування
└── experiment.py       # експеримент MAS vs один агент / координатор
docs/REPORT.md, docs/MAS-CARD.md
```

## Запуск

```powershell
cd a11y-audit
uv sync
copy .env.example .env   # вписати GEMINI_API_KEY
uv run pytest -q
uv run python run_cli.py --file samples/q1_login.html
uvx --from google-agents-cli agents-cli playground
```
