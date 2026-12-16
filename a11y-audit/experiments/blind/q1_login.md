# q1_login.html

## Вхід

```
<!-- Екран входу в мобільний банк -->
<html>
<head><title>Page</title></head>
<body>
  <img src="logo.png" width="120">
  <form action="/login" method="post">
    <input type="text" name="email" placeholder="Email">
    <input type="password" name="pwd" placeholder="Пароль">
    <div class="btn" onclick="login()" style="color:#b0b0b0;background:#ffffff;padding:4px">Увійти</div>
    <a href="/reset" style="font-size:10px">тут</a>
    <p class="error" style="color:#ff0000">Невірний пароль</p>
  </form>
  <script>setTimeout(() => location.href = '/expired', 60000);</script>
</body>
</html>

```

## Звіт A

```json
{
  "screen_title": "Екран входу в мобільний банк",
  "summary": "Екран входу має численні критичні порушення доступності, що унеможливлюють повноцінне використання сервісу користувачами з обмеженими можливостями. Відсутні текстові описи зображень, асоційовані підписи полів форми та коректні інтерактивні елементи. Також зафіксовано проблеми з контрастністю тексту та автоматичне перенаправлення сторінки без попередження.",
  "violations": [
    {
      "criterion": "1.1.1",
      "criterion_name": "Non-text Content",
      "level": "A",
      "element": "img src='logo.png'",
      "issue": "Логотип не має альтернативного тексту, тому користувачі з порушеннями зору не знають, що це за елемент.",
      "fix": "Додати атрибут alt='Назва банку' до тегу img.",
      "severity": "critical"
    },
    {
      "criterion": "1.3.1",
      "criterion_name": "Info and Relationships",
      "level": "A",
      "element": "input type='text' та input type='password'",
      "issue": "Поля введення не мають пов'язаних тегів label, що заважає допоміжним технологіям ідентифікувати призначення полів.",
      "fix": "Використати тег label з атрибутом for, що відповідає id кожного поля.",
      "severity": "critical"
    },
    {
      "criterion": "2.1.1",
      "criterion_name": "Keyboard",
      "level": "A",
      "element": "div class='btn'",
      "issue": "Кнопка реалізована через div з onclick, тому вона недоступна для клавіатури.",
      "fix": "Замінити div на семантичний тег button.",
      "severity": "critical"
    },
    {
      "criterion": "2.2.1",
      "criterion_name": "Timing Adjustable",
      "level": "A",
      "element": "script (setTimeout)",
      "issue": "Сторінка автоматично перенаправляється через 60 секунд без можливості вимкнути або продовжити сесію.",
      "fix": "Додати механізм попередження користувача та кнопку для продовження часу сесії.",
      "severity": "critical"
    },
    {
      "criterion": "1.4.3",
      "criterion_name": "Contrast (Minimum)",
      "level": "AA",
      "element": "div class='btn'",
      "issue": "Колір тексту #b0b0b0 на фоні #ffffff має недостатній контраст для читання.",
      "fix": "Змінити колір тексту на більш темний (наприклад, #595959 або темніше).",
      "severity": "serious"
    },
    {
      "criterion": "3.3.2",
      "criterion_name": "Labels or Instructions",
      "level": "A",
      "element": "a href='/reset'",
      "issue": "Текст посилання 'тут' не є інформативним, користувач не розуміє, куди воно веде.",
      "fix": "Змінити текст посилання на 'Відновити пароль'.",
      "severity": "moderate"
    }
  ],
  "priority_fixes": [
    "Замінити div на тег button для кнопки Увійти",
    "Додати теги label для полів Email та Пароль",
    "Додати атрибут alt до тегу img",
    "Прибрати автоматичне перенаправлення або додати сповіщення",
    "Підвищити контрастність тексту в кнопці до рівня 4.5:1"
  ],
  "conformance": "fails_A"
}
```

## Звіт B

