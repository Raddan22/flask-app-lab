# Самостійна робота — соціальна мережа
Основа: наданий lab9.zip. Збережено Bootstrap 5, світлі картки, темну навігацію, сині кнопки, існуючі маршрути та моделі. REST API не використовується.

## Windows PowerShell
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m flask --app run:app db upgrade
python -m flask --app run:app run --debug --port 8080
```
Відкрити http://127.0.0.1:8080/post. Зареєструвати два акаунти. Для адміністратора: `python -m flask --app run:app make-admin USERNAME`.
База не включена, міграції створюють чисту базу. Для перенесення існуючих даних зробіть резервну копію instance/data.sqlite, скопіюйте її перед db upgrade.

## Email
У локальному .env задайте SMTP_HOST, SMTP_PORT (587), SMTP_FROM, SMTP_USER, SMTP_PASSWORD, SECRET_KEY. Сповіщення про підписку та коментар. Без SMTP застосунок працює без надсилання листів. Не публікуйте .env.

## Перевірка
`python -m unittest discover -s tests -v`
Перевірити створення поста, теги, зображення, форматування Markdown, лайк/скасування, коментарі, підписку, стрічку, пошук, пагінацію, заборону редагування чужого поста та доступ до адмін-панелі. Синтаксис перевірено; запуск Flask та міграцій у середовищі підготовки не перевірено через відсутні залежності та недоступний PyPI.

Для Git створіть нову гілку Lab10 у власному репозиторії та перенесіть файли. Не додавайте .venv, .env, instance, __pycache__.
