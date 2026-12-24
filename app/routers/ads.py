from typing import Optional

from fastapi import APIRouter, HTTPException

from app.config import (
    DATA_START_DATE,
    DATA_END_DATE
)

from app.services.ads import (
    get_ads_overview,
    get_ads_breakdown,
    get_incrementality
)


router = APIRouter(
    prefix="/api/ads",
    tags=["Ads Team Dashboard"]
)


@router.get("/overview")
def ads_overview(
    start_date: str = DATA_START_DATE,
    end_date: str = DATA_END_DATE,
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    objective: Optional[str] = None
):

    try:

        return get_ads_overview(
            start_date=start_date,
            end_date=end_date,
            city=city,
            cuisine=cuisine,
            objective=objective
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@router.get("/breakdown")
def ads_breakdown(
    start_date: str = DATA_START_DATE,
    end_date: str = DATA_END_DATE,
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    objective: Optional[str] = None,
    group_by: str = "date"
):

    try:

        return get_ads_breakdown(
            start_date=start_date,
            end_date=end_date,
            city=city,
            cuisine=cuisine,
            objective=objective,
            group_by=group_by
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@router.get("/incrementality")
def ads_incrementality():

    try:

        return get_incrementality()

    except FileNotFoundError as error:

        raise HTTPException(
            status_code=503,
            detail=str(error)
        )
