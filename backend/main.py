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
    last = "(SELECT id FROM lessons ORDER BY lesson_date DESC LIMIT 1)"
    with engine.connect() as conn:
        stats = conn.execute(
            text(
                "SELECT COUNT(*) AS total, "
                "COALESCE(SUM(status = 'PRESENT'), 0) AS present, "
                "COALESCE(SUM(status = 'LATE'), 0) AS late, "
                "COALESCE(SUM(status = 'ABSENT'), 0) AS absent, "
                "COALESCE(ROUND(100 * SUM(status IN ('PRESENT','LATE')) "
                "/ NULLIF(COUNT(*), 0)), 0) AS percent "
                "FROM attendance WHERE lesson_id = " + last
            )
        ).one()
        attention = conn.execute(
            text(
                "SELECT s.first_name, s.last_name, a.status "
                "FROM students s JOIN attendance a ON a.student_id = s.id "
                "WHERE a.status IN ('ABSENT','LATE') AND a.lesson_id = " + last + " "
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
        days = conn.execute(
            text(
                "SELECT d.lesson_date, d.percent FROM ("
                "SELECT l.lesson_date AS lesson_date, "
                "ROUND(100 * SUM(a.status IN ('PRESENT','LATE')) / COUNT(*)) AS percent "
                "FROM lessons l JOIN attendance a ON a.lesson_id = l.id "
                "WHERE l.group_id = 1 GROUP BY l.id, l.lesson_date "
                "ORDER BY l.lesson_date DESC LIMIT 6) d "
                "ORDER BY d.lesson_date"
            )
        )

        result = {k: int(v) for k, v in stats._mapping.items()}
        result["attention"] = [dict(r._mapping) for r in attention]
        result["lesson"] = dict(lesson) if lesson else None
        result["days"] = [
            {"lesson_date": str(r.lesson_date), "percent": int(r.percent)} for r in days
        ]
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


from typing import List

from fastapi import HTTPException
from pydantic import BaseModel


class Mark(BaseModel):
    student_id: int
    status: str


class MarksIn(BaseModel):
    marks: List[Mark]


@app.get("/attendance-page")
def attendance_page():
    return FileResponse(BASE_DIR / "frontend" / "attendance.html")


@app.get("/api/lessons")
def api_lessons():
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT id, CAST(lesson_date AS CHAR) AS lesson_date "
                "FROM lessons WHERE group_id = 1 ORDER BY lesson_date"
            )
        )
        return [dict(r._mapping) for r in rows]


@app.get("/api/marks/{lesson_id}")
def api_get_marks(lesson_id: int):
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT s.id, s.first_name, s.last_name, "
                "(SELECT ROUND(100 * SUM(a2.status IN ('PRESENT','LATE')) / COUNT(*)) "
                " FROM attendance a2 WHERE a2.student_id = s.id) AS month_percent, "
                "a.status "
                "FROM students s "
                "JOIN lessons l ON l.id = :lid AND l.group_id = s.group_id "
                "LEFT JOIN attendance a ON a.student_id = s.id AND a.lesson_id = l.id "
                "ORDER BY s.id"
            ),
            {"lid": lesson_id},
        )
        result = []
        for r in rows:
            d = dict(r._mapping)
            d["month_percent"] = int(d["month_percent"] or 0)
            result.append(d)
        return result


@app.post("/api/marks/{lesson_id}")
def api_save_marks(lesson_id: int, data: MarksIn):
    allowed = {"PRESENT", "LATE", "ABSENT"}
    for m in data.marks:
        if m.status not in allowed:
            raise HTTPException(status_code=400, detail="Неверный статус")
    with engine.begin() as conn:
        for m in data.marks:
            conn.execute(
                text(
                    "INSERT INTO attendance (student_id, lesson_id, status) "
                    "VALUES (:s, :l, :st) "
                    "ON DUPLICATE KEY UPDATE status = VALUES(status)"
                ),
                {"s": m.student_id, "l": lesson_id, "st": m.status},
            )
    return {"saved": len(data.marks)}


import csv
import io

from fastapi.responses import Response


def load_journal():
    with engine.connect() as conn:
        lessons = [
            dict(r._mapping)
            for r in conn.execute(
                text(
                    "SELECT id, CAST(lesson_date AS CHAR) AS lesson_date "
                    "FROM lessons WHERE group_id = 1 ORDER BY lesson_date"
                )
            )
        ]
        students = [
            dict(r._mapping)
            for r in conn.execute(
                text(
                    "SELECT id, first_name, last_name "
                    "FROM students WHERE group_id = 1 ORDER BY id"
                )
            )
        ]
        table = {}
        for m in conn.execute(
            text(
                "SELECT a.student_id, a.lesson_id, a.status "
                "FROM attendance a JOIN lessons l ON l.id = a.lesson_id "
                "WHERE l.group_id = 1"
            )
        ):
            table[(m.student_id, m.lesson_id)] = m.status
    for s in students:
        s["marks"] = {str(l["id"]): table.get((s["id"], l["id"])) for l in lessons}
    return lessons, students


