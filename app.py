"""Streamlit frontend. Talks to the database only through the REST API."""
import os

import requests
import streamlit as st

API = os.getenv("API_URL", "http://127.0.0.1:8000")
STATUSES = ["Received", "Repairing", "Delivered"]
st.set_page_config(page_title="Laptop Repair Service Tracker", layout="wide")


def call(method, path, **kw):
    try:
        r = requests.request(method, API + path, timeout=5, **kw)
    except requests.RequestException:
        st.error("Cannot reach the API. Start it with: uvicorn api:app")
        st.stop()
    if r.ok:
        return r.json() if r.content else True
    detail = r.json().get("detail")
    if isinstance(detail, list):
        for e in detail:
            field = str(e["loc"][-1]).replace("_", " ").title()
            value, msg = e.get("input"), e["msg"].removeprefix("Value error, ")
            if value is None or (isinstance(value, str) and not value.strip()):
                msg = "This field is required"
            st.error(msg if field == "Body" else f"{field}: {msg}")
    else:
        st.error(detail)


def job_form(key, job):
    with st.form(key, clear_on_submit=key == "add"):
        data = {
            "customer_name": st.text_input("Customer Name *", job.get("customer_name", "")),
            "device": st.text_input("Device *", job.get("device", "")),
            "fault": st.text_area("Fault *", job.get("fault", "")),
            "estimated_cost": st.number_input("Estimated Cost (Rs.) *", value=job.get("estimated_cost"), step=100.0),
            "status": st.selectbox("Status", STATUSES, STATUSES.index(job.get("status", "Received"))),
            "paid": st.checkbox("Payment received", bool(job.get("paid"))),
        }
        return data if st.form_submit_button("Save") else None


def done(message):
    st.session_state.flash = message
    st.rerun()


st.title("Laptop Repair Service Tracker")
page = st.sidebar.radio("Menu", ["Dashboard", "Add Job", "Records", "Edit / Delete"])
if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))

if page == "Dashboard":
    s = call("GET", "/summary")
    for col, (name, n) in zip(st.columns(4), s.items()):
        col.metric(name.title(), n)
    st.bar_chart({"Status": STATUSES, "Jobs": [s[k] for k in STATUSES]}, x="Status", y="Jobs", sort=False)
elif page == "Add Job":
    data = job_form("add", {})
    if data and call("POST", "/jobs", json=data):
        done("Repair job added")
elif page == "Records":
    a, b = st.columns([3, 1])
    params = {"search": a.text_input("Search by ID, customer, device, fault or cost")}
    status = b.selectbox("Status filter", ["All"] + STATUSES)
    if status != "All":
        params["status"] = status
    rows = call("GET", "/jobs", params=params)
    if rows:
        st.dataframe([{**r, "paid": "Yes" if r["paid"] else "No"} for r in rows], hide_index=True)
    else:
        st.info("No matching records")
else:
    jobs = {f"#{j['id']} - {j['customer_name']} - {j['device']}": j for j in call("GET", "/jobs")}
    if not jobs:
        st.info("No records yet")
        st.stop()
    job = jobs[st.selectbox("Select a job", list(jobs))]
    data = job_form(f"edit{job['id']}", job)
    if data and call("PUT", f"/jobs/{job['id']}", json=data):
        done("Record updated")
    confirm = st.checkbox("Confirm deletion", key=f"del{job['id']}")
    if st.button("Delete record", disabled=not confirm) and call("DELETE", f"/jobs/{job['id']}"):
        done("Record deleted")
