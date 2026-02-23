# exercises.py
from __future__ import annotations

import re
from typing import Dict, Any, List
import random

from db import get_random_phrase, get_random_context, search_phrases


COMMON_DISTRACTORS = [
    "Used to describe a very casual conversation with friends.",
    "Means the exact opposite in a technical context.",
    "A phrase about personal feelings rather than data.",
    "A way to say something is beautiful, not useful.",
]

def _split_tags(tags: str) -> List[str]:
    return [t.strip() for t in (tags or "").split(",") if t.strip()]


def build_warmup(conn) -> Dict[str, Any]:
    p = get_random_phrase(conn, 1, 3)

    phrase = re.sub(r"\s+#\d+$", "", (p.get("phrase_text") or "")).strip()
    tags = _split_tags(p.get("tags", ""))
    note_ru = (p.get("note") or "").strip()

    def meaning_en() -> str:
        pl = phrase.lower()

        if pl.startswith("please share more context"):
            return "A polite way to ask for additional information before proceeding."

        if pl.startswith("based on the data"):
            return "Used to introduce a conclusion derived from analysis."

        if "statistically significant" in pl:
            return "Means the observed difference is unlikely due to random chance."

        if "confidence interval" in pl:
            return "A range that likely contains the true value."

        if "left join" in pl:
            return "A SQL join that keeps all rows from the left table."

        if "outlier" in pl:
            return "An extreme value that can distort averages and conclusions."

        if "SQL" in tags:
            return "A technical term used in database queries."

        if "metrics" in tags:
            return "A phrase used to describe business or product metrics."

        if "comms" in tags:
            return "A professional communication phrase used in workplace discussions."

        return "A work-related phrase used in data analytics communication."

    correct = meaning_en()

    distractors = [
        "Used to describe a casual conversation with friends.",
        "Means the opposite in a technical context.",
        "A phrase about personal emotions rather than evidence.",
        "A way to compliment someone, not related to analysis.",
    ]

    choices = random.sample(distractors, k=3) + [correct]
    random.shuffle(choices)

    hint = "Think in an analyst context (metrics, data, experiments, stakeholders)."

    return {
        "phrase_id": p["id"],
        "phrase": phrase,
        "answer": correct,
        "choices": choices,
        "hint": hint,
        "note_ru": note_ru,
    }


def build_context_exercise(conn) -> Dict[str, Any]:
    """
    Context exercise:
    - pick a context
    - pick a phrase with overlapping tag
    - mask a phrase-related keyword in the context (cloze) or offer MCQ
    """
    ctx = get_random_context(conn, 1, 3)
    tags = _split_tags(ctx.get("tags", "")) or ["metrics"]

    # Get candidate phrases by tag
    tag = random.choice(tags)
    candidates = search_phrases(conn, query="", tag=tag, difficulty=None, limit=60)
    if not candidates:
        candidates = search_phrases(conn, query="", tag=None, difficulty=None, limit=80)

    target = random.choice(candidates)
    phrase = target["phrase_text"]
    note = target.get("note") or ""

    # Choose kind
    kind = random.choice(["cloze", "mcq"])

    # Simple masking: replace key word in phrase or a relevant term in context
    # We'll try to use a short "key" from phrase (1-2 important words)
    words = [w for w in re.findall(r"[A-Za-z]+", phrase) if len(w) > 3]
    key = random.choice(words) if words else phrase.split()[0]

    # If key not in context, just mask a generic slot and ask MCQ
    text = ctx["text"].strip()
    if key.lower() in text.lower() and kind == "cloze":
        # mask first occurrence (case-insensitive)
        pattern = re.compile(re.escape(key), re.IGNORECASE)
        text_masked = pattern.sub("_____", text, count=1)
        answer = key
        hint = note or "Подумай: какое слово лучше всего подходит в эту мысль?"
        return {
            "kind": "cloze",
            "text_masked": text_masked,
            "answer": answer,
            "hint": hint,
            "meta": {"ctx_id": ctx["id"], "phrase_id": target["id"], "tag": tag},
        }

    # MCQ: mask a placeholder and provide phrase options
    # We'll insert a placeholder at a sensible place (after first sentence).
    sentences = re.split(r"(?<=[.!?])\s+", text)
    if len(sentences) >= 2:
        sentences[1] = sentences[1] + " (_____)"
        text_masked = " ".join(sentences)
    else:
        text_masked = text + " (_____)"

    # choices include target phrase + 3 others
    def clean_phrase(text: str) -> str:
        return re.sub(r"\s+#\d+$", "", text).strip()

    phrase_clean = clean_phrase(phrase)

    others = [
        clean_phrase(c["phrase_text"])
        for c in random.sample(candidates, k=min(20, len(candidates)))
        if c["id"] != target["id"]
    ]
    others = list(dict.fromkeys(others))

    others = [o for o in others if o != phrase_clean]

    distract = others[:3]

    choices = distract + [phrase_clean]
    random.shuffle(choices)

    hint = note or "Ищи фразу, которая логично подходит к тексту и звучит как рабочая речь аналитика."
    return {
        "kind": "mcq",
        "text_masked": text_masked,
        "choices": choices,
        "answer": phrase_clean,
        "hint": hint,
        "meta": {"ctx_id": ctx["id"], "phrase_id": target["id"], "tag": tag},
    }


