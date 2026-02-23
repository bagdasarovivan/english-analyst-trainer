# app.py
from __future__ import annotations

import datetime
import streamlit as st

from db import (
    get_conn,
    ensure_db_ready,
    seed_if_empty,
    search_phrases,
    list_contexts,
    add_phrase,
    add_context,
    get_due_phrases,
    update_srs_after_review,
    record_session_event,
    get_stats_summary,
    get_reviews_timeseries,
)

from exercises import (
    build_warmup,
    build_context_exercise,
    build_production_task,
    evaluate_production,
)

st.set_page_config(
    page_title="Analyst English Trainer",
    page_icon="🧠",
    layout="centered",
)

# ---------- Init DB ----------
conn = get_conn()
ensure_db_ready(conn)
seed_if_empty(conn)

# ---------- UI ----------
st.title("🧠 Analyst English Trainer")
st.caption("Тренажёр рабочего английского для аналитика: контекст → формулировка → повторение (SRS).")

page = st.sidebar.radio(
    "Режим",
    ["Study (Daily Session)", "Library", "Add Content", "Stats"],
    index=0,
    key="sidebar_page",
)

def tag_badge(tag: str) -> str:
    return f"`{tag}`"

# ============================================================
# Study (Daily Session)
# ============================================================
if page == "Study (Daily Session)":
    st.subheader("Daily Session (10–15 минут)")
    st.write("Одна сессия = Warm-up → Context → Production → Review.")

    # ---- Init session state ----
    if "session" not in st.session_state:
        st.session_state.session = {
            "warmup_done": False,
            "context_done": False,
            "production_done": False,
            "review_done": False,
        }
        st.session_state.session_started_at = None

    # Controls
    colA, colB = st.columns([3, 1])
    with colA:
        start = st.button("▶️ Start Daily Session", use_container_width=True, key="start_daily")
    with colB:
        reset = st.button("Reset", use_container_width=True, key="reset_daily")

    if reset:
        # Full reset for daily flow + step objects
        for k in list(st.session_state.keys()):
            if k.startswith(("warmup_", "context_", "prod_", "review_")) or k in ("session", "session_started_at"):
                del st.session_state[k]
        st.rerun()

    if start and st.session_state.session_started_at is None:
        st.session_state.session_started_at = datetime.datetime.utcnow().isoformat()

    if st.session_state.session_started_at is None:
        st.info("Нажми **Start Daily Session**, чтобы начать.")
        st.stop()

    # ============================================================
    # STEP A) WARM-UP (show ONLY this until Next)
    # ============================================================
    if not st.session_state.session.get("warmup_done", False):
        st.markdown("### A) Warm-up")

        if "warmup_item" not in st.session_state:
            st.session_state.warmup_item = build_warmup(conn)
            st.session_state.warmup_checked = False

        warm = st.session_state.warmup_item

        st.write(f"**Phrase:** {warm['phrase']}")
        st.caption(warm.get("hint", ""))

        if warm.get("note_ru"):
            with st.expander("RU note (optional)"):
                st.write(warm["note_ru"])

        choice = st.radio(
            "Choose the best meaning:",
            warm["choices"],
            index=None,
            key="warmup_choice_radio",
        )

        if st.button("✅ Check answer", key="warmup_check_btn"):
            if choice is None:
                st.warning("Choose an option first.")
            else:
                ok = (choice == warm["answer"])
                st.session_state.warmup_checked = True

                if ok:
                    st.success("Correct ✅")
                else:
                    st.error("Incorrect ❌")
                    st.info(f"Correct answer: {warm['answer']}")

                record_session_event(conn, event_type="warmup", is_correct=1 if ok else 0)

        if st.session_state.get("warmup_checked", False):
            if st.button("Next →", key="warmup_next_btn"):
                st.session_state.session["warmup_done"] = True
                for k in ["warmup_item", "warmup_checked", "warmup_choice_radio"]:
                    if k in st.session_state:
                        del st.session_state[k]
                st.rerun()

        st.stop()

    # ============================================================
    # STEP B) CONTEXT (show ONLY this until Next)
    # ============================================================
    elif not st.session_state.session.get("context_done", False):
        st.markdown("### B) Context exercise")

        if "context_item" not in st.session_state:
            st.session_state.context_item = build_context_exercise(conn)
            st.session_state.context_checked = False

        ex = st.session_state.context_item

        st.write("**Mini-case:**")
        st.info(ex["text_masked"])

        if ex["kind"] == "cloze":
            user_fill = st.text_input("Fill the blank:", "", key="context_fill")

            if st.button("✅ Check answer", key="context_check_btn"):
                if not user_fill.strip():
                    st.warning("Type an answer first.")
                else:
                    ok = user_fill.strip().lower() == ex["answer"].strip().lower()
                    st.session_state.context_checked = True

                    if ok:
                        st.success("Correct ✅")
                    else:
                        st.error("Incorrect ❌")
                        st.info(f"Correct answer: {ex['answer']}")
                        st.caption(f"Hint: {ex['hint']}")

                    record_session_event(conn, event_type="context", is_correct=1 if ok else 0)

        else:
            choice = st.radio(
                "Choose the best option:",
                ex["choices"],
                index=None,
                key="context_choice_radio",
            )

            if st.button("✅ Check answer", key="context_check_btn"):
                if choice is None:
                    st.warning("Choose an option first.")
                else:
                    ok = (choice == ex["answer"])
                    st.session_state.context_checked = True

                    if ok:
                        st.success("Correct ✅")
                    else:
                        st.error("Incorrect ❌")
                        st.info(f"Correct answer: {ex['answer']}")
                        st.caption(f"Hint: {ex['hint']}")

                    record_session_event(conn, event_type="context", is_correct=1 if ok else 0)

        if st.session_state.get("context_checked", False):
            if st.button("Next →", key="context_next_btn"):
                st.session_state.session["context_done"] = True
                for k in ["context_item", "context_checked", "context_fill", "context_choice_radio"]:
                    if k in st.session_state:
                        del st.session_state[k]
                st.rerun()

        st.stop()

    # ============================================================
    # STEP C) PRODUCTION (show ONLY this until Next)
    # ============================================================
    elif not st.session_state.session.get("production_done", False):
        st.markdown("### C) Production task")

        if "prod_item" not in st.session_state:
            st.session_state.prod_item = build_production_task(conn)
            st.session_state.prod_checked = False

        task = st.session_state.prod_item

        st.write(f"**Prompt:** {task['prompt']}")
        st.caption("Напиши 2–6 предложений на английском (≈200+ символов).")

        answer = st.text_area(
            "Your answer (EN):",
            height=170,
            placeholder="Write your answer in English...",
            key="prod_text",
        )

        if st.button("✅ Submit", key="prod_submit_btn"):
            res = evaluate_production(answer, task)
            st.session_state.prod_checked = True

            if res["ok"]:
                st.success("Accepted ✅")
            else:
                st.warning("Needs improvement ⚠️")

            if res.get("issues"):
                st.markdown("**Issues:**")
                for it in res["issues"]:
                    st.write(f"- {it}")

            if res.get("suggested"):
                st.markdown("**Suggested improved version (template-based):**")
                st.code(res["suggested"])

            record_session_event(conn, event_type="production", is_correct=1 if res["ok"] else 0)

        if st.session_state.get("prod_checked", False):
            if st.button("Next →", key="prod_next_btn"):
                st.session_state.session["production_done"] = True
                for k in ["prod_item", "prod_checked", "prod_text"]:
                    if k in st.session_state:
                        del st.session_state[k]
                st.rerun()

        st.stop()

    # ============================================================
    # STEP D) REVIEW (SRS) (show ONLY this until finish)
    # ============================================================
    elif not st.session_state.session.get("review_done", False):
        st.markdown("### D) Review (SRS)")

        if "review_list" not in st.session_state:
            st.session_state.review_list = get_due_phrases(conn, limit=15)
            st.session_state.review_idx = 0

        due = st.session_state.review_list
        idx = st.session_state.review_idx

        if not due:
            st.success("На сегодня карточек к повторению нет ✅")
            st.session_state.session["review_done"] = True
            st.rerun()

        if idx >= len(due):
            st.success("Review завершён ✅")
            st.session_state.session["review_done"] = True
            for k in ["review_list", "review_idx"]:
                if k in st.session_state:
                    del st.session_state[k]
            st.rerun()

        card = due[idx]
        st.write(f"**{idx + 1}/{len(due)}**")
        st.write(f"Phrase: **{card['phrase_text']}**")

        with st.expander("Examples / Note"):
            for ex in [card.get("ex1"), card.get("ex2"), card.get("ex3")]:
                if ex:
                    st.write(f"- {ex}")
            if card.get("note"):
                st.caption(card["note"])

        st.text_input(
            "Коротко: что это значит / как бы ты использовал это в работе?",
            key=f"review_input_{idx}",
        )

        c1, c2 = st.columns(2)
        with c1:
            ok_btn = st.button("✅ I knew it", key=f"review_ok_{idx}")
        with c2:
            bad_btn = st.button("❌ I missed / unsure", key=f"review_bad_{idx}")

        if ok_btn or bad_btn:
            is_correct = 1 if ok_btn else 0
            update_srs_after_review(conn, phrase_id=card["phrase_id"], is_correct=is_correct)
            record_session_event(conn, event_type="review", is_correct=is_correct)
            st.session_state.review_idx += 1
            st.rerun()

        st.stop()

    # ============================================================
    # FINISH
    # ============================================================
    else:
        st.success("Сессия завершена ✅")
        st.write("Лучше остановиться на 10–15 минут в день: регулярность важнее марафона.")
        if st.button("Start a new session", key="start_new_session"):
            st.session_state.session = {
                "warmup_done": False,
                "context_done": False,
                "production_done": False,
                "review_done": False,
            }
            st.session_state.session_started_at = datetime.datetime.utcnow().isoformat()
            st.rerun()


