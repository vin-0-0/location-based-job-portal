from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.companies import router as companies_router
from app.api.v1.jobs import router as jobs_router
from app.api.v1.tags import router as tags_router

from app.api.v1.public_jobs import router as public_jobs_router



app = FastAPI(
    title="Job Map Platform API",
    version="0.1.0",
    description="API for managing companies, branches, tags, and jobs.",
)

# Streamlit will run separately. Restrict origins before deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "X-Admin-API-Key"],
)

app.include_router(companies_router, prefix="/api/v1")
app.include_router(tags_router, prefix="/api/v1")
app.include_router(jobs_router, prefix="/api/v1")
app.include_router(public_jobs_router, prefix="/api/v1")

@app.get("/health")
def health_check():
    return {"status": "ok"}