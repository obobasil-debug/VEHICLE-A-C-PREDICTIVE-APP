import streamlit as st
import pandas as pd
import time

# ----------------------------
# APP CONFIGURATION
# ----------------------------
st.set_page_config(page_title="AI Predictive Vehicle AC Maintenance", page_icon="❄️", layout="wide")

# In-memory user store (signup will add users here; for persistence, save externally if desired)
if "users" not in st.session_state:
    st.session_state["users"] = {}  # empty => users will signup

if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False
if "username" not in st.session_state:
    st.session_state["username"] = ""

# ----------------------------
# HELPER: RULES (from your thresholds)
# ----------------------------
def evaluate_ac(temp, low_psi, high_psi, vibration):
    """
    Rule-based evaluation using the thresholds you provided.
    """
    reasons = []
    score = 0.0

    # Low-side pressure rules
    if 10 <= low_psi <= 18:
        reasons.append("Low-side pressure is very low (10–18 psi): likely refrigerant leak / undercharge.")
        score += 2.5
    elif 19 <= low_psi <= 39:
        reasons.append("Low-side pressure is within normal working range (19–39 psi).")
        score += 0.0
    elif 40 <= low_psi <= 50:
        reasons.append("Low-side pressure is high (40–50 psi): possible low compression or abnormal reading.")
        score += 1.5
    else:
        if low_psi < 10:
            reasons.append("Low-side pressure extremely low (<10 psi): severe undercharge or sensor error.")
            score += 3.0
        else:
            reasons.append("Low-side pressure outside typical ranges (>50 psi): abnormal — check compressor/sensor.")
            score += 2.0

    # High-side pressure rules
    if 80 <= high_psi <= 95:
        reasons.append("High-side pressure low (80–95 psi): possible no compression or expansion valve choke.")
        score += 2.5
    elif 120 <= high_psi <= 250:
        reasons.append("High-side pressure in normal range (120–250 psi).")
        score += 0.0
    elif high_psi > 250:
        reasons.append("High-side pressure very high (>250 psi): condenser fan problem or system blockage.")
        score += 2.8
    else:
        reasons.append("High-side pressure unusually low (<80 psi): indicates major compression problem or leak.")
        score += 3.0

    # Temperature modifier
    if temp >= 45:
        reasons.append("Ambient/evaporator temperature is high (>=45°C) — increases failure risk.")
        score += 1.0

    # Vibration modifier
    if vibration >= 0.8:
        reasons.append("High vibration (>=0.8 g) — mechanical wear / imminent mechanical failure possible.")
        score += 1.2
    elif vibration >= 0.5:
        reasons.append("Moderate vibration (0.5–0.8 g) — monitor for wear.")
        score += 0.5

    # Final classification
    if score > 4.0:
        risk = "High"
    elif score > 2.0:
        risk = "Moderate"
    else:
        risk = "Low"

    recommendations = []
    low_reason_text = " ".join(reasons).lower()
    if "leak" in low_reason_text or "undercharge" in low_reason_text or "refrigerant" in low_reason_text:
        recommendations.append("Check refrigerant level; perform leak detection and recharge if necessary.")
    if any(k in low_reason_text for k in ["condenser", "fan", "blockage"]):
        recommendations.append("Inspect condenser and fan; clear blockage; check airflow and fan motor.")
    if any(k in low_reason_text for k in ["expansion valve", "choke", "orifice"]):
        recommendations.append("Inspect expansion valve or orifice tube; check for blockages or replacement.")
    if any(k in low_reason_text for k in ["compressor", "compression"]):
        recommendations.append("Check compressor operation and pressure differential; inspect belts and clutch.")
    if vibration >= 0.8:
        recommendations.append("Inspect mechanical mounts, bearings, and compressor for wear; address vibration sources.")
    if temp >= 45:
        recommendations.append("Avoid heavy use until issue fixed; high ambient temperature increases risk.")

    if not recommendations:
        recommendations.append("System appears OK; schedule routine service as per maintenance plan.")

    return {"risk": risk, "score": round(score, 2), "reasons": reasons, "recommendations": recommendations}

# ----------------------------
# AUTH: LOGIN & SIGNUP
# ----------------------------
def login():
    st.markdown("### 🔐 Login to Your Account")
    username = st.text_input("Username", key="login_user")
    password = st.text_input("Password", type="password", key="login_pass")
    if st.button("Login", key="login_btn"):
        if username in st.session_state["users"] and st.session_state["users"][username] == password:
            st.session_state["logged_in"] = True
            st.session_state["username"] = username
            st.success("✅ Login Successful!")
            time.sleep(0.8)
            st.experimental_rerun()
        else:
            st.error("❌ Invalid username or password. Please sign up if you don't have an account.")

