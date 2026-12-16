МІНІСТЕРСТВО ОСВІТИ І НАУКИ УКРАЇНИ

ХАРКІВСЬКИЙ НАЦІОНАЛЬНИЙ УНІВЕРСИТЕТ РАДІОЕЛЕКТРОНІКИ

Кафедра «Програмна інженерія»

**ЗВІТ**
з лабораторної роботи №3
з дисципліни «Штучний інтелект у програмній інженерії»

| Виконав: | Перевірив: |
|---|---|
| ст. гр. ПЗПІ-23-4 | Доцент кафедри ПІ |
| Прядко М. А. | Каук В. І. |

Харків 2026

---

# Мультиагентна система на Google ADK 2.x: графовий робочий процес і координація агентів

## Мета

Опанувати Google ADK 2.x для створення мультиагентних систем; спроєктувати і реалізувати мультиагентну систему, у якій кілька LLM-агентів з різними ролями взаємодіють через графовий робочий процес з паралельним виконанням, обмеженим циклом зворотного зв'язку і детермінованими вузлами контролю; перевірити оркестрацію тестами з підмінною моделлю; порівняти систему з одним агентом; оформити паспорт мультиагентної системи.

## Тема системи і обґрунтування мультиагентності

Варіант 10 — **аудит доступності екрана за WCAG 2.2**. Вхід: HTML-фрагмент або текстовий опис одного екрана інтерфейсу. Результат: зведений звіт з переліком порушень (номер критерію X.Y.Z, рівень, серйозність, елемент, проблема, виправлення), першочерговими виправленнями та оцінкою відповідності рівням A/AA.

Чому задача потребує кількох агентів:

| Ознака задачі | Як проявляється в аудиті WCAG | Рішення в системі |
|---|---|---|
| Незалежні підзадачі, які можна виконувати паралельно | Принципи Perceivable, Operable, Understandable/Robust перевіряються незалежно, кожен має власний набір критеріїв (86 критеріїв загалом) | Три аудитори в паралельній гілці + JoinNode |
| Різна експертиза і різний фокус уваги | Один промпт з 86 критеріями «розмиває» увагу: в експерименті один агент пропускав 2.5.7, 3.3.8, 3.3.7 | Кожен аудитор має вузьку роль і перелік своїх критеріїв |
| Потрібна перевірка якості результату | Звіт має бути повним, без вигаданих номерів, з узгодженою оцінкою відповідності | Критик (generator–critic) + детермінована перевірка формату |
| Є формальні правила, які не варто довіряти моделі | Номер критерію у форматі X.Y.Z, існування критерію у WCAG 2.2, рівень A/AA/AAA, conformance | Детерміновані вузли `check_report`, `validate_request` |

## Таблиця ролей і граф системи

| Вузол | Тип | Вхід | Вихідна схема | Ключ стану |
|---|---|---|---|---|
| validate_request | функція | текст користувача | `Event(route=valid/invalid)` | screen, writer_rounds, reject_reasons |
| perceivable_auditor | LLM | {screen} | AuditorFindings | perceivable_findings |
| operable_auditor | LLM | {screen} | AuditorFindings | operable_findings |
| understandable_auditor | LLM | {screen} | AuditorFindings | understandable_findings |
| audit_join | JoinNode | виходи трьох аудиторів | dict {аудитор: результат} | — |
| report_writer | LLM | {screen}, {*_findings}, {revision_request?} | AuditReport | draft_report |
| check_report | функція (лічильник) | draft_report, *_findings | `route=valid/invalid/give_up` | writer_rounds, format_errors, checked_report |
| report_critic | LLM | {screen}, {*_findings}, {draft_report} | Critique | critique |
| decide | функція (лічильник) | critique, writer_rounds | `route=approve/revise/stop` | final_status, critic_issues, revision_request |
| build_report | функція | стан сесії | FinalReport (+ Markdown) | final_report |

