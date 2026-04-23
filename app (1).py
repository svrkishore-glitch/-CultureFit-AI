import streamlit as st
import pandas as pd
import json
from datetime import datetime, date
import io
from groq import Groq

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="CultureFit AI",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:wght@300;400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}
h1, h2, h3 { font-family: 'Syne', sans-serif; }

.main { background: #0d0f14; color: #e8e6e0; }
.stApp { background: #0d0f14; }

.hero-title {
    font-family: 'Syne', sans-serif;
    font-size: 3rem;
    font-weight: 800;
    background: linear-gradient(135deg, #f0c060 0%, #e07040 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    line-height: 1.1;
}
.hero-sub {
    font-size: 1.1rem;
    color: #9a9690;
    margin-top: 0.5rem;
}
.risk-card {
    background: #181b22;
    border: 1px solid #2a2d35;
    border-radius: 12px;
    padding: 1.2rem 1.5rem;
    margin-bottom: 1rem;
}
.risk-high { border-left: 4px solid #e05050; }
.risk-medium { border-left: 4px solid #e09030; }
.risk-low { border-left: 4px solid #50b080; }
.badge {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 20px;
    font-size: 0.75rem;
    font-weight: 600;
    font-family: 'Syne', sans-serif;
}
.badge-high { background: #3a1515; color: #e05050; }
.badge-medium { background: #3a2810; color: #e09030; }
.badge-low { background: #103a20; color: #50b080; }
.stTextInput > div > div > input,
.stTextArea > div > div > textarea,
.stSelectbox > div > div {
    background: #181b22 !important;
    border: 1px solid #2a2d35 !important;
    color: #e8e6e0 !important;
    border-radius: 8px !important;
}
.stButton > button {
    background: linear-gradient(135deg, #f0c060, #e07040);
    color: #0d0f14;
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    border: none;
    border-radius: 8px;
    padding: 0.6rem 2rem;
    font-size: 1rem;
}
.stButton > button:hover { opacity: 0.85; }
.section-label {
    font-family: 'Syne', sans-serif;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.15em;
    color: #f0c060;
    text-transform: uppercase;
    margin-bottom: 0.5rem;
}
</style>
""", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🧠 CultureFit AI")
    st.markdown("*Employee Retention Risk Agent*")
    st.divider()
    api_key = st.text_input("Groq API Key", type="password", placeholder="gsk_...")
    st.caption("Get a free key at [console.groq.com](https://console.groq.com)")
    st.divider()
    mode = st.radio("Mode", ["📋 Submit Check-in", "📊 HR Dashboard"], label_visibility="collapsed")
    st.divider()
    st.markdown("<small style='color:#555'>v1.0 · Built for AI Hackathon</small>", unsafe_allow_html=True)

# ── Helper: call Groq ─────────────────────────────────────────────────────────
def analyze_with_groq(checkins: list[dict], api_key: str) -> dict:
    client = Groq(api_key=api_key)
    prompt = f"""You are an expert HR retention analyst. Analyze the following anonymous employee check-in responses and identify retention risk.

Check-in data:
{json.dumps(checkins, indent=2)}

For each employee, return a JSON array with this structure:
[
  {{
    "employee_id": "EMP001",
    "risk_level": "High|Medium|Low",
    "risk_score": 85,
    "key_signals": ["signal 1", "signal 2"],
    "summary": "2-sentence summary of their situation",
    "recommended_actions": ["action 1", "action 2", "action 3"]
  }}
]

Risk scoring guide:
- High (70-100): Burnout signals, disengagement, workload complaints, thinking of leaving
- Medium (40-69): Some stress, unclear growth path, minor dissatisfaction
- Low (0-39): Engaged, positive, minimal concerns

Return ONLY valid JSON array. No markdown, no extra text."""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}]
    )
    raw = response.choices[0].message.content.strip()
    # Strip possible markdown code fences
    raw = raw.replace("```json", "").replace("```", "").strip()
    return json.loads(raw)


def generate_digest(results: list[dict], api_key: str) -> str:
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

Write a 200-word professional digest with:
1. Overall health summary
2. Urgent actions needed
3. Positive highlights
4. This week's top recommendation

Use plain text, no markdown."""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}]
    )
    return response.choices[0].message.content.strip()


# ── Sample data ───────────────────────────────────────────────────────────────
SAMPLE_CHECKINS = [
    {
        "employee_id": "EMP001",
        "date": str(date.today()),
        "workload_rating": 2,
        "mood_rating": 2,
        "growth_rating": 1,
        "open_feedback": "I've been overwhelmed for weeks. Deadlines keep piling up and I feel like no one notices. Honestly thinking about other options."
    },
    {
        "employee_id": "EMP002",
        "date": str(date.today()),
        "workload_rating": 4,
        "mood_rating": 4,
        "growth_rating": 3,
        "open_feedback": "Things are good overall. Would love a bit more clarity on my career path but no major complaints."
    },
    {
        "employee_id": "EMP003",
        "date": str(date.today()),
        "workload_rating": 3,
        "mood_rating": 2,
        "growth_rating": 2,
        "open_feedback": "Team dynamics have been tense lately. Some conflict with my manager about priorities. Feeling a bit stuck."
    },
    {
        "employee_id": "EMP004",
        "date": str(date.today()),
        "workload_rating": 5,
        "mood_rating": 5,
        "growth_rating": 5,
        "open_feedback": "Loving the new project! Great collaboration this week. Excited about where things are heading."
    },
]

# ── Initialize session state ──────────────────────────────────────────────────
if "checkins" not in st.session_state:
    st.session_state.checkins = []
if "analysis" not in st.session_state:
    st.session_state.analysis = None
if "digest" not in st.session_state:
    st.session_state.digest = None

# ══════════════════════════════════════════════════════════════════════════════
# MODE 1: EMPLOYEE CHECK-IN FORM
# ══════════════════════════════════════════════════════════════════════════════
if "Submit" in mode:
    st.markdown('<div class="hero-title">Weekly Pulse Check-in</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-sub">Anonymous · Takes 2 minutes · Helps your team thrive</div>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2 = st.columns([1.2, 1])

    with col1:
        emp_id = st.text_input("Employee ID (anonymous code)", placeholder="e.g. EMP042")
        st.markdown('<div class="section-label">How manageable is your workload this week?</div>', unsafe_allow_html=True)
        workload = st.slider("", 1, 5, 3, key="wl", label_visibility="collapsed")
        st.caption(["", "😰 Drowning", "😟 Too heavy", "😐 Manageable", "🙂 Good", "😄 Perfect"][workload])

        st.markdown('<div class="section-label">How\'s your overall mood & energy?</div>', unsafe_allow_html=True)
        mood = st.slider("", 1, 5, 3, key="md", label_visibility="collapsed")
        st.caption(["", "😔 Very low", "😕 Low", "😐 Neutral", "🙂 Good", "🤩 Great"][mood])

        st.markdown('<div class="section-label">Do you feel you\'re growing in your role?</div>', unsafe_allow_html=True)
        growth = st.slider("", 1, 5, 3, key="gr", label_visibility="collapsed")
        st.caption(["", "🚫 Not at all", "😕 Barely", "😐 Somewhat", "📈 Yes", "🚀 Absolutely"][growth])

        st.markdown('<div class="section-label">Anything on your mind? (optional)</div>', unsafe_allow_html=True)
        feedback = st.text_area("", placeholder="Share freely — this is anonymous and confidential...", height=120, label_visibility="collapsed")

        if st.button("Submit Check-in →"):
            if not emp_id:
                st.error("Please enter your Employee ID.")
            else:
                entry = {
                    "employee_id": emp_id,
                    "date": str(date.today()),
                    "workload_rating": workload,
                    "mood_rating": mood,
                    "growth_rating": growth,
                    "open_feedback": feedback or "No additional feedback."
                }
                st.session_state.checkins.append(entry)
                st.success(f"✅ Check-in submitted for {emp_id}. Thank you!")

    with col2:
        st.markdown("#### 📬 Submitted This Week")
        if st.session_state.checkins:
            for c in st.session_state.checkins:
                st.markdown(f"""
                <div class="risk-card">
                <b>{c['employee_id']}</b><br>
                <small style='color:#888'>Workload: {c['workload_rating']}/5 · Mood: {c['mood_rating']}/5 · Growth: {c['growth_rating']}/5</small>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("No check-ins yet this session.")


# ══════════════════════════════════════════════════════════════════════════════
# MODE 2: HR DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════
else:
    st.markdown('<div class="hero-title">HR Retention Dashboard</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-sub">AI-powered early warning system for employee disengagement</div>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    col_run, col_sample = st.columns([1, 3])
    with col_run:
        use_sample = st.checkbox("Use sample data", value=True)
    with col_sample:
        if use_sample:
            st.caption("4 sample employees loaded for demo")

    if st.button("🔍 Analyze Retention Risk"):
        if not api_key:
            st.error("Please enter your Groq API key in the sidebar.")
        else:
            data = SAMPLE_CHECKINS if use_sample else st.session_state.checkins
            if not data:
                st.warning("No check-ins available. Use sample data or collect check-ins first.")
            else:
                with st.spinner("Analyzing employee signals with AI..."):
                    try:
                        results = analyze_with_groq(data, api_key)
                        digest = generate_digest(results, api_key)
                        st.session_state.analysis = results
                        st.session_state.digest = digest
                    except Exception as e:
                        st.error(f"Analysis failed: {e}")

    # ── Results ───────────────────────────────────────────────────────────────
    if st.session_state.analysis:
        results = st.session_state.analysis

        # KPI row
        high_c = sum(1 for r in results if r["risk_level"] == "High")
        med_c  = sum(1 for r in results if r["risk_level"] == "Medium")
        low_c  = sum(1 for r in results if r["risk_level"] == "Low")

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Total Employees", len(results))
        k2.metric("🔴 High Risk", high_c, delta=f"{high_c} need action", delta_color="inverse")
        k3.metric("🟡 Medium Risk", med_c)
        k4.metric("🟢 Low Risk", low_c, delta="Engaged")

        st.divider()

        # Employee cards
        st.markdown("### Employee Risk Analysis")
        for r in sorted(results, key=lambda x: x["risk_score"], reverse=True):
            lvl = r["risk_level"].lower()
            badge_cls = f"badge-{lvl}"
            card_cls = f"risk-{lvl}"
            st.markdown(f"""
            <div class="risk-card {card_cls}">
                <div style="display:flex; justify-content:space-between; align-items:center">
                    <b style="font-family:'Syne',sans-serif; font-size:1.05rem">{r['employee_id']}</b>
                    <span class="badge {badge_cls}">{r['risk_level']} Risk · {r['risk_score']}/100</span>
                </div>
                <p style="color:#aaa; margin:0.5rem 0 0.3rem; font-size:0.9rem">{r['summary']}</p>
                <div style="margin-top:0.6rem">
                    <small style="color:#f0c060; font-family:'Syne',sans-serif; font-size:0.7rem; letter-spacing:0.1em">KEY SIGNALS</small><br>
                    {''.join(f'<span style="background:#1e2028; border-radius:4px; padding:2px 8px; margin:2px; font-size:0.8rem; display:inline-block">{s}</span>' for s in r['key_signals'])}
                </div>
                <div style="margin-top:0.8rem">
                    <small style="color:#f0c060; font-family:'Syne',sans-serif; font-size:0.7rem; letter-spacing:0.1em">RECOMMENDED ACTIONS</small>
                    <ol style="margin:0.3rem 0 0 1rem; padding:0; color:#ccc; font-size:0.85rem">
                        {''.join(f'<li>{a}</li>' for a in r['recommended_actions'])}
                    </ol>
                </div>
            </div>
            """, unsafe_allow_html=True)

        st.divider()

        # Weekly digest
        st.markdown("### 📋 Weekly HR Digest")
        st.markdown(f"""
        <div class="risk-card" style="border-left: 4px solid #f0c060">
        <pre style="white-space:pre-wrap; font-family:'DM Sans',sans-serif; color:#ccc; font-size:0.9rem; margin:0">{st.session_state.digest}</pre>
        </div>
        """, unsafe_allow_html=True)

        # Export
        df = pd.DataFrame(results)
        csv = df.to_csv(index=False)
        st.download_button(
            "⬇ Export Report (CSV)",
            data=csv,
            file_name=f"culturefit_report_{date.today()}.csv",
            mime="text/csv"
        )
