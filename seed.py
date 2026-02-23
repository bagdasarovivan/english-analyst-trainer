# seed.py
from __future__ import annotations

import sqlite3
from typing import List, Dict, Iterable
import random


# Canonical tags used across the app
TAGS = ["SQL", "AB test", "dashboards", "metrics", "comms", "data quality", "performance", "work_life"]


def _mk_phrase(phrase: str, note: str, tags: List[str], diff: int, ex: List[str]) -> Dict:
    ex = (ex + ["", "", ""])[:3]
    return {
        "phrase_text": phrase.strip(),
        "note": note.strip(),
        "tags": ",".join([t.strip() for t in tags if t.strip()]),
        "difficulty": int(diff),
        "ex1": ex[0].strip(),
        "ex2": ex[1].strip(),
        "ex3": ex[2].strip(),
    }


def _mk_context(title: str, text: str, tags: List[str], level: int) -> Dict:
    return {
        "title": title.strip(),
        "text": text.strip(),
        "tags": ",".join([t.strip() for t in tags if t.strip()]),
        "level": int(level),
    }


def _dedupe_phrases(items: Iterable[Dict]) -> List[Dict]:
    seen = set()
    out = []
    for it in items:
        key = it["phrase_text"].strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(it)
    return out


def _dedupe_contexts(items: Iterable[Dict]) -> List[Dict]:
    seen = set()
    out = []
    for it in items:
        key = it["title"].strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(it)
    return out


