from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
import sys
from dotenv import load_dotenv

# Ensure repo root is on sys.path so existing src/ modules can be imported
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.append(REPO_ROOT)

load_dotenv(os.path.join(REPO_ROOT, '.env'))

from app.api.routes.fsr import router as fsr_router
from app.api.routes.auth import router as auth_router
from app.api.routes.users import router as users_router
from app.api.routes.documents import router as documents_router
from app.api.routes.payments import router as payments_router
from app.api.routes.jobs import router as jobs_router
from app.api.routes.cloudinary import router as cloudinary_router

app = FastAPI(title="ReportSaarthi API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"status": "ok"}

app.include_router(fsr_router, prefix="/fsr", tags=["fsr"])
app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(users_router, prefix="/users", tags=["users"])
app.include_router(documents_router, prefix="/documents", tags=["documents"])
app.include_router(payments_router, prefix="/payments", tags=["payments"])
app.include_router(jobs_router, prefix="/jobs", tags=["jobs"])
app.include_router(cloudinary_router, prefix="/cloudinary", tags=["cloudinary"])
