from datetime import date

import pandas as pd
import streamlit as st

from analyzer import (
    CheckInInput,
    analyze_with_groq,
    generate_digest,
    get_sample_checkins,
    resolve_groq_key,
)

st.set_page_config(
    page_title="CultureFit AI — Employee Check-in Analyzer",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:wght@300;400;500&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
h1, h2, h3 { font-family: 'Syne', sans-serif; }
.main, .stApp { background: #0d0f14; color: #e8e6e0; }
.hero-title { font-family: 'Syne', sans-serif; font-size: 2.6rem; font-weight: 800; background: linear-gradient(135deg, #f0c060 0%, #e07040 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; line-height: 1.1; }
.hero-sub { font-size: 1.05rem; color: #9a9690; margin-top: 0.4rem; }
.risk-card { background: #181b22; border: 1px solid #2a2d35; border-radius: 12px; padding: 1.2rem 1.5rem; margin-bottom: 1rem; }
.risk-high { border-left: 4px solid #e05050; }
.risk-medium { border-left: 4px solid #e09030; }
.risk-low { border-left: 4px solid #50b080; }
.badge { display: inline-block; padding: 2px 10px; border-radius: 20px; font-size: 0.75rem; font-weight: 600; font-family: 'Syne', sans-serif; }
.badge-high { background: #3a1515; color: #e05050; }
.badge-medium { background: #3a2810; color: #e09030; }
.badge-low { background: #103a20; color: #50b080; }
.section-label { font-family: 'Syne', sans-serif; font-size: 0.72rem; font-weight: 700; letter-spacing: 0.14em; color: #f0c060; text-transform: uppercase; margin: 0.6rem 0 0.3rem; }
</style>
""",
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("### 🧠 CultureFit AI")
    st.markdown("*Employee Check-in Analyzer & Retention Digest*")
    st.divider()
    sidebar_key = st.text_input("Groq API Key (or set GROQ_API_KEY)", type="password", placeholder="gsk_...")
    st.caption("Get a key at [console.groq.com](https://console.groq.com)")
    st.divider()
    mode = st.radio("Mode", ["📋 Submit Check-in", "📊 HR Dashboard"], label_visibility="collapsed")
    st.divider()
    st.caption("Prototype using synthetic session/sample check-ins")

if "checkins" not in st.session_state:
    st.session_state.checkins = []
if "analysis" not in st.session_state:
    st.session_state.analysis = None
if "digest" not in st.session_state:
    st.session_state.digest = None

if "Submit" in mode:
    st.markdown('<div class="hero-title">Weekly Pulse Check-in</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-sub">Session-based check-in capture for retention risk analysis</div>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2 = st.columns([1.2, 1])
    with col1:
        emp_id = st.text_input("Employee ID (anonymous code)", placeholder="e.g. EMP042")
        st.markdown('<div class="section-label">How manageable is your workload this week?</div>', unsafe_allow_html=True)
        workload = st.slider("Workload", 1, 5, 3, key="wl", label_visibility="collapsed")
        st.caption(["", "😰 Drowning", "😟 Too heavy", "😐 Manageable", "🙂 Good", "😄 Perfect"][workload])

        st.markdown('<div class="section-label">How is your overall mood & energy?</div>', unsafe_allow_html=True)
        mood = st.slider("Mood", 1, 5, 3, key="md", label_visibility="collapsed")
        st.caption(["", "😔 Very low", "😕 Low", "😐 Neutral", "🙂 Good", "🤩 Great"][mood])

        st.markdown('<div class="section-label">Do you feel you are growing in your role?</div>', unsafe_allow_html=True)
        growth = st.slider("Growth", 1, 5, 3, key="gr", label_visibility="collapsed")
        st.caption(["", "🚫 Not at all", "😕 Barely", "😐 Somewhat", "📈 Yes", "🚀 Absolutely"][growth])

        st.markdown('<div class="section-label">Open feedback (optional)</div>', unsafe_allow_html=True)
        feedback = st.text_area("Feedback", placeholder="Share thoughts...", height=120, label_visibility="collapsed")

        if st.button("Submit Check-in →"):
            if not emp_id.strip():
                st.error("Please enter an Employee ID.")
            else:
                entry = CheckInInput(
                    employee_id=emp_id.strip(),
                    date=str(date.today()),
                    workload_rating=workload,
                    mood_rating=mood,
                    growth_rating=growth,
                    open_feedback=feedback.strip() or "No additional feedback.",
                ).model_dump()
                st.session_state.checkins.append(entry)
                st.success(f"Check-in recorded for {entry['employee_id']}.")

    with col2:
        st.markdown("#### 📬 Submitted This Session")
        if st.session_state.checkins:
            for c in st.session_state.checkins:
                st.markdown(
                    f"""<div class="risk-card"><b>{c['employee_id']}</b><br>
                    <small style='color:#888'>Workload: {c['workload_rating']}/5 · Mood: {c['mood_rating']}/5 · Growth: {c['growth_rating']}/5</small>
                    </div>""",
                    unsafe_allow_html=True,
                )
        else:
            st.info("No check-ins submitted yet this session.")
else:
    st.markdown('<div class="hero-title">HR Check-in Retention Dashboard</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-sub">Analyze synthetic or session check-ins and generate a weekly HR digest</div>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    col_run, col_sample = st.columns([1, 3])
    with col_run:
        use_sample = st.checkbox("Use synthetic sample data", value=True)
    with col_sample:
        if use_sample:
            st.caption("4 synthetic sample employees (EMP001–EMP004) loaded for demo")

    if st.button("🔍 Analyze Retention Risk"):
        api_key = resolve_groq_key(sidebar_key)
        if not api_key:
            st.error("Provide a Groq API key in the sidebar or set GROQ_API_KEY in the environment.")
        else:
            data = get_sample_checkins() if use_sample else st.session_state.checkins
            if not data:
                st.warning("No check-ins available. Enable synthetic sample data or submit check-ins first.")
            else:
                with st.spinner("Analyzing check-in signals with Groq..."):
                    try:
                        results = analyze_with_groq(data, api_key)
                        digest = generate_digest(results, api_key)
                        st.session_state.analysis = results
                        st.session_state.digest = digest
                    except Exception as exc:
                        st.error(f"Analysis failed: {exc}")

    if st.session_state.analysis:
        results = st.session_state.analysis
        high_c = sum(1 for r in results if r["risk_level"] == "High")
        med_c = sum(1 for r in results if r["risk_level"] == "Medium")
        low_c = sum(1 for r in results if r["risk_level"] == "Low")

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Total Employees", len(results))
        k2.metric("🔴 High Risk", high_c)
        k3.metric("🟡 Medium Risk", med_c)
        k4.metric("🟢 Low Risk", low_c)
        st.divider()

        st.markdown("### Employee Risk Analysis")
        for r in sorted(results, key=lambda x: x["risk_score"], reverse=True):
            lvl = r["risk_level"].lower()
            st.markdown(
                f"""<div class="risk-card risk-{lvl}">
                    <div style="display:flex; justify-content:space-between; align-items:center">
                        <b>{r['employee_id']}</b>
                        <span class="badge badge-{lvl}">{r['risk_level']} Risk · {r['risk_score']}/100</span>
                    </div>
                    <p style="color:#aaa; margin:0.5rem 0 0.3rem; font-size:0.9rem">{r['summary']}</p>
                    <div style="margin-top:0.6rem"><small>KEY SIGNALS:</small><br>
                    {''.join(f'<span style="background:#1e2028; border-radius:4px; padding:2px 8px; margin:2px; font-size:0.8rem; display:inline-block">{s}</span>' for s in r['key_signals'])}
                    </div>
                    <div style="margin-top:0.8rem"><small>RECOMMENDED ACTIONS:</small>
                    <ol style="margin:0.3rem 0 0 1rem; padding:0; color:#ccc; font-size:0.85rem">
                        {''.join(f'<li>{a}</li>' for a in r['recommended_actions'])}
                    </ol></div>
                </div>""",
                unsafe_allow_html=True,
            )

        st.divider()
        st.markdown("### 📋 Weekly HR Digest")
        st.text(st.session_state.digest)

        csv = pd.DataFrame(results).to_csv(index=False)
        st.download_button(
            "⬇ Export Report (CSV)",
            data=csv,
            file_name=f"culturefit_report_{date.today()}.csv",
            mime="text/csv",
        )
