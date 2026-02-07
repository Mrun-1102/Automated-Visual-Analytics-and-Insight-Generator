# =========================================================
# insight_pipeline.py  (FINAL – MERGED & STABLE)
# =========================================================

import os
import json
import re
import hashlib
import datetime
import torch
import ollama

from transformers import (
    pipeline,
    AutoTokenizer,
    AutoModelForSequenceClassification
)

from preprocess_text import preprocess_text

from sqlalchemy import (
    create_engine, MetaData, Table,
    Column, Integer, Text, DateTime, String
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.exc import IntegrityError
from sqlalchemy.sql import select

# =========================================================
# DATABASE CONFIG
# =========================================================

DATABASE_URL_RAW = os.getenv(
    "DATABASE_URL_RAW",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/raw_db"
)

DATABASE_URL_INSIGHTS = os.getenv(
    "DATABASE_URL_INSIGHTS",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/insights_db"
)

# =========================================================
# SENTIMENT MODEL (CUDA SAFE)
# =========================================================

SENTIMENT_MODEL = "distilbert-base-uncased-finetuned-sst-2-english"

tokenizer = AutoTokenizer.from_pretrained(SENTIMENT_MODEL)
model = AutoModelForSequenceClassification.from_pretrained(SENTIMENT_MODEL)

device = 0 if torch.cuda.is_available() else -1

sentiment_analyzer = pipeline(
    "sentiment-analysis",
    model=model,
    tokenizer=tokenizer,
    device=device
)

# =========================================================
# DATABASE SETUP
# =========================================================

engine_raw = create_engine(DATABASE_URL_RAW)
engine_insights = create_engine(DATABASE_URL_INSIGHTS)

meta_raw = MetaData()
meta_insights = MetaData()

raw_inputs = Table(
    "raw_inputs", meta_raw,
    Column("id", Integer, primary_key=True),
    Column("text", Text, nullable=False),
    Column("paragraph_hash", String(64), unique=True),
    Column("created_at", DateTime, default=datetime.datetime.utcnow)
)

insights = Table(
    "insights", meta_insights,
    Column("id", Integer, primary_key=True),
    Column("paragraph_hash", String(64), unique=True),
    Column("result", JSONB),
    Column("created_at", DateTime, default=datetime.datetime.utcnow)
)

meta_raw.create_all(engine_raw)
meta_insights.create_all(engine_insights)

# =========================================================
# UI‑LOCKED SCHEMA (DO NOT CHANGE)
# =========================================================

COMBINED_SCHEMA = {
    "summary": {
        "short_summary": "",
        "detailed_summary": "",
        "key_points": []
    },
    "main_topic": "",
    "entities": {
        "persons": [],
        "organizations": [],
        "locations": [],
        "concepts": [],
        "custom_key_value_entities": []
    },
    "entity_counts": {
        "persons": 0,
        "organizations": 0,
        "locations": 0,
        "custom_key_value_entities": 0
    },
    "events": [],
    "relationships": [],
    "claims": [],
    "categories": [],
    "numeric_metrics": [],
    "timeline": [],
    "sentiment": {
        "sentiment": "",
        "sentiment_words": [],
        "sentiment_confidence": 0.0,
        "sentiment_score": 0.0
    },
    "visualization_suggestions": [],
    "metadata": {
        "processed_at": "",
        "model_version": "",
        "token_usage": 0,
        "confidence_overall": 0.0
    }
}

# =========================================================
# HELPERS
# =========================================================

def get_hash(text: str) -> str:
    return hashlib.md5(text.encode()).hexdigest()

def enforce_schema(schema: dict, incoming: dict) -> dict:
    incoming = incoming or {}
    final = {}
    for key, default in schema.items():
        final[key] = incoming.get(key, default)
    return final

def extract_json(text: str) -> dict:
    match = re.search(r"{[\s\S]*}", text)
    if not match:
        return {}
    try:
        return json.loads(match.group(0))
    except Exception:
        return {}

# =========================================================
# SENTIMENT ANALYSIS (CORRECT FOR DISTILBERT)
# =========================================================

def analyze_sentiment(text: str) -> dict:
    out = sentiment_analyzer(text[:1000])[0]

    label_map = {
        "POSITIVE": "positive",
        "NEGATIVE": "negative"
    }

    label = label_map.get(out["label"], "neutral")
    confidence = float(out["score"])

    if label == "positive":
        score = confidence
    elif label == "negative":
        score = -confidence
    else:
        score = 0.0

    return {
        "sentiment": label,
        "sentiment_words": text.split()[:30],
        "sentiment_confidence": confidence,
        "sentiment_score": round(score, 3)
    }

# =========================================================
# LLM EXTRACTION (SUMMARY + VISUALS + ENTITIES)
# =========================================================

def extract_insights_llm(text: str) -> dict:
    prompt = f"""
Return ONLY valid JSON.
Use this schema EXACTLY:
{json.dumps(COMBINED_SCHEMA, indent=2)}

TEXT:
\"\"\"{text}\"\"\"
"""

    try:
        response = ollama.chat(
            model="llama3.1:latest",
            messages=[{"role": "user", "content": prompt}]
        )
        return extract_json(response["message"]["content"])
    except Exception as e:
        print("LLM extraction failed:", e)
        return {}

# =========================================================
# MAIN PIPELINE
# =========================================================

def get_llm_output(text: str) -> dict:
    prep = preprocess_text(text)
    cleaned = prep["cleaned_text"]
    h = get_hash(cleaned)

    # Store raw input
    with engine_raw.begin() as c:
        try:
            c.execute(
                raw_inputs.insert().values(
                    text=cleaned,
                    paragraph_hash=h
                )
            )
        except IntegrityError:
            pass

    # Cache hit
    with engine_insights.connect() as c:
        cached = c.execute(
            select(insights.c.result)
            .where(insights.c.paragraph_hash == h)
        ).fetchone()

        if cached:
            return cached[0]

    # LLM extraction
    parsed = extract_insights_llm(cleaned)
    final = enforce_schema(COMBINED_SCHEMA, parsed)

    # Safety fallback for UI
    if not final["summary"]["short_summary"]:
        final["summary"]["short_summary"] = (
            "This text provides informational content without strong emotional language."
        )

    # Sentiment (GPU)
    final["sentiment"] = analyze_sentiment(cleaned)

    # Metadata
    final["metadata"]["processed_at"] = (
        datetime.datetime.utcnow().isoformat() + "Z"
    )
    final["metadata"]["model_version"] = "llama3.1 + distilbert-sst2"

    length_factor = min(len(cleaned) / 600, 1.0)
    final["metadata"]["confidence_overall"] = round(
        0.4 + 0.6 * length_factor, 2
    )

    # Persist insights
    with engine_insights.begin() as c:
        try:
            c.execute(
                insights.insert().values(
                    paragraph_hash=h,
                    result=final
                )
            )
        except IntegrityError:
            pass

    return final

