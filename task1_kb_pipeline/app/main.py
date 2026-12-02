from fastapi import FastAPI
from app.monitoring import get_metrics
from app.api.document import router as document_router
from contextlib import asynccontextmanager
from app.background_scheduler import start_scheduler, scheduler

@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield
    if scheduler.running:
        scheduler.shutdown(wait=False)

# app is an object for FastApi class..so all the functions/methods of the class can be accessed through the object in the code...eg line 12
app = FastAPI(
    title="Knowledge Base Pipeline",
    lifespan=lifespan
)

@app.get("/")
def home():
    return {"message": "Knowledge Base Pipeline is running"}


@app.get("/monitoring/metrics")
def monitoring_metrics():
    return get_metrics()

app.include_router(document_router)