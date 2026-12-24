import logging

from fastapi import APIRouter, HTTPException

from app.services.rca import get_rca_results


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/rca",
    tags=["Root Cause Intelligence"]
)


@router.get("/incident")
def incident_results():

    try:

        return get_rca_results()

    except FileNotFoundError:

        logger.exception(
            "Required RCA output files are unavailable"
        )

        raise HTTPException(
            status_code=503,
            detail="Root cause analysis results are unavailable."
        )

    except Exception:

        logger.exception(
            "Unable to load RCA results"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to load root cause analysis."
        )