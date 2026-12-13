from fastapi import FastAPI

from app.routers import auth, pets, services, users

app = FastAPI(title="PetAgenda")

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(pets.router)
app.include_router(services.router)


@app.get("/health")
def health():
    return {"status": "ok"}
