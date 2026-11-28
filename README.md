# CultureFit AI — Employee Check-in Analyzer & Retention Digest

A **Streamlit + Groq** prototype that collects pulse check-in ratings (workload, mood, growth, open feedback), analyzes disengagement/retention risk signals using structured JSON output validated with **Pydantic**, and generates a weekly HR summary digest with CSV export.

> **Scope Clarification:** This implementation is an **employee check-in analyzer and digest generator** operating on synthetic sample data (`EMP001`–`EMP004`) or in-memory session submissions. It does **not** implement candidate-to-company resume matching, ATS integration, or persistent database storage.

---

## Quick Start

```bash
git clone https://github.com/svrkishore-glitch/-CultureFit-AI.git
cd -CultureFit-AI
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Provide a `GROQ_API_KEY` via `.env` / environment variable or the sidebar password input to run live Groq (`llama-3.3-70b-versatile`) analysis.

---

## Architecture

- **`analyzer.py`:** Separates model prompts, `CheckInInput` / `EmployeeRiskAnalysis` Pydantic schema validation, malformed-JSON error handling, and synthetic sample check-ins from the UI.
- **`app.py`:** Two-mode Streamlit interface (`Submit Check-in` for session pulse entry and `HR Dashboard` for risk cards, digest generation, and CSV download).

---

## Testing

Run unit tests for input schemas, Pydantic output validation, and malformed LLM response handling (no Groq key required):

```bash
python -m unittest discover -s tests -v
```

---

## Limitations

- Session check-ins are stored only in `st.session_state` and reset when the browser session ends.
- Risk scores are LLM-generated heuristics on synthetic/demo text and should not be used for automated HR employment decisions.
