import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from sqlalchemy import create_engine, text

# Корень проекта (на уровень выше папки backend)
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DB_URL = os.getenv("DATABASE_URL")
if not DB_URL:
    raise RuntimeError("В файле .env не найдена переменная DATABASE_URL")

engine = create_engine(DB_URL)

app = FastAPI()


@app.get("/")
def index():
    return FileResponse(BASE_DIR / "frontend" / "index.html")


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


@app.get("/api/dashboard")
def get_dashboard():
    with engine.connect() as conn:
        stats = conn.execute(
            text(
                "SELECT COUNT(*) AS total, "
                "COALESCE(SUM(status = 'PRESENT'), 0) AS present, "
                "COALESCE(SUM(status = 'LATE'), 0) AS late, "
                "COALESCE(SUM(status = 'ABSENT'), 0) AS absent, "
                "COALESCE(ROUND(100 * SUM(status IN ('PRESENT','LATE')) "
                "/ NULLIF(COUNT(*), 0)), 0) AS percent "
                "FROM attendance "
                "WHERE lesson_id = (SELECT id FROM lessons ORDER BY lesson_date DESC LIMIT 1)"
            )
        ).one()
        attention = conn.execute(
            text(
                "SELECT s.first_name, s.last_name, a.status "
                "FROM students s JOIN attendance a ON a.student_id = s.id "
                "WHERE a.status IN ('ABSENT','LATE') "
                "AND a.lesson_id = (SELECT id FROM lessons ORDER BY lesson_date DESC LIMIT 1) "
                "ORDER BY a.status = 'ABSENT' DESC, s.last_name"
            )
        )
        lesson = (
            conn.execute(
                text(
                    "SELECT g.name AS group_name, l.subject, "
                    "CAST(l.lesson_date AS CHAR) AS lesson_date, "
                    "TIME_FORMAT(l.start_time, '%H:%i') AS start_time, "
                    "TIME_FORMAT(l.end_time, '%H:%i') AS end_time, "
                    "l.room, "
                    "(SELECT COUNT(*) FROM students st WHERE st.group_id = g.id) AS students_count "
                    "FROM lessons l JOIN study_groups g ON g.id = l.group_id "
                    "ORDER BY l.lesson_date DESC LIMIT 1"
                )
            )
            .mappings()
            .first()
        )

        result = {k: int(v) for k, v in stats._mapping.items()}
        result["attention"] = [dict(r._mapping) for r in attention]
        result["lesson"] = dict(lesson) if lesson else None
        return result


@app.get("/students-page")
def students_page():
    return FileResponse(BASE_DIR / "frontend" / "students.html")


@app.get("/api/students")
def api_students():
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT s.id, s.first_name, s.last_name, "
                "(SELECT ROUND(100 * SUM(a.status IN ('PRESENT','LATE')) / COUNT(*)) "
                " FROM attendance a WHERE a.student_id = s.id) AS month_percent, "
                "(SELECT a.status FROM attendance a JOIN lessons l ON l.id = a.lesson_id "
                " WHERE a.student_id = s.id ORDER BY l.lesson_date DESC LIMIT 1) AS today_status "
                "FROM students s ORDER BY s.id"
            )
        )
        result = []
        for r in rows:
            d = dict(r._mapping)
            d["month_percent"] = int(d["month_percent"] or 0)
            result.append(d)
        return result


@app.get("/groups-page")
def groups_page():
    return FileResponse(BASE_DIR / "frontend" / "groups.html")


@app.get("/api/groups")
def api_groups():
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT g.id, g.name, g.description, COUNT(s.id) AS students_count "
                "FROM study_groups g LEFT JOIN students s ON s.group_id = g.id "
                "GROUP BY g.id, g.name, g.description "
                "ORDER BY g.id"
            )
        )
        return [dict(r._mapping) for r in rows]
