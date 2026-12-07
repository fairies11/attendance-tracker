from fastapi import FastAPI
from sqlalchemy import create_engine, text

DB_URL = "mysql+pymysql://attendance:attendance_dev@127.0.0.1:3306/attendance"
engine = create_engine(DB_URL)

app = FastAPI()


@app.get("/students")
def get_students():
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT id, first_name, last_name, student_number FROM students")
        )
        return [dict(row._mapping) for row in rows]