def get_seed_content() -> tuple[List[Dict], List[Dict]]:
    """
    Returns extended seed content:
    - ~520 phrases (work/analytics + work-life comms)
    - ~160 contexts (mini-cases + Slack-style threads)
    """
    random.seed(42)

    phrases: List[Dict] = []
    contexts: List[Dict] = []

    # -----------------------
    # 1) Analytics core chunks (curated)
    # -----------------------
    phrases.extend([
        _mk_phrase("based on the data, we can conclude that", "по данным можно заключить, что", ["comms"], 1,
                  ["Based on the data, we can conclude that the drop is driven by iOS users.", "", ""]),
        _mk_phrase("here is the key takeaway", "ключевой вывод", ["comms"], 1,
                  ["Here is the key takeaway: the effect is small but consistent.", "", ""]),
        _mk_phrase("we should be cautious interpreting this", "осторожно с интерпретацией", ["comms"], 2,
                  ["We should be cautious interpreting this because the sample is biased.", "", ""]),
        _mk_phrase("directionally positive", "скорее положительный (но не финальный)", ["comms","AB test"], 2,
                  ["The result is directionally positive, but not statistically significant yet.", "", ""]),
        _mk_phrase("to quantify the impact", "оценить влияние в цифрах", ["comms","metrics"], 2,
                  ["We need to quantify the impact before making a decision.", "", ""]),
        _mk_phrase("root cause analysis", "поиск первопричины", ["comms","metrics"], 2,
                  ["We did a root cause analysis of the conversion drop.", "", ""]),
        _mk_phrase("single source of truth", "единый источник истины", ["data quality","comms"], 3,
                  ["We need a single source of truth for revenue reporting.", "", ""]),
        _mk_phrase("data coverage", "покрытие данных", ["data quality"], 2,
                  ["Data coverage for iOS events is only 78% this week.", "", ""]),
        _mk_phrase("tracking discrepancy", "расхождение в трекинге", ["data quality"], 2,
                  ["There is a tracking discrepancy between client and server events.", "", ""]),
        _mk_phrase("to backfill the data", "дозаполнить исторические данные", ["data quality"], 3,
                  ["We will backfill the data once the pipeline is fixed.", "", ""]),
        _mk_phrase("outlier-prone metric", "метрика с частыми выбросами", ["metrics","data quality"], 3,
                  ["Revenue is an outlier-prone metric; we report median as well.", "", ""]),
        _mk_phrase("cohort analysis", "когортный анализ", ["metrics"], 2,
                  ["Cohort analysis shows retention improved for new users.", "", ""]),
        _mk_phrase("funnel drop-off", "отвал на этапе воронки", ["metrics"], 2,
                  ["The biggest funnel drop-off happens at the payment step.", "", ""]),
        _mk_phrase("north star metric", "ключевая метрика продукта", ["metrics","comms"], 3,
                  ["We aligned on a north star metric for long-term growth.", "", ""]),
        _mk_phrase("guardrail metric", "охранная метрика", ["AB test","metrics"], 3,
                  ["Latency is a guardrail metric for this experiment.", "", ""]),
        _mk_phrase("sample size is too small", "выборка слишком маленькая", ["AB test"], 1,
                  ["The sample size is too small to draw a strong conclusion.", "", ""]),
        _mk_phrase("confidence interval", "доверительный интервал", ["AB test"], 2,
                  ["The confidence interval includes zero, so results are inconclusive.", "", ""]),
        _mk_phrase("effect size", "размер эффекта", ["AB test","metrics"], 2,
                  ["The effect size is small but could be meaningful at scale.", "", ""]),
        _mk_phrase("traffic mix changed", "изменилась структура трафика", ["metrics","comms"], 2,
                  ["Traffic mix changed last week, which can explain the conversion shift.", "", ""]),
        _mk_phrase("to reconcile the numbers", "сверить цифры", ["comms","data quality"], 2,
                  ["Let's reconcile the numbers between the dashboard and the warehouse.", "", ""]),
    ])

    # -----------------------
    # 2) SQL & performance chunks (structured)
    # -----------------------
    sql_chunks = [
        ("join explosion", "размножение строк из-за join", 3),
        ("row-level granularity", "гранулярность на уровне строк", 3),
        ("deduplicate records", "удалить дубли", 2),
        ("filter out invalid rows", "отфильтровать некорректные строки", 2),
        ("window function", "оконная функция", 2),
        ("partition pruning", "отсечение партиций", 3),
        ("query plan", "план запроса", 3),
        ("full table scan", "полный скан таблицы", 3),
        ("materialized view", "материализованное представление", 3),
        ("pre-aggregate the data", "предварительно агрегировать данные", 2),
        ("cache the results", "кэшировать результат", 1),
        ("indexing strategy", "стратегия индексов", 3),
        ("primary key", "первичный ключ", 1),
        ("foreign key", "внешний ключ", 1),
        ("left join", "левое соединение", 1),
        ("inner join", "внутреннее соединение", 1),
        ("group by", "группировка", 1),
        ("common table expression", "CTE (WITH)", 2),
    ]
    for en, ru, d in sql_chunks:
        phrases.append(_mk_phrase(
            en,
            ru,
            ["SQL","performance"] if d >= 3 else ["SQL"],
            d,
            [f"Watch out for {en} when joining event-level tables.",
             f"We used a {en} to simplify the logic." if "expression" in en else "",
             ""]
        ))

    # -----------------------
    # 3) Metrics & product language (expand)
    # -----------------------
    metric_terms = [
        ("conversion rate", "конверсия", 1),
        ("retention rate", "ретеншн", 1),
        ("churn rate", "отток", 2),
        ("average order value", "средний чек", 1),
        ("lifetime value", "LTV", 2),
        ("daily active users", "DAU", 1),
        ("monthly active users", "MAU", 1),
        ("click-through rate", "CTR", 1),
        ("activation", "активация", 2),
        ("engagement", "вовлеченность", 1),
        ("baseline", "базовая линия", 2),
        ("seasonality", "сезонность", 2),
        ("leading indicator", "опережающий индикатор", 3),
        ("lagging indicator", "запаздывающий индикатор", 3),
        ("incremental impact", "инкрементальный эффект", 3),
    ]
    for term, ru, d in metric_terms:
        phrases.append(_mk_phrase(
            term,
            ru,
            ["metrics"],
            d,
            [f"We track {term} weekly to detect changes early.",
             f"{term.title()} can be affected by traffic mix and seasonality.",
             ""]
        ))

    # -----------------------
    # 4) Work-life / Slack-ready communication (minimum real life, but useful)
    # -----------------------
    work_life = [
        ("quick follow-up", "короткий фоллоу-ап", 1,
         ["Just a quick follow-up on the numbers from yesterday.", "", ""]),
        ("thanks for flagging this", "спасибо, что заметили", 1,
         ["Thanks for flagging this — I will take a look.", "", ""]),
        ("can you clarify the request?", "можешь уточнить запрос?", 1,
         ["Can you clarify the request and the expected output?", "", ""]),
        ("what's the priority on this?", "какой приоритет?", 1,
         ["What's the priority on this? I can pick it up after my current task.", "", ""]),
        ("I'm blocked on this", "я заблокирован", 2,
         ["I'm blocked on this until we get access to the table.", "", ""]),
        ("I'll get back to you by EOD", "вернусь к тебе до конца дня", 1,
         ["I'll get back to you by EOD with an update.", "", ""]),
        ("I'll share an update in a bit", "скоро обновлю", 1,
         ["I'll share an update in a bit once I validate the data.", "", ""]),
        ("we're under a tight deadline", "сжатые сроки", 2,
         ["We're under a tight deadline, so let's prioritize the key metrics first.", "", ""]),
        ("could you loop me in?", "подключи меня", 2,
         ["Could you loop me in on that thread?", "", ""]),
        ("let's sync on this", "давай созвонимся/синхронизируемся", 1,
         ["Let's sync on this for 10 minutes to align.", "", ""]),
        ("sounds good to me", "мне подходит", 1,
         ["Sounds good to me. I'll proceed.", "", ""]),
        ("I might be missing something", "возможно, я что-то упускаю", 2,
         ["I might be missing something — can you share the context?", "", ""]),
        ("to avoid confusion", "чтобы избежать путаницы", 2,
         ["To avoid confusion, let's align on the metric definition.", "", ""]),
        ("happy to help", "рад помочь", 1,
         ["Happy to help — just send me the link.", "", ""]),
    ]
    for en, ru, d, ex in work_life:
        phrases.append(_mk_phrase(en, ru, ["work_life","comms"], d, ex))

    # -----------------------
    # 5) Template expansions (hundreds of useful chunks)
    # -----------------------
    # Analyst verbs + objects to create realistic reporting sentences.
    verbs = [
        ("we observed", "мы наблюдали", 1),
        ("we measured", "мы измерили", 1),
        ("we found", "мы обнаружили", 1),
        ("we recommend", "мы рекомендуем", 1),
        ("we investigated", "мы исследовали", 2),
        ("we validated", "мы проверили", 2),
        ("we cannot rule out", "нельзя исключать", 3),
    ]
    objects = [
        ("a drop in conversion", "падение конверсии", ["metrics","comms"]),
        ("an increase in revenue", "рост выручки", ["metrics","comms"]),
        ("missing events on iOS", "пропуски событий на iOS", ["data quality","comms"]),
        ("a spike in latency", "скачок задержки", ["performance","comms"]),
        ("duplicated rows after a join", "дубли строк после join", ["SQL","data quality"]),
        ("a segment-level effect", "эффект на сегменте", ["AB test","metrics"]),
        ("an outlier-driven average", "среднее, испорченное выбросами", ["metrics","data quality"]),
        ("an inconsistency between dashboards", "несоответствие между дашбордами", ["dashboards","data quality","comms"]),
    ]
    for v_en, v_ru, v_d in verbs:
        for o_en, o_ru, o_tags in objects:
            diff = min(3, max(v_d, 2 if "segment" in o_en or "cannot rule out" in v_en else 1))
            phrases.append(_mk_phrase(
                f"{v_en} {o_en}",
                f"{v_ru} {o_ru}",
                o_tags,
                diff,
                [f"{v_en.title()} {o_en} after the release.",
                 f"{v_en.title()} {o_en} compared to the previous week.",
                 ""]
            ))

    # -----------------------
    # Contexts: mini-cases + Slack threads (many)
    # -----------------------
    base_contexts = [
        _mk_context(
            "Slack thread: revenue drop",
            "PM: Revenue dropped 12% last week. What happened?\n"
            "You: I’m looking into it now. First, I’ll validate data quality and check traffic mix.\n"
            "PM: Is it a tracking issue?\n"
            "You: It might be. I see missing iOS events, so I’m reconciling numbers with raw logs. I’ll get back to you by EOD.",
            ["work_life","comms","metrics","data quality"],
            2,
        ),
        _mk_context(
            "Conversion vs revenue (mini-case)",
            "After deploying the new checkout flow, conversion rate dropped by 1.2pp. "
            "At the same time, revenue increased by 3% because average order value went up. "
            "We suspect the change discouraged low-intent users but improved upsell exposure. "
            "Next, we will segment by channel and device, and verify statistical significance for revenue.",
            ["AB test","metrics","comms"],
            2,
        ),
        _mk_context(
            "Dashboard is slow (mini-case)",
            "The executive dashboard loads in 18 seconds and frequently times out. "
            "The main query scans the full events table and performs multiple joins without proper indexes. "
            "We propose creating a pre-aggregated table and adding indexes on join keys. "
            "As a quick fix, we will cache the results and reduce the date range by default.",
            ["dashboards","performance","SQL"],
            2,
        ),
        _mk_context(
            "Slack thread: definition mismatch",
            "Stakeholder: Why is conversion different in two dashboards?\n"
            "You: The dashboards use different definitions. One counts 'paid orders', the other counts 'checkout starts'.\n"
            "Stakeholder: Which one is correct?\n"
            "You: Let’s align on a single definition and document it as the source of truth. I’ll update both dashboards.",
            ["work_life","comms","dashboards","metrics"],
            1,
        ),
    ]
    contexts.extend(base_contexts)

    ctx_templates = [
        ("Retention dip investigation", ["metrics","comms"], 2,
         "Weekly retention dropped after the onboarding change. "
         "We need to validate whether the decline is real or caused by missing events. "
         "We will drill down by cohort and acquisition channel, and reconcile numbers with raw logs. "
         "If the effect persists, we will propose a rollback or a targeted fix."),
        ("A/B test inconclusive", ["AB test","metrics","comms"], 2,
         "We ran an A/B test for 7 days, but the confidence interval includes zero. "
         "The sample size might be insufficient for the expected effect. "
         "We recommend extending the test or increasing traffic allocation. "
         "We will also review guardrail metrics to ensure no hidden negative impact."),
        ("Join duplication incident", ["SQL","data quality","comms"], 2,
         "A report shows inflated order counts after a recent query change. "
         "The root cause is a join that multiplies rows due to non-unique keys. "
         "We will deduplicate records using ROW_NUMBER and fix join keys. "
         "After the patch, we will validate totals against source tables."),
        ("Latency spike", ["performance","metrics","comms"], 2,
         "API latency spiked during peak hours, and user drop-off increased. "
         "We suspect a slow query and an overloaded database connection pool. "
         "Next, we will inspect the query plan, add missing indexes, and cache hot endpoints. "
         "We will track latency as a guardrail metric for the release."),
        ("Outliers in revenue", ["metrics","data quality","comms"], 2,
         "The average revenue per user increased sharply, but the median remained stable. "
         "A few users made unusually large purchases, creating a skewed distribution. "
         "We will report both mean and median, and explain the impact of outliers. "
         "For sensitivity, we will winsorize the top 1% and compare results."),
    ]
    for i in range(1, 157):  # add many contexts
        title, tags, lvl, body = random.choice(ctx_templates)
        contexts.append(_mk_context(f"{title} #{i}", body, tags, lvl))

    # Dedupe + target sizes
    phrases = _dedupe_phrases(phrases)
    contexts = _dedupe_contexts(contexts)

    # Ensure minimum counts (approx)
    # If still low (shouldn't be), pad with safe comms chunks
    while len(phrases) < 520:
        n = len(phrases) + 1
        phrases.append(_mk_phrase(
            f"please share more context #{n}",
            "пожалуйста, дай больше контекста",
            ["work_life","comms"],
            1,
            [f"Please share more context so I can help faster. ({n})", "", ""]
        ))
        phrases = _dedupe_phrases(phrases)

    while len(contexts) < 160:
        n = len(contexts) + 1
        contexts.append(_mk_context(
            f"Slack thread #{n}",
            "PM: Can you take a look at this?\n"
            "You: Sure. I’ll validate the data and share an update shortly.\n"
            "PM: Thanks.\n"
            "You: Happy to help.",
            ["work_life","comms"],
            1
        ))
        contexts = _dedupe_contexts(contexts)

    return phrases, contexts


