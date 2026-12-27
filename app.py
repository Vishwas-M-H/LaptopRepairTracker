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


st.markdown("""<style>
[data-testid="stSidebar"]{background:#172554}
[data-testid="stSidebar"] *{color:#e0e7ff}
.stApp{background:#f8fafc}
.card{background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:14px 18px;margin-bottom:14px;color:#172554}
.card small{color:#64748b;text-transform:uppercase;font-weight:600}
.card b{display:block;font-size:28px}
.banner{border-left:5px solid #6366f1}
</style>""", unsafe_allow_html=True)


def card(label, value, color="#e2e8f0", cls=""):
    st.markdown(f'<div class="card {cls}" style="border-top:4px solid {color}"><small>{label}</small><b>{value}</b></div>', unsafe_allow_html=True)


def table(rows):
    if rows:
        st.dataframe([{"Job ID": r["id"], "Customer": r["customer_name"], "Device": r["device"], "Fault": r["fault"],
                       "Cost (Rs.)": f"{r['estimated_cost']:,.0f}", "Status": r["status"],
                       "Paid": "Yes" if r["paid"] else "No"} for r in rows], hide_index=True, width="stretch")
    else:
        st.info("No matching records")


st.sidebar.markdown("## 💻 RepairDesk\nLaptop Repair Service Tracker")
page = st.sidebar.radio("Menu", ["Dashboard", "Add Job", "Records", "Edit / Delete"])
try:
    requests.get(API + "/summary", timeout=5).raise_for_status()
    st.sidebar.markdown("🟢 **API Connected**")
except requests.RequestException:
    st.sidebar.error("API offline")
card(f"RepairDesk / {page}", page, cls="banner")
if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))

if page == "Dashboard":
    summary, rows = call("GET", "/summary"), call("GET", "/jobs")
    colors = ["#172554", "#3b82f6", "#f59e0b", "#10b981"]
    for col, color, (name, n) in zip(st.columns(4), colors, summary.items()):
        with col:
            card(name.title() + (" jobs" if name == "total" else ""), n, color)
    st.subheader("Recent Repair Jobs")
    table(rows[::-1][:5])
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
    table(call("GET", "/jobs", params=params))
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