def signup():
    st.markdown("### 🧾 Create a New Account")
    new_user = st.text_input("Username", key="signup_user")
    new_pass = st.text_input("Password", type="password", key="signup_pass")
    if st.button("Signup", key="signup_btn"):
        if new_user in st.session_state["users"]:
            st.warning("⚠️ Username already exists. Please choose another.")
        elif new_user.strip() == "" or new_pass.strip() == "":
            st.warning("⚠️ Please enter valid username and password.")
        else:
            st.session_state["users"][new_user] = new_pass
            st.success("✅ Account created successfully! Please login.")
            time.sleep(0.8)
            st.experimental_rerun()

# ----------------------------
# DASHBOARD HOME
# ----------------------------
def dashboard():
    st.title("🚗 AI-Based Predictive Maintenance System for Vehicle AC Units")
    st.markdown(f"### Welcome, **{st.session_state.get('username','User')}** 👋🏽")
    st.markdown("Use the sidebar to navigate between pages.")

    st.info(
        "This system uses rule-based logic informed by vehicle AC thresholds to predict likely faults."
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("🧊 Average AC Temperature", "26°C", "-")
    with col2:
        st.metric("⚙️ System Health Index", "—", "-")
    with col3:
        st.metric("🛠️ Predictive Alerts Issued", "—", "-")

# ----------------------------
# PREDICTIVE PAGE
# ----------------------------
def predict_failure():
    st.subheader("🧠 Predict Possible AC Failure (using your thresholds)")

    temp = st.slider("Temperature (°C)", 0, 60, 25, key="temp_input")
    low_psi = st.slider("Low Pressure (psi)", 0, 80, 30, key="low_psi_input")
    high_psi = st.slider("High Pressure (psi)", 0, 400, 200, key="high_psi_input")
    vibration = st.slider("Vibration (g)", 0.0, 3.0, 0.3, step=0.05, key="vibration_input")

    if st.button("🔍 Predict", key="predict_button"):
        result = evaluate_ac(temp=temp, low_psi=low_psi, high_psi=high_psi, vibration=vibration)

        # Display summary
        st.markdown("#### 📊 Input Summary")
        summary = pd.DataFrame({
            "Parameter": ["Temperature (°C)", "Low Pressure (psi)", "High Pressure (psi)", "Vibration (g)"],
            "Value": [temp, low_psi, high_psi, vibration]
        })
        st.table(summary)

        st.markdown("#### 🔎 Prediction Result")
        risk = result["risk"]
        score = result["score"]
        if risk == "High":
            st.error(f"🚨 HIGH RISK — Failure very likely (score: {score})")
        elif risk == "Moderate":
            st.warning(f"⚠️ MODERATE RISK — Possible issue (score: {score})")
        else:
            st.success(f"✅ LOW RISK — No immediate failure predicted (score: {score})")

        st.markdown("**Why this decision?**")
        for r in result["reasons"]:
            st.write("- " + r)

        st.markdown("**Recommended actions:**")
        for rec in result["recommendations"]:
            st.write("- " + rec)

# ----------------------------
# ABOUT
# ----------------------------
def about():
    st.title("ℹ️ About This Project")
    st.markdown("""
    ### 🎯 Aim
    To develop an AI-based predictive maintenance system that analyzes vehicle air-conditioning
    performance data to forecast faults and optimize maintenance in Nigerian transport vehicles.

    This predictor uses your provided low/high pressure thresholds and returns explainable results.
    """)

# ----------------------------
# MAIN / NAVIGATION
# ----------------------------
def main_app():
    st.sidebar.title("🧭 Navigation")
    option = st.sidebar.radio(
        "Go to:",
        ["Dashboard", "Predict AC Failure", "About Project"],
        key="nav_radio"
    )

    if option == "Dashboard":
        dashboard()
    elif option == "Predict AC Failure":
        predict_failure()
    elif option == "About Project":
        about()

    st.sidebar.markdown("---")
    if st.sidebar.button("Logout", key="logout_btn"):
        st.session_state["logged_in"] = False
        st.session_state["username"] = ""
        st.experimental_rerun()

# ----------------------------
# START
# ----------------------------
st.markdown("# AI-Based Predictive Predictive Maintenance for Vehicle AC")
if not st.session_state["logged_in"]:
    auth_choice = st.sidebar.radio("Select Option", ["Login", "Signup"], key="auth_radio")
    if auth_choice == "Login":
        login()
    else:
        signup()
else:
    main_app()