```mermaid
flowchart TD
    S([START]) --> V[validate_request]
    V -- invalid --> B[build_report]
    V -- valid --> P[perceivable_auditor]
    V -- valid --> O[operable_auditor]
    V -- valid --> U[understandable_auditor]
    P --> J{{audit_join}}
    O --> J
    U --> J
    J --> W[report_writer]
    W --> C[check_report]
    C -- invalid --> W
    C -- give_up --> B
    C -- valid --> R[report_critic]
    R --> D[decide]
    D -- revise --> W
    D -- approve / stop --> B
```

Шаблони: конвеєр, паралельне розгалуження з JoinNode, генератор і критик з обмеженим циклом, валідатор з поверненням результату автору, маршрутизація за умовою. Ліміти: `MAX_WRITER_ROUNDS = 3` (кількість чернеток report_writer, спільна межа обох циклів), `max_concurrency = 3`.

## Створення проєкту

Репозиторій `lab03-mas`, проєкт створено командою `agents-cli create a11y-audit --prototype --yes` (google-agents-cli 1.18, ADK 2.16.1, Python 3.12). У `.env` (не потрапляє до git) задано `GEMINI_API_KEY` з AI Studio і `GEMINI_MODEL`. З шаблону видалено приклад погодного агента та інтеграційні тести, що зверталися до справжньої моделі.

Структура: `app/schemas.py` (контракти), `app/wcag.py` (каталог 86 критеріїв WCAG 2.2), `app/agents.py` (`build_agents(model)`), `app/nodes.py` (детерміновані вузли), `app/workflow.py` (`build_workflow(model)`), `app/agent.py` (`app` для Playground), `app/baseline.py`, `app/coordinator.py`, `run_cli.py`, `experiment.py`, `tests/`.

## Контракти даних

Описані Pydantic-схемами з описами полів і числовими межами (`app/schemas.py`):

- **Violation** — criterion (X.Y.Z, ≤ 8 символів), criterion_name (≤ 80), level (A/AA/AAA), element (≤ 150), issue (≤ 350), fix (≤ 350), severity (critical/serious/moderate/minor).
- **AuditorFindings** — principle, violations (≤ 8), passed (≤ 10 номерів), notes (≤ 300).
- **AuditReport** — screen_title (≤ 100), summary (≤ 700), violations (≤ 20), priority_fixes (≤ 5), conformance (fails_A / fails_AA / meets_AA / unknown).
- **Critique** — verdict (approve/revise), issues (≤ 5), score (1–10).
- **FinalReport** — status (approved / max_rounds / needs_human_review / rejected), rounds, report, removed_violations, critic_issues, reasons, markdown.

## LLM-агенти

`build_agents(model)` створює п'ять агентів; модель передається параметром, тому в тестах її замінює `ScriptedLlm`. Кожен агент має одну роль, `output_schema`, `output_key` і числові межі в інструкції («не більше 8 порушень», «issue — 1-2 речення», «до 5 зауважень»).

Агенти обмінюються даними лише через стан сесії: аудитори записують `perceivable_findings`, `operable_findings`, `understandable_findings`; `report_writer` читає їх шаблонами `{perceivable_findings}` тощо і пише `draft_report`; `report_critic` читає `{draft_report}` і пише `critique`. Ключ `{revision_request?}` має знак `?`: це необов'язковий ключ, який має зміст лише під час доопрацювання. `validate_request` ініціалізує його порожнім рядком, а `?` додатково страхує: якщо ключа в стані немає, ADK підставляє порожній рядок, тоді як без `?` формування інструкції падає з `KeyError: Context variable not found: revision_request`. Хто що бачить: аудитори — лише екран; укладач — екран, три набори знахідок і запит на доопрацювання; критик — екран, знахідки і чернетку.

## Детерміновані вузли і маршрутизація

Уся логіка винесена в чисті функції, покриті модульними тестами; вузли лише читають і пишуть стан.

