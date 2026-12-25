import logging

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from app.routers.filters import router as filters_router
from app.routers.ads import router as ads_router
from app.routers.restaurants import router as restaurants_router
from fastapi.staticfiles import StaticFiles
from app.config import STATIC_DIR
from app.routers.pages import router as pages_router
from app.routers import rca
from app.routers import analyst
from app.config import APP_DATABASE_MODE

from app.middleware.ai_protection import (
    AIProtectionMiddleware
)

from app.config import (
    APP_NAME,
    APP_VERSION,
    DATA_START_DATE,
    DATA_END_DATE
)

from app.services.database import check_database


logger = logging.getLogger(__name__)


app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description=(
        "Restaurant advertising incrementality, "
        "performance analytics and "
        "root cause intelligence."
    )
)
if APP_DATABASE_MODE == "production":

    app.add_middleware(
        AIProtectionMiddleware
)
app.include_router(rca.router)
app.include_router(filters_router)
app.include_router(ads_router)
app.include_router(restaurants_router)
app.include_router(analyst.router)
app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static"
)

app.include_router(pages_router)

@app.get("/api/info")
def home():

    return {
        "application": APP_NAME,
        "version": APP_VERSION,
        "status": "running",
        "data_period": {
            "start": DATA_START_DATE,
            "end": DATA_END_DATE
        },
        "documentation": "/docs"
    }


@app.get("/health")
def health():

    try:

        database = check_database()

        return {
            "status": "healthy",
            "application": APP_NAME,
            "database": database
        }

    except Exception:

        logger.exception(
            "Database health check failed"
        )

        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "application": APP_NAME,
                "database": {
                    "status": "unavailable"
                }
            }
        )