@app.get("/journal-page")
def journal_page():
    return FileResponse(BASE_DIR / "frontend" / "journal.html")


@app.get("/api/journal")
def api_journal():
    lessons, students = load_journal()
    return {"lessons": lessons, "students": students}


@app.get("/api/journal.csv")
def journal_csv():
    lessons, students = load_journal()
    names = {"PRESENT": "Был", "LATE": "Опоздал", "ABSENT": "Нет"}
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["Обучающийся"] + [l["lesson_date"] for l in lessons])
    for s in students:
        w.writerow(
            [s["first_name"] + " " + s["last_name"]]
            + [names.get(s["marks"][str(l["id"])], "") for l in lessons]
        )
    data = ("\ufeff" + buf.getvalue()).encode("utf-8")
    return Response(
        content=data,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="journal.csv"'},
    )


@app.get("/reports-page")
def reports_page():
    return FileResponse(BASE_DIR / "frontend" / "reports.html")


@app.get("/api/reports")
def api_reports():
    with engine.connect() as conn:
        total = conn.execute(
            text(
                "SELECT COALESCE(ROUND(100 * SUM(a.status IN ('PRESENT','LATE')) "
                "/ NULLIF(COUNT(*), 0)), 0) AS percent, "
                "COALESCE(SUM(a.status = 'LATE'), 0) AS late, "
                "COALESCE(SUM(a.status = 'ABSENT'), 0) AS absent "
                "FROM attendance a JOIN lessons l ON l.id = a.lesson_id "
                "WHERE l.group_id = 1"
            )
        ).one()
        days = conn.execute(
            text(
                "SELECT CAST(l.lesson_date AS CHAR) AS lesson_date, "
                "ROUND(100 * SUM(a.status IN ('PRESENT','LATE')) / COUNT(*)) AS percent "
                "FROM lessons l JOIN attendance a ON a.lesson_id = l.id "
                "WHERE l.group_id = 1 "
                "GROUP BY l.id, l.lesson_date ORDER BY l.lesson_date"
            )
        )
        attention = conn.execute(
            text(
                "SELECT s.first_name, s.last_name, a.status "
                "FROM students s JOIN attendance a ON a.student_id = s.id "
                "WHERE a.status IN ('ABSENT','LATE') "
                "AND a.lesson_id = (SELECT id FROM lessons ORDER BY lesson_date DESC LIMIT 1) "
                "ORDER BY a.status = 'ABSENT' DESC, s.last_name"
            )
        )
        return {
            "percent": int(total.percent),
            "late": int(total.late),
            "absent": int(total.absent),
            "days": [
                {"lesson_date": r.lesson_date, "percent": int(r.percent)} for r in days
            ],
            "attention": [dict(r._mapping) for r in attention],
        }


@app.get("/notifications-page")
def notifications_page():
    return FileResponse(BASE_DIR / "frontend" / "notifications.html")


@app.get("/api/notifications")
def api_notifications():
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT id, type, title, text, is_read, "
                "CAST(created_at AS CHAR) AS created_at "
                "FROM notifications WHERE user_id = 1 "
                "ORDER BY created_at DESC"
            )
        )
        result = []
        for r in rows:
            d = dict(r._mapping)
            d["is_read"] = bool(d["is_read"])
            result.append(d)
        return result


@app.post("/api/notifications/read-all")
def api_read_all():
    with engine.begin() as conn:
        conn.execute(text("UPDATE notifications SET is_read = TRUE WHERE user_id = 1"))
    return {"ok": True}


import secrets

import bcrypt
from fastapi import Request
from fastapi.responses import JSONResponse, RedirectResponse

PUBLIC_PATHS = {"/login", "/api/login", "/forgot", "/api/forgot", "/mobile.js"}


class LoginIn(BaseModel):
    email: str
    password: str


def current_user_id(request: Request):
    key = request.cookies.get("session")
    if not key:
        return None
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT user_id FROM sessions WHERE session_key = :k"),
            {"k": key},
        ).first()
    return row.user_id if row else None


@app.middleware("http")
async def require_login(request: Request, call_next):
    path = request.url.path
    if path in PUBLIC_PATHS or current_user_id(request) is not None:
        return await call_next(request)
    if path.startswith("/api/"):
        return JSONResponse({"detail": "Требуется вход"}, status_code=401)
    return RedirectResponse("/login")


@app.get("/login")
def login_page():
    return FileResponse(BASE_DIR / "frontend" / "login.html")


