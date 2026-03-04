import sqlite3
import streamlit as st
import pandas as pd
from datetime import date
import create_db
import db
import os
import hashlib

st.set_page_config(page_title="Hospital Management", layout="wide")

# --- Database setup ---
# Use db helper to get a connection (enables PRAGMA foreign_keys)
conn = db.get_conn()
c = conn.cursor()

c.execute('''CREATE TABLE IF NOT EXISTS Patients(
    patient_id INTEGER PRIMARY KEY,
    patient_name TEXT,
    age INTEGER,
    gender TEXT,
    phone TEXT
)''')

c.execute('''CREATE TABLE IF NOT EXISTS Doctors(
    doctor_id INTEGER PRIMARY KEY,
    doctor_name TEXT,
    specialization TEXT,
    phone TEXT
)''')

c.execute('''CREATE TABLE IF NOT EXISTS Appointments(
    appointment_id INTEGER PRIMARY KEY,
    patient_id INTEGER,
    doctor_id INTEGER,
    appointment_date TEXT,
    FOREIGN KEY(patient_id) REFERENCES Patients(patient_id),
    FOREIGN KEY(doctor_id) REFERENCES Doctors(doctor_id)
)''')

conn.commit()

# --- Helper functions ---
@st.cache_data
def load_table(table_name):
    return pd.read_sql_query(f"SELECT * FROM {table_name}", conn)

# For appointments view with names
@st.cache_data
def load_appointments():
    q = """
    SELECT A.appointment_id, A.patient_id, P.patient_name, A.doctor_id, D.doctor_name, A.appointment_date
    FROM Appointments A
    LEFT JOIN Patients P ON A.patient_id = P.patient_id
    LEFT JOIN Doctors D ON A.doctor_id = D.doctor_id
    ORDER BY A.appointment_date DESC
    """
    return pd.read_sql_query(q, conn)

# --- UI ---
st.title("🏥 Hospital Management System (Web UI)")

# --- Sidebar: DB init & user info ---
with st.sidebar:
    st.header("System")
    if st.button("Initialize DB"):
        try:
            create_db.init_db()
            st.success("Database initialized and admin user created (username: admin, password: admin)")
        except Exception as e:
            st.error(f"Initialization failed: {e}")

    st.markdown("---")

    if 'user' in st.session_state:
        info = db.get_user(st.session_state.user) or {}
        st.write(f"**{info.get('full_name') or info.get('username')}**")
        st.write(f"Role: **{info.get('role')}**")

        if st.button("Logout"):
            del st.session_state['user']
            st.experimental_rerun()

        with st.expander("Change password"):
            old = st.text_input("Current password", type='password', key='old_pw')
            new = st.text_input("New password", type='password', key='new_pw')
            confirm = st.text_input("Confirm new password", type='password', key='confirm_pw')
            if st.button("Change password", key='change_pw'):
                if new != confirm:
                    st.error("New passwords do not match")
                else:
                    ok, msg = db.change_password(info.get('username'), old, new)
                    if ok:
                        st.success(msg)
                    else:
                        st.error(msg)

    else:
        st.write("Not logged in")
        st.info("Please log in below or register")

# Centered login and register in main area
if 'user' not in st.session_state:
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.subheader("Login")
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type='password')
            login = st.form_submit_button("Login")
            if login:
                if db.verify_user(username, password):
                    st.session_state.user = username
                    st.success(f"Logged in as {username}")
                    st.experimental_rerun()
                else:
                    st.error("Invalid username or password")

        with st.expander("Register a new account"):
            with st.form("register_form"):
                r_username = st.text_input("Username", key='r_username')
                r_fullname = st.text_input("Full name", key='r_fullname')
                r_password = st.text_input("Password", type='password', key='r_pass')
                r_confirm = st.text_input("Confirm password", type='password', key='r_confirm')
                roles = db.get_roles()
                role_select = st.selectbox("Role", [r[1] for r in roles], index=1 if len(roles) > 1 else 0)
                submitted = st.form_submit_button("Register")
                if submitted:
                    if r_password != r_confirm:
                        st.error("Passwords do not match")
                    elif not r_username or not r_password:
                        st.error("Username and password are required")
                    else:
                        role_id = db.get_role_id(role_select)
                        try:
                            db.create_user(r_username, r_password, role_id, r_fullname)
                            st.success("Account created. Please login.")
                        except Exception as e:
                            st.error(str(e))
    st.stop()

