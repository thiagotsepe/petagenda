from fastapi import FastAPI
from sqlalchemy.orm import Session

from app.core.database import get_db

app = FastAPI(title="PetAgenda")


@app.get("/health")
def health():
    return {"status": "ok"}