# ============================================================
# Library
# ============================================================
elif page == "Library":
    st.subheader("Library")

    q = st.text_input("Поиск (фраза/пример/тег):", "", key="lib_q")
    tag = st.selectbox(
        "Тег:",
        ["(any)", "SQL", "AB test", "dashboards", "metrics", "comms", "data quality", "performance", "work_life"],
        index=0,
        key="lib_tag",
    )
    level = st.selectbox("Сложность:", ["(any)", "1", "2", "3", "4", "5"], index=0, key="lib_level")

    tag_val = None if tag == "(any)" else tag
    level_val = None if level == "(any)" else int(level)

    rows = search_phrases(conn, query=q, tag=tag_val, difficulty=level_val, limit=200)
    st.write(f"Найдено: **{len(rows)}**")

    for r in rows:
        st.markdown(f"**{r['phrase_text']}**  " + " ".join(tag_badge(t) for t in r["tags"].split(",") if t))
        if r.get("note"):
            st.caption(r["note"])
        exs = [r.get("ex1"), r.get("ex2"), r.get("ex3")]
        exs = [e for e in exs if e]
        if exs:
            st.write("Examples:")
            for e in exs:
                st.write(f"- {e}")
        st.divider()

    st.markdown("### Contexts")
    c_q = st.text_input("Поиск по контекстам:", "", key="ctx_q")
    ctx = list_contexts(conn, query=c_q, limit=50)
    for c in ctx:
        st.markdown(f"**{c['title']}**  " + " ".join(tag_badge(t) for t in c["tags"].split(",") if t))
        st.info(c["text"])
        st.divider()


