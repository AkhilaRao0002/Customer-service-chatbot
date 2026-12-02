
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from app.api.evidence import (
    ACTIVE_UPLOADS,
    router as evidence_router,
)
from app.retention import cleanup_expired_uploads


logger = logging.getLogger(__name__)

# Run the cleanup task every 15 minutes.
CLEANUP_INTERVAL_SECONDS = 15 * 60


async def cleanup_loop():
    """Periodically remove uploads that have exceeded retention."""
    while True:
        try:
            deleted_count = await asyncio.to_thread(
                cleanup_expired_uploads,
                protected_paths=ACTIVE_UPLOADS,
            )

            if deleted_count:
                logger.info(
                    "Expired upload cleanup completed. "
                    "Deleted files: %s",
                    deleted_count,
                )

        except Exception:
            logger.exception("The upload cleanup task failed.")

        await asyncio.sleep(CLEANUP_INTERVAL_SECONDS)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Start background cleanup when the API starts."""
    cleanup_task = asyncio.create_task(cleanup_loop())

    try:
        yield
    finally:
        cleanup_task.cancel()

        try:
            await cleanup_task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="Customer Evidence Analyzer",
    description=(
        "Analyze customer messages and uploaded evidence "
        "such as invoices, screenshots and PDFs."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(evidence_router)


@app.get("/")
def root():
    return {
        "status": "running",
        "service": "Customer Evidence Analyzer",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}