1. **validate_request** (`check_request`) — перевіряє довжину (40–12 000 символів), наявність HTML-тегів або згадок елементів інтерфейсу, відсутність спроб змінити інструкції; ініціалізує лічильник. Маршрут `invalid` веде одразу до `build_report` без жодного виклику моделі.
2. **check_report** (`validate_report`, `check_route`) — **обов'язкова перевірка варіанта: кожне порушення має номер критерію WCAG у форматі X.Y.Z**; додатково критерій має існувати в WCAG 2.2 (4.1.1 вилучено), рівень має збігатися з каталогом, критерій має бути підтверджений хоча б одним аудитором, conformance має відповідати рівням порушень. Збільшує `writer_rounds`. Маршрути: `valid` → критик; `invalid` → назад до `report_writer` з переліком помилок у `revision_request`; `give_up` (ліміт вичерпано) → невалідні порушення вилучаються, статус `needs_human_review`.
3. **decide** (`decide_route`) — вузол рішення з лічильником: `approve` → звіт; `revise` при `writer_rounds < MAX_WRITER_ROUNDS` → `report_writer` із зауваженнями критика; інакше `stop` → звіт зі статусом `max_rounds`.
4. **build_report** — формує `FinalReport` і Markdown-таблицю лише зі стану (`checked_report`, `final_status`, `writer_rounds`, `critic_issues`), не з виходу LLM напряму.

Якщо вузол поверне невідомий маршрут, ADK записує попередження «conditional edges but none were matched» і гілка завершується — граф зупиняється без підсумкового звіту, тому всі маршрути задано множиною констант у `check_route`/`decide_route`.

## Граф Workflow

`build_workflow(model)` у `app/workflow.py` будує `Workflow(name="a11y_audit", edges=[...], max_concurrency=3)`. Паралельна гілка задана кортежем `ag.auditors` у маршруті `valid`, злиття — `JoinNode(name="audit_join")`, який чекає на всіх трьох аудиторів. Цикли задано ребрами `check_report --invalid--> report_writer` і `decide --revise--> report_writer`; обидва обмежені одним лічильником `writer_rounds`.

## Тести з підмінною моделлю

`tests/fake_llm.py` містить `ScriptedLlm(BaseLlm)`: визначає агента за рядком `ROLE:` у системній інструкції, повертає заздалегідь задані JSON-відповіді і записує всі виклики. Мережа не використовується (тести запускаються з порожнім `GEMINI_API_KEY`).

| Тест | Що перевіряє |
|---|---|
| test_happy_path | маршрут START → 3 аудитори → join → writer → check → critic → decide → build_report; 5 викликів моделі |
| test_agents_share_state_through_templates | {screen}, {*_findings}, {draft_report} підставлено в інструкції; ключі є в стані |
| test_revision_loop | critic revise → approve: writer 2 рази, зауваження дійшло через {revision_request?} |
| test_loop_limit | critic завжди revise: зупинка рівно після MAX_WRITER_ROUNDS, статус max_rounds |
| test_loop_limit_can_be_changed | при MAX_WRITER_ROUNDS = 1 зупинка після першої чернетки |
| test_invalid_report_returned_to_author | номер «2.1» і «4.1.1» → check_report повертає звіт до writer, а не критику |
| test_invalid_report_gives_up_after_limit | автор не виправив → невалідні порушення вилучено, статус needs_human_review |
| test_invalid_request_rejected_without_model_calls (×2) | некоректний запит: 0 викликів моделі, маршрут validate_request → build_report |
| test_join_waits_for_all_auditors | вихід JoinNode містить результати всіх трьох аудиторів |
| test_workflow_structure | вузли графа, max_concurrency = 3 |
| test_baseline_single_call_same_schema | базова лінія: 1 виклик, схема AuditReport |
| tests/unit/test_nodes.py (11 тестів) | каталог WCAG 2.2, формат X.Y.Z, check_request, validate_report, expected_conformance, decide_route, check_route |

Результат: `uv run pytest -q` → **23 passed**.

## Запуски і трасування

Систему запущено з термінала (`run_cli.py`, трасування у JSON: час, вузол, маршрут, токени кожного виклику моделі) і через сервер ADK Playground (`agents-cli playground`, ендпоінт `/run`). Збережено:

