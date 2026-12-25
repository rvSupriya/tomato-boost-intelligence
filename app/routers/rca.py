import logging
from datetime import date

from fastapi import APIRouter, HTTPException, Query

from app.services.rca import get_rca_results
from app.services.incident_monitor import get_monitor, get_detail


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

# General monitor uses read-only city and platform marts. The legacy route
# above remains the source of the validated Kolkata investigation.
@router.get("/monitor")
def monitor_results():
    try:
        return get_monitor()
    except Exception:
        logger.exception("Unable to load incident monitor")
        raise HTTPException(
            status_code=503,
            detail="Incident monitoring data is unavailable."
        )


@router.get("/investigate")
def investigate(
    city: str = Query(..., min_length=1, max_length=50),
    week_start: date = Query(...)
):
    try:
        result = get_detail(city, week_start)
    except Exception:
        logger.exception("Unable to load incident investigation")
        raise HTTPException(
            status_code=503,
            detail="Incident investigation data is unavailable."
        )
    if result is None:
        raise HTTPException(
            status_code=404,
            detail="No data is available for that city and week start date."
        )
    return result
