import streamlit as st
from datetime import datetime
import pandas as pd
import json
import os

st.set_page_config(layout="wide")

st.title("Patient Tracker V1 (ER Only)")

DATA_FILE = "patients_data.json"

# ---------- SAVE / LOAD ----------
def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump(st.session_state.patients, f, default=str)

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            data = json.load(f)

            for p in data:
                p.setdefault("Patient Number", "")
                p.setdefault("Session", "Default")

                p["Arrival Time"] = datetime.fromisoformat(p["Arrival Time"])

                for h in p["Stage History"]:
                    h["Time"] = datetime.fromisoformat(h["Time"])

                for h in p["Financial History"]:
                    h["Time"] = datetime.fromisoformat(h["Time"])

            return data
    return []

# ---------- STATE ----------
if "patients" not in st.session_state:
    st.session_state.patients = load_data()

if "selected_patient" not in st.session_state:
    st.session_state.selected_patient = 0

if "current_session" not in st.session_state:
    st.session_state.current_session = "Default"

if "last_action" not in st.session_state:
    st.session_state.last_action = ""

test_mode = True

# ---------- CONFIG ----------
clinical_stages = [
    "Triage","ER Assessment","Awaiting Investigations",
    "Awaiting Specialist","Under Specialist",
    "Decision Pending","Awaiting Disposition"
]

financial_statuses = [
    "No Action","Deposit Requested","Deposit Received",
    "Approval Pending","Approved","Life-Saving Override"
]

outcomes = [
    "Discharged","Admitted","DAMA","AMA","Death in ER"
]

# ---------- TIME ----------
def get_time_in_stage(p):
    t = (datetime.now() - p["Stage History"][-1]["Time"]).total_seconds()
    return t if test_mode else t / 60

# ---------- STATUS ----------
def get_status_indicator(p):
    t = get_time_in_stage(p)
    return "🔴 Delayed" if t > 60 else "🟡 Waiting" if t > 30 else "🟢 OK"

def get_financial_indicator(p):
    if p["Financial Status"] in ["Approval Pending","Deposit Requested"]:
        return "💰 Attention"
    elif p["Financial Status"] == "Life-Saving Override":
        return "⚠️ Override"
    return "✅ Clear"

# ---------- SESSION LIST ----------
sessions = sorted(list(set(
    [p.get("Session","Default") for p in st.session_state.patients] +
    [st.session_state.current_session]
)))

# ---------- CREATE SESSION ----------
st.sidebar.header("Session Control")

new_session = st.sidebar.text_input("New Session Name")

if st.sidebar.button("Create / Switch Session"):
    if new_session.strip():
        st.session_state.current_session = new_session.strip()
        st.session_state.selected_patient = 0
        st.rerun()

selected_session = st.sidebar.selectbox(
    "Select Session",
    sessions,
    index=sessions.index(st.session_state.current_session) if st.session_state.current_session in sessions else 0
)

if selected_session != st.session_state.current_session:
    st.session_state.current_session = selected_session
    st.session_state.selected_patient = 0
    st.rerun()

# ---------- FILTER ----------
filtered_patients = [
    p for p in st.session_state.patients
    if p["Session"] == st.session_state.current_session
]

# ---------- ADD ----------
st.header("Add New Patient")

patient_number = st.text_input("Patient Number (optional)")

target_session = st.selectbox(
    "Assign to Session",
    sessions,
    index=sessions.index(st.session_state.current_session) if st.session_state.current_session in sessions else 0
)

if st.button("Add Patient"):

    new_p = {
        "Temp ID": f"ER-{len(st.session_state.patients)+1:04d}",
        "Patient Number": patient_number.strip(),
        "Arrival Time": datetime.now(),
        "Clinical Stage": "Triage",
        "Stage History": [{"Stage":"Triage","Time":datetime.now()}],
        "Financial Status": "No Action",
        "Financial History": [{"Status":"No Action","Time":datetime.now()}],
        "Outcome": None,
        "Session": target_session
    }

    st.session_state.patients.append(new_p)

    # ✅ SELECT NEW PATIENT
    st.session_state.selected_patient = len(st.session_state.patients) - 1

    st.session_state.last_action = "✅ Patient added"
    save_data()
    st.rerun()

