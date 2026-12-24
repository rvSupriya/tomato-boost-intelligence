from fastapi import APIRouter, HTTPException
from app.services.restaurants import get_restaurant_options

from app.config import (
    DATA_START_DATE,
    DATA_END_DATE
)

from app.services.restaurants import (
    get_restaurant_overview,
    get_restaurant_trends,
    get_restaurant_peers
)


router = APIRouter(
    prefix="/api/restaurants",
    tags=["Restaurant Dashboard"]
)

@router.get("/options")
def restaurant_options():

    return get_restaurant_options()


@router.get("/{restaurant_id}/overview")
def restaurant_overview(
    restaurant_id: str,
    start_date: str = DATA_START_DATE,
    end_date: str = DATA_END_DATE
):

    try:

        return get_restaurant_overview(
            restaurant_id,
            start_date,
            end_date
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@router.get("/{restaurant_id}/trends")
def restaurant_trends(
    restaurant_id: str,
    start_date: str = DATA_START_DATE,
    end_date: str = DATA_END_DATE
):

    try:

        return get_restaurant_trends(
            restaurant_id,
            start_date,
            end_date
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@router.get("/{restaurant_id}/peers")
def restaurant_peers(
    restaurant_id: str,
    start_date: str = DATA_START_DATE,
    end_date: str = DATA_END_DATE
):

    try:

        return get_restaurant_peers(
            restaurant_id,
            start_date,
            end_date
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )
