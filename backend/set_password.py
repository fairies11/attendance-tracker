import os
import sys
from pathlib import Path

import bcrypt
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
engine = create_engine(os.getenv("DATABASE_URL"))

email, password = sys.argv[1], sys.argv[2]
hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

with engine.begin() as conn:
    result = conn.execute(
        text("UPDATE users SET password_hash = :h WHERE email = :e"),
        {"h": hashed, "e": email},
    )
print("Обновлено строк:", result.rowcount)