```json
{
  "screen_title": "Екран входу в мобільний банк",
  "summary": "Аудит виявив критичні проблеми з доступністю, що блокують використання форми авторизації для користувачів допоміжних технологій. Основні порушення стосуються відсутності клавіатурної навігації, неможливості керування таймером сесії та недостатньої семантики інтерфейсу. Необхідно терміново переробити інтерактивні елементи та покращити сприйняття помилок для забезпечення відповідності WCAG 2.2.",
  "violations": [
    {
      "criterion": "2.1.1",
      "criterion_name": "Keyboard",
      "level": "A",
      "element": "div.btn",
      "issue": "Елемент з класом 'btn' є інтерактивним, але реалізований через div з onclick, що не активується з клавіатури.",
      "fix": "Замініть тег <div> на <button> для забезпечення стандартної поведінки клавіатури.",
      "severity": "critical"
    },
    {
      "criterion": "2.2.1",
      "criterion_name": "Timing Adjustable",
      "level": "A",
      "element": "script",
      "issue": "Сторінка має таймер автоматичного перенаправлення через 60 секунд без можливості його відкласти або вимкнути.",
      "fix": "Надайте користувачеві можливість продовжити сесію за допомогою діалогового вікна перед закінченням часу.",
      "severity": "critical"
    },
    {
      "criterion": "4.1.2",
      "criterion_name": "Name, Role, Value",
      "level": "A",
      "element": "div.btn",
      "issue": "Елемент-кнопка не є інтерактивним за своєю суттю (div), тому не має семантичної ролі кнопки та не доступний для скрінрідерів.",
      "fix": "Замініть div на тег <button type='button'> або додайте роль role='button' та tabindex='0'.",
      "severity": "critical"
    },
    {
      "criterion": "1.3.1",
      "criterion_name": "Info and Relationships",
      "level": "A",
      "element": "input type='text', input type='password'",
      "issue": "Поля вводу не мають асоційованих текстових міток (label), що ускладнює навігацію для користувачів з допоміжними технологіями.",
      "fix": "Додати теги <label> для кожного поля вводу та пов'язати їх через атрибут for/id.",
      "severity": "serious"
    },
    {
      "criterion": "1.4.3",
      "criterion_name": "Contrast (Minimum)",
      "level": "AA",
      "element": ".btn (колір тексту #b0b0b0 на фоні #ffffff)",
      "issue": "Коефіцієнт контрастності тексту кнопки нижчий за 4.5:1.",
      "fix": "Змінити колір тексту кнопки на темніший (наприклад, #595959 або темніше).",
      "severity": "serious"
    },
    {
      "criterion": "4.1.3",
      "criterion_name": "Status Messages",
      "level": "AA",
      "element": "p.error",
      "issue": "Повідомлення про помилку не має ролі live region, тому скрінрідер не сповістить користувача про появу помилки динамічно.",
      "fix": "Додайте до контейнера помилки атрибут role='alert' або aria-live='assertive'.",
      "severity": "serious"
    },
    {
      "criterion": "1.4.1",
      "criterion_name": "Use of Color",
      "level": "A",
      "element": "p.error",
      "issue": "Повідомлення про помилку ідентифікується лише за кольором, без текстового індикатора статусу чи іконки.",
      "fix": "Додати текстове позначення помилки або іконку, щоб інформація не залежала лише від кольору.",
      "severity": "moderate"
    },
    {
      "criterion": "1.4.4",
      "criterion_name": "Resize Text",
      "level": "AA",
      "element": "a href='/reset'",
      "issue": "Розмір шрифту 10px є занадто малим для читання при масштабуванні.",
      "fix": "Використовувати відносні одиниці виміру (rem або em) замість фіксованих px.",
      "severity": "moderate"
    },
    {
      "criterion": "2.5.8",
      "criterion_name": "Target Size (Minimum)",
      "level": "AA",
      "element": "a (з текстом 'тут')",
      "issue": "Посилання 'тут' має занадто малий розмір шрифту (10px), що робить ціль для натискання меншою за 24x24 пікселі.",
      "fix": "Збільште розмір шрифту та додайте внутрішні відступи, щоб площа активної цілі була не менше 24x24 пікселів.",
      "severity": "moderate"
    },
    {
      "criterion": "3.3.2",
      "criterion_name": "Labels or Instructions",
      "level": "A",
      "element": "input[name='email'], input[name='pwd']",
      "issue": "Поля вводу мають лише placeholder, який зникає після початку введення тексту, що ускладнює розуміння форми.",
      "fix": "Додайте елементи <label> для кожного поля вводу.",
      "severity": "moderate"
    },
    {
      "criterion": "1.1.1",
      "criterion_name": "Non-text Content",
      "level": "A",
      "element": "img src='logo.png'",
      "issue": "Зображення логотипу не має альтернативного тексту (alt attribute).",
      "fix": "Додати атрибут alt='Назва банку' до тегу img.",
      "severity": "minor"
    }
  ],
  "priority_fixes": [
    "Замініть div.btn на <button type='button'>, щоб забезпечити доступність клавіатурі та семантичну коректність.",
    "Реалізуйте механізм продовження сесії перед автоматичним перенаправленням через 60 секунд.",
    "Додайте теги <label> для всіх полів вводу та пов'яжіть їх з ідентифікаторами полів.",
    "Збільште контрастність тексту кнопки Увійти до рівня 4.5:1.",
    "Додайте role='alert' до контейнера помилок, щоб скрінрідери сповіщали користувача про динамічні зміни."
  ],
  "conformance": "fails_A"
}
```
