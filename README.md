# Блогикум. Часть 3. Формы

В проекте работают регистрация, профили, публикации с изображениями и отложенной датой, комментарии и пагинация. Письма для восстановления пароля сохраняются локально в `blogicum/sent_emails/`.

Используйте Python 3.12 и зависимости из `requirements.txt` (Django 5.1.1). Создайте окружение: `python3.12 -m venv venv` на macOS/Linux или `py -3.12 -m venv venv` на Windows. После активации проверьте `python --version` и выполните `python -m pip install -r requirements.txt`.

Перед запуском выполните `python blogicum/manage.py migrate`. При желании загрузите фикстуры: `python blogicum/manage.py loaddata db.json`. Запуск проекта: `python blogicum/manage.py runserver`.

Команда `python -m pytest` запускает тесты третьей части.