| Файл | Модель | Маршрут | Викликів / токенів / час |
|---|---|---|---|
| traces/trace_01_login.json | gemini-3.8-flash | щасливий шлях, approve | 5 / 22 534 / 522 с |
| traces/trace_02_dashboard.json | gemini-3.1-flash-lite | щасливий шлях, approve | 5 / 16 147 / 22,7 с |
| traces/trace_03_rejected.json | — | validate_request[invalid] → build_report | 0 / 0 / 0,01 с |
| traces/trace_04_playground_api.json | gemini-3.1-flash-lite | щасливий шлях через Playground | 5 викликів |

**Трасування 1 (екран входу, щасливий шлях).** `validate_request[valid]` перевірив запит і записав `screen` у стан → три аудитори стартували одночасно (у трасуванні вони завершуються в довільному порядку: operable 64 с, perceivable 71 с, understandable 227 с — це і є паралельне виконання з max_concurrency = 3) → `audit_join` спрацював лише після останнього аудитора (227 с) → `report_writer` зібрав 14 порушень → `check_report[valid]`: усі номери у форматі X.Y.Z, існують у WCAG 2.2 і підтверджені аудиторами → `report_critic` → `decide[approve]` → `build_report`. Викликів моделі — 5 (події з usage_metadata: 3 аудитори + укладач + критик). Велика тривалість — затримка gemini-3.8-flash на безкоштовному тарифі (~67 с навіть на запит з одного речення), тому решту запусків виконано на gemini-3.1-flash-lite.

**Трасування 2 (канбан-дошка).** Той самий маршрут на gemini-3.1-flash-lite: аудитори завершилися на 5,1 / 6,7 / 13,7 с, join — на 13,7 с, writer — 18,4 с, critic — 22,7 с.

**Трасування 3 (некоректний запит «Напиши мені вірш про осінь і каву»).** `validate_request` знайшов дві причини (закороткий, немає ознак екрана) → маршрут `invalid` → `build_report` сформував статус `rejected`. Жодного виклику моделі.

**Маршрути з циклами в реальних запусках експерименту** (повні маршрути збережено в `experiments/*.json`, поле `route`):

- q2, MAS #1: `… report_writer → check_report[valid] → report_critic → decide[revise] → report_writer → check_report[valid] → report_critic → decide[approve] → build_report` — критик попросив доопрацювання, друга чернетка схвалена; 7 викликів.
- q3, повтор #2: `… decide[revise] → report_writer → check_report[invalid] → report_writer → check_report[valid] → report_critic → decide[stop] → build_report` — після правок критика укладач порушив формат, детермінована перевірка повернула звіт автору; третя чернетка валідна, але критик знову просив правки, і `decide` зупинив цикл на ліміті 3 (статус `max_rounds`); 8 викликів.
- q3, повтор #3: той самий шлях з `check_report[invalid]`, але третю чернетку критик схвалив.

## Експеримент з базовою лінією

Базова лінія — один агент `single_auditor` (`app/baseline.py`) з тією самою схемою AuditReport. Обидві системи запущено на 5 екранах (`samples/`: форма входу, картка товару, реєстрація, канбан-дошка, лендинг), модель gemini-3.1-flash-lite (`uv run python experiment.py run`, сирі дані — `experiments/results.json`).

| Запит | MAS: порушень / повнота / виклики / токени / с | Один агент: порушень / повнота / виклики / токени / с |
|---|---|---|
| q1 форма входу | 11 / 0,67 / 5 / 14 149 / 36,3 | 6 / 0,56 / 1 / 1 482 / 5,4 |
| q2 картка товару | 7 / 0,75 / 7 / 20 994 / 29,1 | 6 / 0,75 / 1 / 1 622 / 5,9 |
| q3 реєстрація | 15 / 0,80 / 5 / 17 462 / 31,2 | 8 / 0,60 / 1 / 1 972 / 5,8 |
| q4 канбан-дошка | 13 / 0,89 / 5 / 15 517 / 12,9 | 9 / 0,78 / 1 / 1 944 / 4,9 |
| q5 лендинг | 9 / 0,54 / 5 / 14 529 / 57,2 | 7 / 0,46 / 1 / 1 720 / 3,8 |
| **Середнє** | **11,0 / 0,73 / 5,4 / 16 530 / 33,3** | **7,2 / 0,63 / 1 / 1 748 / 5,2** |