# ---------- SIDEBAR ----------
st.sidebar.header("Patients")

if filtered_patients:

    # ✅ NEWEST FIRST
    for p in reversed(filtered_patients):

        mrn_display = p["Patient Number"] if p.get("Patient Number") else "🟥 NO MRN"

        label = f"{p['Temp ID']} | {mrn_display} | {p['Clinical Stage']} | {get_status_indicator(p)} | {get_financial_indicator(p)}"

        if st.sidebar.button(label, key=p["Temp ID"]):
            st.session_state.selected_patient = st.session_state.patients.index(p)
            st.session_state.last_action = ""
            st.rerun()

    patient = st.session_state.patients[st.session_state.selected_patient]

    if st.session_state.last_action:
        st.success(st.session_state.last_action)

    # ---------- HEADER ----------
    st.markdown(f"""
    <div style="background:#D6EAF8;padding:12px;border-radius:10px;border:2px solid #3498DB;">
    <b>{patient['Temp ID']} | {patient.get('Patient Number','')}</b><br>
    {patient['Clinical Stage']} | {get_status_indicator(patient)} | {get_financial_indicator(patient)}
    </div>
    """, unsafe_allow_html=True)

    # ---------- UPDATE MRN ----------
    new_no = st.text_input("Update Patient Number", value=patient.get("Patient Number",""))

    if st.button("Update Patient Number"):
        patient["Patient Number"] = new_no.strip()
        st.session_state.last_action = "✅ Patient number updated"
        save_data()
        st.rerun()

    st.write(f"Arrival: {patient['Arrival Time'].strftime('%H:%M:%S')}")
    st.write(f"⏱ Time: {int(get_time_in_stage(patient))}")

    st.markdown("---")

    # ---------- CLINICAL ----------
    new_stage = st.selectbox(
        "Clinical Stage",
        clinical_stages,
        index=clinical_stages.index(patient["Clinical Stage"])
    )

    if st.button("Update Clinical"):
        patient["Clinical Stage"] = new_stage
        patient["Stage History"].append({"Stage":new_stage,"Time":datetime.now()})
        st.session_state.last_action = "✅ Clinical updated"
        save_data()
        st.rerun()

    # ---------- FINANCIAL ----------
    new_fin = st.selectbox(
        "Financial Status",
        financial_statuses,
        index=financial_statuses.index(patient["Financial Status"])
    )

    if st.button("Update Financial"):
        patient["Financial Status"] = new_fin
        patient["Financial History"].append({"Status":new_fin,"Time":datetime.now()})
        st.session_state.last_action = "✅ Financial updated"
        save_data()
        st.rerun()

    # ---------- OUTCOME ----------
    new_outcome = st.selectbox(
        "Outcome",
        outcomes,
        index=0 if patient["Outcome"] is None else outcomes.index(patient["Outcome"])
    )

    if st.button("Set Outcome"):
        patient["Outcome"] = new_outcome
        st.session_state.last_action = "✅ Outcome updated"
        save_data()
        st.rerun()

    if patient["Outcome"]:
        st.success(f"Outcome: {patient['Outcome']}")

    # ---------- HISTORY ----------
    with st.expander("Clinical History"):
        for h in patient["Stage History"]:
            st.write(f"{h['Stage']} → {h['Time'].strftime('%H:%M:%S')}")

    with st.expander("Financial History"):
        for h in patient["Financial History"]:
            st.write(f"{h['Status']} → {h['Time'].strftime('%H:%M:%S')}")

else:
    st.write("No patients in this session")

# ---------- TABLE ----------
if filtered_patients:
    st.markdown("---")

    df = pd.DataFrame([
        {
            "ID": p["Temp ID"],
            "Patient No": p.get("Patient Number",""),
            "Stage": p["Clinical Stage"],
            "Status": get_status_indicator(p),
            "Financial": get_financial_indicator(p)
        }
        for p in filtered_patients
    ])

    st.dataframe(df)