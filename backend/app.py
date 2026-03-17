from fastapi import FastAPI
from routes.repo_routes import router
from routes.scan_routes import router as scan_router

app = FastAPI()

app.include_router(router)
app.include_router(scan_router)