@app.post("/api/login")
def api_login(data: LoginIn):
    with engine.connect() as conn:
        user = conn.execute(
            text("SELECT id, password_hash FROM users WHERE email = :e"),
            {"e": data.email.strip()},
        ).first()
    ok = False
    if user:
        try:
            ok = bcrypt.checkpw(data.password.encode(), user.password_hash.encode())
        except ValueError:
            ok = False
    if not ok:
        raise HTTPException(status_code=401, detail="Неверная почта или пароль")
    key = secrets.token_hex(32)
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO sessions (session_key, user_id) VALUES (:k, :u)"),
            {"k": key, "u": user.id},
        )
    resp = JSONResponse({"ok": True})
    resp.set_cookie("session", key, httponly=True, samesite="lax", max_age=8 * 3600)
    return resp


@app.get("/logout")
def logout(request: Request):
    key = request.cookies.get("session")
    if key:
        with engine.begin() as conn:
            conn.execute(
                text("DELETE FROM sessions WHERE session_key = :k"), {"k": key}
            )
    resp = RedirectResponse("/login")
    resp.delete_cookie("session")
    return resp


from typing import Optional


class StudentIn(BaseModel):
    first_name: str
    last_name: str
    group_id: int
    email: Optional[str] = None
    student_number: str


@app.get("/add-student-page")
def add_student_page():
    return FileResponse(BASE_DIR / "frontend" / "add-student.html")


@app.post("/api/students")
def api_add_student(data: StudentIn):
    first = data.first_name.strip()
    last = data.last_name.strip()
    number = data.student_number.strip()
    email = (data.email or "").strip() or None
    if not first or not last or not number:
        raise HTTPException(status_code=400, detail="Заполните имя, фамилию и номер")
    with engine.begin() as conn:
        group = conn.execute(
            text("SELECT id FROM study_groups WHERE id = :g"), {"g": data.group_id}
        ).first()
        if not group:
            raise HTTPException(status_code=400, detail="Группа не найдена")
        exists = conn.execute(
            text("SELECT id FROM students WHERE student_number = :n"), {"n": number}
        ).first()
        if exists:
            raise HTTPException(
                status_code=409, detail="Такой номер обучающегося уже есть"
            )
        conn.execute(
            text(
                "INSERT INTO students (first_name, last_name, email, student_number, group_id) "
                "VALUES (:f, :l, :e, :n, :g)"
            ),
            {"f": first, "l": last, "e": email, "n": number, "g": data.group_id},
        )
    return {"ok": True}


class ProfileIn(BaseModel):
    first_name: str
    last_name: str


@app.get("/settings-page")
def settings_page():
    return FileResponse(BASE_DIR / "frontend" / "settings.html")


@app.get("/api/me")
def api_me(request: Request):
    uid = current_user_id(request)
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT first_name, last_name, email FROM users WHERE id = :i"),
            {"i": uid},
        ).first()
    return dict(row._mapping)


@app.post("/api/me")
def api_update_me(request: Request, data: ProfileIn):
    first = data.first_name.strip()
    last = data.last_name.strip()
    if not first or not last:
        raise HTTPException(status_code=400, detail="Заполните имя и фамилию")
    uid = current_user_id(request)
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE users SET first_name = :f, last_name = :l WHERE id = :i"),
            {"f": first, "l": last, "i": uid},
        )
    return {"ok": True}


@app.get("/mobile.js")
def mobile_js():
    return FileResponse(
        BASE_DIR / "frontend" / "mobile.js", media_type="application/javascript"
    )


@app.get("/student-page")
def student_page():
    return FileResponse(BASE_DIR / "frontend" / "student.html")


@app.get("/api/student/{student_id}")
def api_student(student_id: int):
    with engine.connect() as conn:
        s = conn.execute(
            text(
                "SELECT s.id, s.first_name, s.last_name, s.email, s.student_number, "
                "g.name AS group_name "
                "FROM students s JOIN study_groups g ON g.id = s.group_id "
                "WHERE s.id = :i"
            ),
            {"i": student_id},
        ).first()
        if not s:
            raise HTTPException(status_code=404, detail="Студент не найден")
        rows = conn.execute(
            text(
                "SELECT CAST(l.lesson_date AS CHAR) AS lesson_date, a.status "
                "FROM lessons l JOIN attendance a ON a.lesson_id = l.id "
                "WHERE a.student_id = :i ORDER BY l.lesson_date"
            ),
            {"i": student_id},
        )
        history = [dict(r._mapping) for r in rows]
    total = len(history)
    present = sum(1 for h in history if h["status"] in ("PRESENT", "LATE"))
    result = dict(s._mapping)
    result["percent"] = round(100 * present / total) if total else 0
    result["late"] = sum(1 for h in history if h["status"] == "LATE")
    result["absent"] = sum(1 for h in history if h["status"] == "ABSENT")
    result["history"] = history
    return result


class ForgotIn(BaseModel):
    email: str


@app.get("/forgot")
def forgot_page():
    return FileResponse(BASE_DIR / "frontend" / "forgot.html")


@app.post("/api/forgot")
def api_forgot(data: ForgotIn):
    # Письма не отправляются: ответ всегда одинаковый,
    # чтобы нельзя было узнать, есть ли такая почта в системе.
    return {"ok": True}