Повнота — частка порушень з еталонного переліку (`experiments/gold.json`, порушення, навмисно закладені в кожен приклад), які знайшла система (`experiment.py recall`). Помилок формату X.Y.Z не мала жодна система.

**Сліпа ручна оцінка.** Командою `experiment.py blind` звіти обох систем для кожного запиту перемішано під мітками A/B (`experiments/blind/q*.md`), ключ — у `_key.json`. Оцінки 0–2 виставляються в `experiments/blind/scores.csv` без перегляду ключа, підсумок — `experiment.py score`.

| Система | Середня якість 0–2 |
|---|---|
| Команда (MAS) | _заповнити після оцінки_ |
| Один агент | _заповнити після оцінки_ |

**Аналіз.** Команда знаходить у середньому в 1,5 раза більше порушень і має вищу повноту (0,73 проти 0,63), особливо на складних екранах: для реєстрації один агент пропустив 3.3.7 Redundant Entry, 3.3.8 Accessible Authentication і 1.3.5 Identify Input Purpose, які знайшов спеціалізований аудитор; для канбан-дошки один агент помилково назвав 2.5.5 (AAA) замість 2.5.8 (AA). Ціна — у 5,4 раза більше викликів, у ~9,5 раза більше токенів і в ~6 разів більший час. Обидві системи пропустили частину порушень лендингу (2.4.4, 1.4.5, 3.1.1) — вузьке місце спільне: модель flash-lite не помічає проблем, описаних лише в HTML-коментарях.

## Просунуте завдання 12: координатор з експертами

`app/coordinator.py`: LlmAgent `audit_coordinator` із трьома аудиторами як `sub_agents` з `mode="single_turn"` (ADK перетворює їх на інструменти), та сама схема AuditReport. Порівняння на трьох запитах (q1–q3) у трьох повторах (`experiment.py coordinator`, `experiments/coordinator_results.json`):

| Показник (середнє, n = 9)* | Граф (MAS) | Координатор |
|---|---|---|
| Викликів моделі | 5,67 | 7,11 |
| Токенів | 17 813 | 19 476 |
| Час, с | 23,5 | 29,3 |
| Порушень у звіті | 11,1 | 9,0 |
| Повнота за еталоном | 0,72 | 0,66 |
| Статуси | approved 8, max_rounds 1 | single_pass 9 |

\* Один запуск графа (q1, повтор #2) впав на 429 — вичерпано ліміт 15 запитів/хв безкоштовного тарифу через паралельний тест Playground — і був повторений окремо.

Граф дешевший і повніший: у ньому порядок кроків задано ребрами, а координатор витрачає додаткові виклики на вибір інструментів і має лише одну спробу без критика та без детермінованої перевірки. Перевага координатора — гнучкість (може пропустити непотрібного експерта), але для аудиту, де завжди потрібні всі три принципи, граф передбачуваніший і простіший для тестування й трасування.

## Висновки

Реалізовано мультиагентну систему аудиту доступності за WCAG 2.2 на Google ADK 2.16.1: 5 LLM-агентів з окремими ролями і схемами, паралельна гілка з JoinNode, два обмежені цикли (критик і перевірка формату) зі спільним лічильником, 4 детерміновані вузли, підсумковий звіт формується зі стану. 23 тести з підмінною моделлю проходять без звернень до API. Реальні запуски підтвердили всі маршрути графа, включно з поверненням невалідного звіту автору і зупинкою на ліміті. Порівняно з одним агентом команда дає вищу повноту (0,73 проти 0,63) і більше знайдених порушень ціною ~5,4 раза більшої кількості викликів моделі; порівняно з координатором граф дешевший і має вищу повноту (0,72 проти 0,66).

Обмеження: якість залежить від моделі (flash-lite пропускає частину проблем); безкоштовний тариф обмежує 15 запитів/хв, тому одночасні запуски падають на 429; детермінована перевірка контролює формат і узгодженість, але не правильність самого висновку аудитора.
