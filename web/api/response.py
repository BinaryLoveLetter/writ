from typing import Any, Optional
from fastapi.responses import JSONResponse


def api_success(data: Any = None, message: str = "", status_code: int = 200) -> dict:
    return {"success": True, "data": data, "message": message}


def api_error(message: str, status_code: int = 400, data: Any = None) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"success": False, "data": data, "message": message}
    )


def api_paginated(data: Any, pagination: dict, message: str = "") -> dict:
    return {"success": True, "data": data, "pagination": pagination, "message": message}