# ============================================================
# Add Content
# ============================================================
elif page == "Add Content":
    st.subheader("Add Content")

    tab1, tab2 = st.tabs(["Add Phrase", "Add Context"])

    with tab1:
        st.markdown("### Add Phrase")
        phrase_text = st.text_input("Phrase (EN):", key="add_phrase_text")
        note = st.text_input("Short note (RU or EN):", key="add_phrase_note")
        tags = st.text_input("Tags (через запятую):", value="metrics", key="add_phrase_tags")
        difficulty = st.selectbox("Difficulty (1-5):", [1, 2, 3, 4, 5], index=1, key="add_phrase_diff")

        ex1 = st.text_input("Example 1:", key="add_phrase_ex1")
        ex2 = st.text_input("Example 2:", key="add_phrase_ex2")
        ex3 = st.text_input("Example 3:", key="add_phrase_ex3")

        if st.button("Add Phrase", key="add_phrase_btn"):
            if not phrase_text.strip():
                st.warning("Phrase is required.")
            else:
                add_phrase(
                    conn,
                    phrase_text.strip(),
                    note.strip(),
                    tags.strip(),
                    int(difficulty),
                    ex1.strip(),
                    ex2.strip(),
                    ex3.strip(),
                )
                st.success("Phrase added ✅")

    with tab2:
        st.markdown("### Add Context")
        title = st.text_input("Title:", key="add_ctx_title")
        text = st.text_area("Text (3–6 sentences):", height=180, key="add_ctx_text")
        tags = st.text_input("Tags (через запятую):", value="metrics,comms", key="add_ctx_tags")
        level = st.selectbox("Level (1-5):", [1, 2, 3, 4, 5], index=1, key="add_ctx_level")

        if st.button("Add Context", key="add_ctx_btn"):
            if not title.strip() or not text.strip():
                st.warning("Title and text are required.")
            else:
                add_context(conn, title.strip(), text.strip(), tags.strip(), int(level))
                st.success("Context added ✅")


# ============================================================
# Stats
# ============================================================
elif page == "Stats":
    st.subheader("Stats")

    s = get_stats_summary(conn)
    c1, c2, c3 = st.columns(3)
    c1.metric("Reviews today", s["reviews_today"])
    c2.metric("Accuracy (7d)", f"{s['accuracy_7d']:.0f}%")
    c3.metric("Streak (days)", s["streak_days"])

    ts = get_reviews_timeseries(conn, days=30)
    if ts:
        import pandas as pd
        df = pd.DataFrame(ts)
        df["day"] = pd.to_datetime(df["day"])
        st.line_chart(df.set_index("day")[["reviews"]])
    else:
        st.info("Пока нет данных. Пройди пару сессий.")