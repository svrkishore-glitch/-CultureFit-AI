"""Model orchestration, Pydantic schema validation, and sample synthetic check-in data."""

from __future__ import annotations

import json
import os
import re
from datetime import date
from typing import Literal

from groq import Groq
from pydantic import BaseModel, Field, ValidationError


class CheckInInput(BaseModel):
    employee_id: str = Field(min_length=1, max_length=64)
    date: str
    workload_rating: int = Field(ge=1, le=5)
    mood_rating: int = Field(ge=1, le=5)
    growth_rating: int = Field(ge=1, le=5)
    open_feedback: str = Field(default="No additional feedback.", max_length=2000)


class EmployeeRiskAnalysis(BaseModel):
    employee_id: str = Field(min_length=1)
    risk_level: Literal["High", "Medium", "Low"]
    risk_score: int = Field(ge=0, le=100)
    key_signals: list[str] = Field(min_length=1)
    summary: str = Field(min_length=1)
    recommended_actions: list[str] = Field(min_length=1)


def get_sample_checkins() -> list[dict]:
    """Return synthetic employee check-in records for demo evaluation."""
    today = str(date.today())
    return [
        {
            "employee_id": "EMP001",
            "date": today,
            "workload_rating": 2,
            "mood_rating": 2,
            "growth_rating": 1,
            "open_feedback": "I've been overwhelmed for weeks. Deadlines keep piling up and I feel like no one notices. Honestly thinking about other options.",
        },
        {
            "employee_id": "EMP002",
            "date": today,
            "workload_rating": 4,
            "mood_rating": 4,
            "growth_rating": 3,
            "open_feedback": "Things are good overall. Would love a bit more clarity on my career path but no major complaints.",
        },
        {
            "employee_id": "EMP003",
            "date": today,
            "workload_rating": 3,
            "mood_rating": 2,
            "growth_rating": 2,
            "open_feedback": "Team dynamics have been tense lately. Some conflict with my manager about priorities. Feeling a bit stuck.",
        },
        {
            "employee_id": "EMP004",
            "date": today,
            "workload_rating": 5,
            "mood_rating": 5,
            "growth_rating": 5,
            "open_feedback": "Loving the new project! Great collaboration this week. Excited about where things are heading.",
        },
    ]


def resolve_groq_key(sidebar_key: str = "") -> str:
    """Resolve Groq API key from sidebar input or GROQ_API_KEY environment variable."""
    return (sidebar_key or os.environ.get("GROQ_API_KEY", "")).strip()


def _extract_json_array(raw_text: str) -> list:
    cleaned = re.sub(r"```(?:json)?|```", "", str(raw_text or "")).strip()
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("[")
        end = cleaned.rfind("]")
        if start == -1 or end == -1 or end <= start:
            raise ValueError("Model response did not contain valid JSON array output.")
        parsed = json.loads(cleaned[start : end + 1])

    if isinstance(parsed, dict):
        for key in ("results", "employees", "analysis", "data"):
            if isinstance(parsed.get(key), list):
                parsed = parsed[key]
                break

    if not isinstance(parsed, list) or not parsed:
        raise ValueError("Model response must be a non-empty JSON array.")
    return parsed


def parse_analysis_response(raw_text: str) -> list[dict]:
    """Parse and validate LLM JSON output against EmployeeRiskAnalysis schema."""
    items = _extract_json_array(raw_text)
    validated: list[dict] = []
    for idx, item in enumerate(items):
        try:
            validated.append(EmployeeRiskAnalysis.model_validate(item).model_dump())
        except ValidationError as exc:
            raise ValueError(f"Item {idx} failed schema validation: {exc}") from exc
    return validated


def analyze_with_groq(checkins: list[dict], api_key: str) -> list[dict]:
    """Analyze employee check-ins via Groq and return schema-validated results."""
    validated_inputs = [CheckInInput.model_validate(c).model_dump() for c in checkins]
    client = Groq(api_key=api_key)
    prompt = f"""You are an HR retention analyst. Analyze these anonymous employee check-in responses and identify disengagement/retention risk.

Check-in data:
{json.dumps(validated_inputs, indent=2)}

Return ONLY a valid JSON array matching this exact schema:
[
  {{
    "employee_id": "EMP001",
    "risk_level": "High|Medium|Low",
    "risk_score": 85,
    "key_signals": ["signal 1", "signal 2"],
    "summary": "2-sentence summary grounded in the check-in text",
    "recommended_actions": ["action 1", "action 2"]
  }}
]

Risk scoring guide:
- High (70-100): Burnout signals, disengagement, workload complaints, exit intent
- Medium (40-69): Moderate stress, unclear growth path, minor dissatisfaction
- Low (0-39): Engaged, positive, minimal concerns"""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        max_tokens=2000,
        temperature=0.1,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = response.choices[0].message.content or ""
    return parse_analysis_response(raw)


def generate_digest(results: list[dict], api_key: str) -> str:
    """Generate a concise plain-text weekly HR retention digest from validated results."""
    client = Groq(api_key=api_key)
    high = [r for r in results if r["risk_level"] == "High"]
    medium = [r for r in results if r["risk_level"] == "Medium"]
    low = [r for r in results if r["risk_level"] == "Low"]

    prompt = f"""You are an HR advisor. Write a concise weekly retention digest for the HR manager.

Analysis results:
- High risk employees: {len(high)}
- Medium risk employees: {len(medium)}
- Low risk employees: {len(low)}
- Details: {json.dumps(results, indent=2)}

Write a ~200-word plain-text digest covering:
1. Overall health summary
2. Urgent actions needed
3. Positive highlights
4. This week's top recommendation"""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        max_tokens=500,
        temperature=0.3,
        messages=[{"role": "user", "content": prompt}],
    )
    text = (response.choices[0].message.content or "").strip()
    if not text:
        raise ValueError("Model returned an empty digest.")
    return text
