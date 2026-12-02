
from fastapi import FastAPI

from app.api.chat import router as chat_router
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="LearnSphere RAG Knowledge Assistant",
    description=(
        "A source-grounded knowledge assistant with access control, "
        "policy date filtering, and version handling."
    ),
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-API-Key"],
)
app.include_router(chat_router)


@app.get("/")
def root():
    return {
        "message": "LearnSphere Knowledge Assistant API",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {"status": "ok"}
