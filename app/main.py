from fastapi import FastAPI

from app.routers import auth, users, pets

app = FastAPI(title="PetAgenda")

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(pets.router)


@app.get("/health")
def health():
    return {"status": "ok"}
