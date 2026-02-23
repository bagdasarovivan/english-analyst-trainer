# Analyst English Trainer 

Локальный тренажёр английского для работы аналитиком данных:
**контекст → формулировка → повторение (SRS)**.

## 1) Установка

Требуется Python 3.11+.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

## 2) Запуск

```bash
streamlit run app.py
```

При первом запуске создастся SQLite база `english_trainer.db` и автоматически засеется контентом.

## 3) Как добавить свой контент

Открой вкладку **Add Content**:
- **Add Phrase**: добавь рабочие фразы/чанки (лучше с примерами и тегами).
- **Add Context**: добавь мини-кейсы (3–6 предложений), по которым будут упражнения.

## 4) Где лежит база

По умолчанию: `english_trainer.db` рядом с файлами проекта.

Можно задать путь через переменную окружения:

```bash
# Windows (PowerShell)
$env:AET_DB_PATH="C:\path\to\my.db"

# macOS/Linux
export AET_DB_PATH="/path/to/my.db"
```

## 5) Что тренирует приложение

- **Warm-up**: смысл/употребление фразы в рабочем контексте
- **Context**: вставки (cloze) и выбор формулировки в мини-кейсе
- **Production**: короткий письменный ответ на рабочий вопрос
- **Review**: интервальные повторения (SRS)

> Важно: это офлайн MVP без внешних API. Проверка production — правилами и чеклистом.


## GUI launcher (без консоли)

### Windows
1) Первый раз запусти `setup_windows.bat` (создаст `.venv` и установит зависимости).
2) Потом запускай GUI двойным кликом по `start_gui_windows.vbs`.

### macOS / Linux
```bash
chmod +x start_gui_unix.sh
./start_gui_unix.sh
```

В GUI можно нажать **Install/Update** (при необходимости), затем **Start app** и **Open in browser**.


## Расширение базы (больше фраз и контекстов)

При каждом запуске приложение безопасно расширяет базу до ~520 фраз и ~160 контекстов (если у тебя было меньше). Прогресс SRS сохраняется.
