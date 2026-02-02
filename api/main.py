from fastapi import FastAPI
from api.routes import router

app = FastAPI(title="Repo Intelligence Engine")

app.include_router(router)

@app.get("/health")
def health():
    return {"status": "ok"}