tabs = st.tabs(["Patients", "Doctors", "Appointments"])

# --- Patients Tab ---
with tabs[0]:
    st.header("Patients")

    with st.form("add_patient", clear_on_submit=True):
        st.subheader("Add a patient")
        pid = st.text_input("Patient ID (leave blank to auto-generate)")
        name = st.text_input("Name")
        age = st.number_input("Age", min_value=0, max_value=150, step=1, value=30)
        gender = st.selectbox("Gender", ["Male", "Female", "Other"])
        phone = st.text_input("Phone")
        submitted = st.form_submit_button("Add Patient")

        if submitted:
            if name.strip() == "":
                st.error("Name is required")
            else:
                try:
                    if pid.strip() == "":
                        c.execute("INSERT INTO Patients(patient_name, age, gender, phone) VALUES (?, ?, ?, ?)",
                                  (name, age, gender, phone))
                    else:
                        c.execute("INSERT INTO Patients(patient_id, patient_name, age, gender, phone) VALUES (?, ?, ?, ?, ?)",
                                  (int(pid), name, age, gender, phone))
                    conn.commit()
                    st.success(f"Patient '{name}' added successfully")
                    load_table.clear()
                    load_appointments.clear()
                except Exception as e:
                    st.error(str(e))

    st.subheader("Existing patients")
    df_p = load_table('Patients')
    st.dataframe(df_p)

# --- Doctors Tab ---
with tabs[1]:
    st.header("Doctors")

    with st.form("add_doctor", clear_on_submit=True):
        st.subheader("Add a doctor")
        did = st.text_input("Doctor ID (leave blank to auto-generate)")
        name = st.text_input("Name")
        spec = st.text_input("Specialization")
        phone = st.text_input("Phone")
        submitted = st.form_submit_button("Add Doctor")

        if submitted:
            if name.strip() == "":
                st.error("Name is required")
            else:
                try:
                    if did.strip() == "":
                        c.execute("INSERT INTO Doctors(doctor_name, specialization, phone) VALUES (?, ?, ?)",
                                  (name, spec, phone))
                    else:
                        c.execute("INSERT INTO Doctors(doctor_id, doctor_name, specialization, phone) VALUES (?, ?, ?, ?)",
                                  (int(did), name, spec, phone))
                    conn.commit()
                    st.success(f"Doctor '{name}' added successfully")
                    load_table.clear()
                    load_appointments.clear()
                except Exception as e:
                    st.error(str(e))

    st.subheader("Existing doctors")
    df_d = load_table('Doctors')
    st.dataframe(df_d)

# --- Appointments Tab ---
with tabs[2]:
    st.header("Appointments")

    st.subheader("Book an appointment")
    patients = load_table('Patients')
    doctors = load_table('Doctors')

    if patients.empty or doctors.empty:
        st.info("Please add at least one patient and one doctor to book appointments.")
    else:
        with st.form("book_appointment", clear_on_submit=True):
            aid = st.text_input("Appointment ID (leave blank to auto-generate)")
            patient_sel = st.selectbox("Select patient", [f"{r.patient_id} - {r.patient_name}" for r in patients.itertuples()])
            doctor_sel = st.selectbox("Select doctor", [f"{r.doctor_id} - {r.doctor_name}" for r in doctors.itertuples()])
            appt_date = st.date_input("Appointment date", value=date.today())
            submitted = st.form_submit_button("Book Appointment")

            if submitted:
                pid = int(patient_sel.split(' - ')[0])
                did = int(doctor_sel.split(' - ')[0])
                try:
                    if aid.strip() == "":
                        c.execute("INSERT INTO Appointments(patient_id, doctor_id, appointment_date) VALUES (?, ?, ?)",
                                  (pid, did, appt_date.isoformat()))
                    else:
                        c.execute("INSERT INTO Appointments(appointment_id, patient_id, doctor_id, appointment_date) VALUES (?, ?, ?, ?)",
                                  (int(aid), pid, did, appt_date.isoformat()))
                    conn.commit()
                    st.success("Appointment booked successfully")
                    load_appointments.clear()
                except Exception as e:
                    st.error(str(e))

    st.subheader("Existing appointments")
    df_a = load_appointments()
    st.dataframe(df_a)

# --- Footer ---
st.markdown("---")
st.write("Database: `hospital.db` (SQLite). Use the forms above to add data and view it instantly.")

# Note: Do not close the connection while Streamlit is running
