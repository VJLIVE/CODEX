from fastapi import FastAPI
from routes.repo_routes import router

app = FastAPI()

app.include_router(router)