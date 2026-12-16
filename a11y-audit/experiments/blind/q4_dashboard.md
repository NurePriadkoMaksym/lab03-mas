# q4_dashboard.txt

## Вхід

```
Екран "Дошка задач" (канбан) у SPA для команди розробників:
- Картки задач переміщуються між колонками лише перетягуванням мишею; кнопок "Перемістити" чи меню немає.
- Липкий заголовок висотою 120 px закриває елементи, що отримують фокус при прокручуванні клавіатурою Tab.
- Модальне вікно "Нова задача" відкривається, але фокус лишається на сторінці під ним; закрити можна лише кліком по хрестику (div без role), Esc не працює.
- Індикатор фокусу прибрано глобально: *:focus { outline: none }.
- Тости "Задачу створено" зникають через 3 секунди, без role="status" або aria-live.
- Іконки фільтрів 18x18 px розміщено впритул одна до одної.
- Клавіатурне скорочення "d" (одна літера) видаляє вибрану картку; вимкнути або змінити його не можна.
- Колонки позначені лише кольором заголовка (червоний — блокер, зелений — готово), без тексту.

```

## Звіт A

```json
{
  "screen_title": "Дошка задач (Канбан)",
  "summary": "Аудит виявив критичні проблеми з доступністю для користувачів клавіатури, скринрідерів та людей з порушеннями зору. Неможливість взаємодії без миші, відсутність індикації фокусу та некерований динамічний контент порушують фундаментальні принципи WCAG 2.2. Необхідно терміново впровадити альтернативні способи навігації та виправити семантику інтерфейсу.",
  "violations": [
    {
      "criterion": "2.1.1",
      "criterion_name": "Keyboard",
      "level": "A",
      "element": "Картки задач (Drag-and-drop)",
      "issue": "Функціональність переміщення задач доступна лише через мишу.",
      "fix": "Додати можливість переміщення карток через контекстне меню або клавіатурні команди.",
      "severity": "critical"
    },
    {
      "criterion": "2.4.7",
      "criterion_name": "Focus Visible",
      "level": "AA",
      "element": "Глобальний стиль *:focus",
      "issue": "Користувачі не бачать фокусу на інтерактивних елементах через видалення outline.",
      "fix": "Видалити правило *:focus { outline: none } або замінити його на чіткий візуальний стиль.",
      "severity": "critical"
    },
    {
      "criterion": "2.1.4",
      "criterion_name": "Character Key Shortcuts",
      "level": "A",
      "element": "Клавіша 'd' для видалення",
      "issue": "Одноклавішні скорочення можуть призвести до випадкового видалення задач.",
      "fix": "Надати можливість вимкнути скорочення або вимагати використання клавіш-модифікаторів (напр. Ctrl+d).",
      "severity": "serious"
    },
    {
      "criterion": "2.4.11",
      "criterion_name": "Focus Not Obscured (Minimum)",
      "level": "AA",
      "element": "Липкий заголовок",
      "issue": "Заголовок перекриває елементи при навігації клавіатурою.",
      "fix": "Зменшити висоту заголовка або додати відступи, щоб фокусовані елементи завжди були видимі.",
      "severity": "serious"
    },
    {
      "criterion": "2.4.3",
      "criterion_name": "Focus Order",
      "level": "A",
      "element": "Модальне вікно",
      "issue": "Фокус не переноситься всередину модального вікна при його відкритті.",
      "fix": "Реалізувати 'focus trap' та автоматичне перенесення фокуса на елементи модального вікна.",
      "severity": "serious"
    },
    {
      "criterion": "4.1.2",
      "criterion_name": "Name, Role, Value",
      "level": "A",
      "element": "Хрестик закриття модального вікна",
      "issue": "Елемент div не має семантики кнопки і не доступний для скринрідерів.",
      "fix": "Використати тег <button> з відповідним aria-label.",
      "severity": "serious"
    },
    {
      "criterion": "1.4.1",
      "criterion_name": "Use of Color",
      "level": "A",
      "element": "Заголовки колонок",
      "issue": "Інформація про стан колонки передається лише через колір.",
      "fix": "Додати текстовий опис стану колонки або іконку з текстовою альтернативою.",
      "severity": "moderate"
    },
    {
      "criterion": "4.1.3",
      "criterion_name": "Status Messages",
      "level": "AA",
      "element": "Тости 'Задачу створено'",
      "issue": "Скринрідери не сповіщають користувача про появу статусних повідомлень.",
      "fix": "Додати атрибут role=\"status\" або aria-live=\"polite\" до контейнера тостів.",
      "severity": "moderate"
    },
    {
      "criterion": "2.5.5",
      "criterion_name": "Target Size (Enhanced)",
      "level": "AAA",
      "element": "Іконки фільтрів",
      "issue": "Зона натискання занадто мала та елементи розташовані надто щільно.",
      "fix": "Збільшити розмір зони натискання до мінімум 44x44 пікселі.",
      "severity": "minor"
    }
  ],
  "priority_fixes": [
    "Повернути видимий індикатор фокусу через :focus { outline: ... }.",
    "Додати клавіатурну підтримку для переміщення карток задач.",
    "Впровадити focus trap для модального вікна та забезпечити його закриття через клавішу Esc.",
    "Замінити div-кнопки на <button> з описовими мітками aria-label.",
    "Додати семантичну інформацію про стан до заголовків колонок."
  ],
  "conformance": "fails_A"
}
```

## Звіт B

