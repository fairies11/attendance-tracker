import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from sqlalchemy import create_engine, text

# .env лежит в корне проекта, на уровень выше папки backend
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

DB_URL = os.getenv("DATABASE_URL")
if not DB_URL:
    raise RuntimeError("В файле .env не найдена переменная DATABASE_URL")

engine = create_engine(DB_URL)

app = FastAPI()


@app.get("/students")
def get_students():
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT id, first_name, last_name, student_number FROM students")
        )
        return [dict(row._mapping) for row in rows]


@app.get("/stats")
def get_stats():
    with engine.connect() as conn:
        row = conn.execute(
            text(
                "SELECT COUNT(*) AS total, "
                "SUM(status = 'PRESENT') AS present, "
                "SUM(status = 'LATE') AS late, "
                "SUM(status = 'ABSENT') AS absent, "
                "ROUND(100 * SUM(status IN ('PRESENT','LATE')) / COUNT(*)) AS percent "
                "FROM attendance"
            )
        ).one()
        return {k: int(v) for k, v in row._mapping.items()}


@app.get("/attendance")
def get_attendance():
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT s.id, s.first_name, s.last_name, s.student_number, a.status "
                "FROM students s "
                "LEFT JOIN attendance a ON a.student_id = s.id "
                "ORDER BY s.last_name"
            )
        )
        return [dict(row._mapping) for row in rows]