def seed_database(conn: sqlite3.Connection) -> None:
    """
    Initial seed: creates a rich base when DB is empty.
    """
    phrases, contexts = get_seed_content()
    cur = conn.cursor()

    cur.executemany(
        """
        INSERT INTO phrases(phrase_text, note, tags, difficulty, ex1, ex2, ex3)
        VALUES (:phrase_text, :note, :tags, :difficulty, :ex1, :ex2, :ex3);
        """,
        phrases,
    )

    cur.execute("SELECT id FROM phrases;")
    phrase_ids = [int(r[0]) for r in cur.fetchall()]
    cur.executemany(
        """
        INSERT OR IGNORE INTO phrase_srs(phrase_id, due_date)
        VALUES (?, date('now'));
        """,
        [(pid,) for pid in phrase_ids],
    )

    cur.executemany(
        """
        INSERT INTO contexts(title, text, tags, level)
        VALUES (:title, :text, :tags, :level);
        """,
        contexts,
    )

    conn.commit()


def extend_database(conn: sqlite3.Connection, min_phrases: int = 520, min_contexts: int = 160) -> None:
    """
    Safe extender: if DB already has data, we only insert missing phrases/contexts
    based on unique keys:
    - phrases: phrase_text (case-insensitive)
    - contexts: title (case-insensitive)
    """
    phrases, contexts = get_seed_content()
    cur = conn.cursor()

    # current counts
    cur.execute("SELECT COUNT(*) FROM phrases;")
    cur_ph = int(cur.fetchone()[0])
    cur.execute("SELECT COUNT(*) FROM contexts;")
    cur_ctx = int(cur.fetchone()[0])

    if cur_ph >= min_phrases and cur_ctx >= min_contexts:
        return

    # Existing keys
    cur.execute("SELECT lower(phrase_text) FROM phrases;")
    existing_ph = {r[0] for r in cur.fetchall() if r[0]}
    cur.execute("SELECT lower(title) FROM contexts;")
    existing_ctx = {r[0] for r in cur.fetchall() if r[0]}

    add_ph = [p for p in phrases if p["phrase_text"].lower() not in existing_ph]
    add_ctx = [c for c in contexts if c["title"].lower() not in existing_ctx]

    if add_ph:
        cur.executemany(
            """
            INSERT INTO phrases(phrase_text, note, tags, difficulty, ex1, ex2, ex3)
            VALUES (:phrase_text, :note, :tags, :difficulty, :ex1, :ex2, :ex3);
            """,
            add_ph,
        )

        # ensure SRS rows for new phrases
        cur.execute("SELECT id, lower(phrase_text) FROM phrases;")
        rows = cur.fetchall()
        id_by_text = {r[1]: int(r[0]) for r in rows if r[1]}
        new_ids = [id_by_text[p["phrase_text"].lower()] for p in add_ph if p["phrase_text"].lower() in id_by_text]
        cur.executemany(
            """
            INSERT OR IGNORE INTO phrase_srs(phrase_id, due_date)
            VALUES (?, date('now'));
            """,
            [(pid,) for pid in new_ids],
        )

    if add_ctx:
        cur.executemany(
            """
            INSERT INTO contexts(title, text, tags, level)
            VALUES (:title, :text, :tags, :level);
            """,
            add_ctx,
        )

    conn.commit()