```json
{
  "screen_title": "Дошка задач (Канбан)",
  "summary": "Аудит виявив критичні проблеми з доступністю, що блокують роботу користувачів із клавіатурою та допоміжними технологіями. Основними недоліками є відсутність альтернатив для Drag-and-Drop, неправильне керування фокусом у модальних вікнах та блокування контенту липким заголовком. Для відповідності стандартам WCAG необхідно додати текстові мітки та виправити технічні помилки інтерактивних елементів.",
  "violations": [
    {
      "criterion": "2.4.7",
      "criterion_name": "Focus Visible",
      "level": "AA",
      "element": "Global CSS *:focus",
      "issue": "The visual focus indicator is globally disabled, making it impossible for keyboard users to track their current position on the page.",
      "fix": "Remove the *:focus { outline: none } rule and implement a highly visible custom focus style.",
      "severity": "critical"
    },
    {
      "criterion": "2.1.1",
      "criterion_name": "Keyboard",
      "level": "A",
      "element": "Task cards",
      "issue": "Cards can only be moved via mouse drag and drop, making them inaccessible to keyboard-only users.",
      "fix": "Add keyboard-accessible controls like a menu or move buttons for task relocation.",
      "severity": "critical"
    },
    {
      "criterion": "3.2.2",
      "criterion_name": "On Input",
      "level": "A",
      "element": "Modal dialog",
      "issue": "The modal does not manage focus properly, and elements lack proper roles, confusing users about the current context.",
      "fix": "Implement focus trapping within the modal and ensure it opens with an appropriate role (dialog) and accessible closure methods.",
      "severity": "critical"
    },
    {
      "criterion": "4.1.2",
      "criterion_name": "Name, Role, Value",
      "level": "A",
      "element": "Close button (div)",
      "issue": "The close button is a div without a role, so screen readers do not recognize it as an interactive element.",
      "fix": "Change the div to a <button> element or apply role='button' with proper tabIndex and aria-label.",
      "severity": "critical"
    },
    {
      "criterion": "3.3.2",
      "criterion_name": "Labels or Instructions",
      "level": "A",
      "element": "Column headers",
      "issue": "Columns are identified only by color, which is insufficient for users who cannot distinguish colors.",
      "fix": "Add visible text labels to each column header alongside the color indicator.",
      "severity": "critical"
    },
    {
      "criterion": "1.4.1",
      "criterion_name": "Use of Color",
      "level": "A",
      "element": "Column headers",
      "issue": "Column status is conveyed only by color, which prevents users with color vision deficiencies from distinguishing the state of tasks.",
      "fix": "Add text labels or patterns to the column headers to indicate their status (e.g., 'Blocked', 'Done').",
      "severity": "serious"
    },
    {
      "criterion": "2.4.3",
      "criterion_name": "Focus Order",
      "level": "A",
      "element": "Modal window",
      "issue": "The focus remains on the background page when the modal opens, preventing logical keyboard interaction with the modal.",
      "fix": "Implement focus trapping within the modal so that focus moves to the modal content immediately upon opening.",
      "severity": "serious"
    },
    {
      "criterion": "2.1.4",
      "criterion_name": "Character Key Shortcuts",
      "level": "A",
      "element": "Task cards",
      "issue": "A single character shortcut 'd' deletes a card without an option to remap or disable it, risking accidental deletion.",
      "fix": "Implement a modifier key (e.g., Ctrl+D) or provide a mechanism to turn off single-character shortcuts.",
      "severity": "serious"
    },
    {
      "criterion": "3.3.1",
      "criterion_name": "Error Identification",
      "level": "A",
      "element": "Status messages (toasts)",
      "issue": "Toasts disappear automatically without announcing their status to screen reader users.",
      "fix": "Add role='status' or aria-live='polite' to the toast container so the screen reader announces changes.",
      "severity": "serious"
    },
    {
      "criterion": "4.1.3",
      "criterion_name": "Status Messages",
      "level": "AA",
      "element": "Toast notifications",
      "issue": "Status messages do not use ARIA regions, meaning users are not informed of task creation results.",
      "fix": "Use a region with role='status' to ensure status updates are communicated to assistive technology.",
      "severity": "serious"
    },
    {
      "criterion": "2.4.11",
      "criterion_name": "Focus Not Obscured (Minimum)",
      "level": "AA",
      "element": "Sticky header",
      "issue": "The 120px sticky header obscures elements that receive focus when navigating via Tab.",
      "fix": "Adjust the layout to ensure elements receiving focus are fully visible and not hidden by fixed headers.",
      "severity": "serious"
    },
    {
      "criterion": "3.2.1",
      "criterion_name": "On Focus",
      "level": "A",
      "element": "Sticky header",
      "issue": "The sticky header obscures elements during keyboard navigation, making it impossible to predict where the focus will land.",
      "fix": "Adjust the padding or margin of the content container to account for the header height so focused elements are never hidden.",
      "severity": "serious"
    },
    {
      "criterion": "2.5.8",
      "criterion_name": "Target Size (Minimum)",
      "level": "AA",
      "element": "Filter icons",
      "issue": "18x18px icons placed in close proximity do not meet the minimum target size of 24x24px.",
      "fix": "Increase the hit area size of the filter icons to at least 24x24 pixels.",
      "severity": "moderate"
    }
  ],
  "priority_fixes": [
    "Увімкнути видимість індикатора фокусу (видалити *:focus { outline: none }).",
    "Додати клавіатурну альтернативу для переміщення задач (кнопки або меню).",
    "Впровадити фокус-пастку в модальних вікнах та додати роль button для кнопки закриття.",
    "Додати текстові підписи до кольорових заголовків колонок.",
    "Виправити перекриття контенту липким заголовком (Sticky Header)."
  ],
  "conformance": "fails_A"
}
```
