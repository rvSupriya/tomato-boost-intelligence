from fastapi import APIRouter, Request

from fastapi.responses import HTMLResponse

from fastapi.templating import Jinja2Templates

from app.config import (
    TEMPLATES_DIR,
    APP_VERSION
)


router = APIRouter(
    include_in_schema=False
)

templates = Jinja2Templates(
    directory=str(TEMPLATES_DIR)
)


def render_page(
    request,
    template_name,
    page_name,
    active_page,
    description=""
):

    return templates.TemplateResponse(
        request=request,
        name=template_name,
        context={
            "page_name": page_name,
            "active_page": active_page,
            "description": description,
            "app_version": APP_VERSION
        }
    )


@router.get("/", response_class=HTMLResponse)
def home_page(request: Request):

    return render_page(
        request,
        "home.html",
        "Overview",
        "home"
    )


@router.get("/ads", response_class=HTMLResponse)
def ads_page(request: Request):

    return render_page(
        request,
        "workspace.html",
        "Ads Team Dashboard",
        "ads",
        "Advertising performance and incrementality intelligence."
    )


@router.get("/restaurant", response_class=HTMLResponse)
def restaurant_page(request: Request):

    return render_page(
        request,
        "workspace.html",
        "Restaurant Dashboard",
        "restaurant",
        "Restaurant performance and peer benchmarking."
    )


@router.get("/incidents", response_class=HTMLResponse)
def incidents_page(request: Request):

    return render_page(
        request,
        "workspace.html",
        "Root Cause Intelligence",
        "incidents",
        "Investigate the Kolkata Week-21 GMV anomaly."
    )


@router.get("/analyst", response_class=HTMLResponse)
def analyst_page(request: Request):

    return render_page(
        request,
        "workspace.html",
        "AI Analyst",
        "analyst",
        "Ask natural language questions about marketplace performance."
    )