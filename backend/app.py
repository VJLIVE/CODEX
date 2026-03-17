from fastapi import FastAPI
from routes.repo_routes import router
from routes.scan_routes import router as scan_router
from routes.search_routes import router as search_router

app = FastAPI()

app.include_router(router)
app.include_router(scan_router)
app.include_router(search_router)