PROD_TEMPLATES = [
    {
        "prompt": "Explain why LEFT JOIN can be safer when working with incomplete datasets.",
        "keywords": ["left join", "incomplete", "preserve", "rows"],
        "skeleton": "LEFT JOIN preserves all rows from the left table, even when the right table has missing matches. This is safer with incomplete datasets because you avoid dropping entities silently. It makes gaps visible (NULLs) and helps you quantify missing coverage before making decisions."
    },
    {
        "prompt": "You ran an A/B test and the conversion rate dropped, but revenue increased. Explain a possible reason and what you would check next.",
        "keywords": ["a/b", "conversion", "revenue", "average order value", "segment"],
        "skeleton": "A possible explanation is that the change reduced the number of buyers (lower conversion) but increased average order value, so total revenue went up. Next, I would check segment-level effects, traffic mix, and whether the uplift is statistically significant for revenue. I would also review guardrail metrics and data quality."
    },
    {
        "prompt": "Describe how you would handle outliers in a metric before presenting results to stakeholders.",
        "keywords": ["outliers", "distribution", "median", "winsorize", "stakeholders"],
        "skeleton": "First I would inspect the distribution and identify the source of outliers (data errors vs real behavior). Depending on the context, I might use robust statistics (median, trimmed mean) or winsorize extreme values. I would document the approach and show stakeholders how sensitive the result is to outliers."
    },
    {
        "prompt": "Your dashboard is slow. Explain two common reasons and one quick fix.",
        "keywords": ["dashboard", "slow", "query", "index", "aggregation", "cache"],
        "skeleton": "Dashboards are often slow because underlying queries scan too much data or join large tables without proper indexes. Another reason is doing heavy aggregations on the fly instead of pre-aggregating. A quick fix is to cache results or create a summarized table/materialized view for the most-used charts."
    },
]


def build_production_task(conn) -> Dict[str, Any]:
    # choose a prompt (could be weighted by user's weak tags later)
    return random.choice(PROD_TEMPLATES)


COMMON_MISTAKE_PATTERNS = [
    (re.compile(r"\bdepend of\b", re.IGNORECASE), "Use **depend on**, not *depend of*."),
    (re.compile(r"\binformations\b", re.IGNORECASE), "In English it's usually **information** (uncountable), not *informations*."),
    (re.compile(r"\bdiscuss about\b", re.IGNORECASE), "Use **discuss** + object (no *about*): *discuss the results*."),
    (re.compile(r"\bstatistical significant\b", re.IGNORECASE), "Correct form: **statistically significant**."),
]


def evaluate_production(text: str, task: Dict[str, Any]) -> Dict[str, Any]:
    raw = (text or "").strip()
    issues: List[str] = []

    # length check
    if len(raw) < 200:
        issues.append("Too short: aim for ~200+ characters (2–6 sentences).")
    if len(raw) > 1200:
        issues.append("Too long for this drill: keep it concise (<= 1200 chars).")

    low = raw.lower()

    # keyword check (soft)
    missing = []
    for kw in task.get("keywords", []):
        if kw.lower() not in low:
            missing.append(kw)
    if len(task.get("keywords", [])) >= 3 and len(missing) >= 2:
        issues.append(f"Missing key terms: {', '.join(missing[:4])} (not mandatory, but helps focus).")

    # common mistakes
    for pat, msg in COMMON_MISTAKE_PATTERNS:
        if pat.search(raw):
            issues.append(msg)

    ok = len([x for x in issues if x.startswith("Too") or x.startswith("Missing")]) == 0 and len(raw) >= 200

    # suggested template-based improved version
    suggested = task.get("skeleton", "")
    return {"ok": ok, "issues": issues, "suggested": suggested}
