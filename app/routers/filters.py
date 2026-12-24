from typing import Optional

from fastapi import (
    APIRouter,
    HTTPException
)

from app.services.filters import (
    get_filter_options,
    get_restaurants
)


router = APIRouter(
    prefix="/api/filters",
    tags=["Dashboard Filters"]
)


@router.get("/options")
def filter_options():

    return get_filter_options()


@router.get("/restaurants")
def restaurant_options(
    city: Optional[str] = None,
    cuisine: Optional[str] = None
):

    try:

        restaurants = get_restaurants(
            city=city,
            cuisine=cuisine
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    return {
        "count": len(restaurants),
        "restaurants": restaurants
    }
