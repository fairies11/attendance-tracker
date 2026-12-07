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
