"""FastAPI backend: the only module that touches SQLite."""
import os
import sqlite3
from contextlib import closing
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator

DB = os.getenv("REPAIR_DB", "repairs.db")
Status = Literal["Received", "Repairing", "Delivered"]
app = FastAPI(title="Laptop Repair Service Tracker API")


def query(sql, args=()):
    with closing(sqlite3.connect(DB)) as con, con:
        con.row_factory = sqlite3.Row
        cur = con.execute(sql, args)
        return [dict(r) for r in cur.fetchall()], cur.lastrowid


query("""CREATE TABLE IF NOT EXISTS jobs(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_name TEXT NOT NULL CHECK(trim(customer_name) <> ''),
    device TEXT NOT NULL CHECK(trim(device) <> ''),
    fault TEXT NOT NULL CHECK(trim(fault) <> ''),
    estimated_cost REAL NOT NULL CHECK(estimated_cost > 0),
    status TEXT NOT NULL CHECK(status IN ('Received','Repairing','Delivered')),
    paid INTEGER NOT NULL CHECK(paid IN (0,1)),
    CHECK(status <> 'Delivered' OR paid = 1))""")


class Job(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    customer_name: str = Field(min_length=2, max_length=60, pattern=r"^[^\W\d_][^\d_]*$")
    device: str = Field(min_length=2, max_length=60)
    fault: str = Field(min_length=3, max_length=200)
    estimated_cost: float = Field(gt=0, le=1_000_000, allow_inf_nan=False)
    status: Status = "Received"
    paid: bool = False

    @model_validator(mode="after")
    def payment_before_delivery(self):
        if self.status == "Delivered" and not self.paid:
            raise ValueError("A device can be delivered only after payment")
        return self


@app.post("/jobs", status_code=201)
def create(job: Job):
    d = job.model_dump()
    _, new_id = query(f"INSERT INTO jobs({','.join(d)}) VALUES({','.join('?' * len(d))})", tuple(d.values()))
    return get_one(new_id)


@app.get("/jobs")
def list_jobs(search: str = "", status: Status | None = None):
    sql = """SELECT * FROM jobs WHERE (CAST(id AS TEXT) = ? OR instr(lower(
        customer_name || ' ' || device || ' ' || fault || ' ' || estimated_cost), lower(?)) > 0)"""
    args = [search.strip(), search.strip()]
    if status:
        sql, args = sql + " AND status = ?", args + [status]
    return query(sql + " ORDER BY id", args)[0]


@app.get("/jobs/{job_id}")
def get_one(job_id: int):
    rows = query("SELECT * FROM jobs WHERE id = ?", (job_id,))[0]
    if not rows:
        raise HTTPException(404, "Repair job not found")
    return rows[0]


@app.put("/jobs/{job_id}")
def update(job_id: int, job: Job):
    get_one(job_id)
    d = job.model_dump()
    query(f"UPDATE jobs SET {','.join(k + ' = ?' for k in d)} WHERE id = ?", (*d.values(), job_id))
    return get_one(job_id)


@app.delete("/jobs/{job_id}", status_code=204)
def delete(job_id: int):
    get_one(job_id)
    query("DELETE FROM jobs WHERE id = ?", (job_id,))


@app.get("/summary")
def summary():
    counts = {"Received": 0, "Repairing": 0, "Delivered": 0}
    for r in query("SELECT status, COUNT(*) n FROM jobs GROUP BY status")[0]:
        counts[r["status"]] = r["n"]
    return {"total": sum(counts.values()), **counts}
