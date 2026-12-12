"""
Data Sources API: add / test / edit / remove databases from the app.

    GET    /api/sources                 list databases + live status
    POST   /api/sources/databases       list databases on a server   (body: connection spec)
    POST   /api/sources/tables          list tables in a database    (body: connection spec)
    POST   /api/sources/columns         columns + suggested mapping  (body: spec with table)
    POST   /api/sources/test            test a full spec, 3 sample rows
    POST   /api/sources                 save (create or edit) a database
    POST   /api/sources/{name}/enabled  switch on/off      (body: {"enabled": true})
    DELETE /api/sources/{name}          remove (moved to sources.d/.removed)
    POST   /api/sources/reload          re-read config.yaml + sources.d

If admin.pin is set in config.yaml, changes need header  X-Admin-Pin.
Add to main.py:
    from backend.api import sources as sources_api
    app.include_router(sources_api.router)
"""
from typing import Any, Dict, Optional

from fastapi import APIRouter, Body, Header, HTTPException
from fastapi.concurrency import run_in_threadpool

from backend.services import source_admin as sa

router = APIRouter(prefix="/api/sources", tags=["sources"])


def _guard(pin: Optional[str]) -> None:
    if not sa.check_pin(pin):
        raise HTTPException(status_code=403, detail="Wrong or missing admin PIN.")


async def _call(fn, *args, **kw):
    """Run blocking DB work off the event loop and turn errors into a clean 400."""
    try:
        return await run_in_threadpool(fn, *args, **kw)
    except HTTPException:
        raise
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"{type(e).__name__}: {str(e)[:600]}")


@router.get("")
async def list_sources(status: bool = True):
    return await _call(sa.list_sources, status)


@router.post("/databases")
async def list_databases(spec: Dict[str, Any] = Body(...), x_admin_pin: Optional[str] = Header(None)):
    _guard(x_admin_pin)
    return {"databases": await _call(sa.list_databases, spec)}


@router.post("/tables")
async def list_tables(spec: Dict[str, Any] = Body(...), x_admin_pin: Optional[str] = Header(None)):
    _guard(x_admin_pin)
    return {"tables": await _call(sa.list_tables, spec)}


@router.post("/columns")
async def list_columns(spec: Dict[str, Any] = Body(...), x_admin_pin: Optional[str] = Header(None)):
    _guard(x_admin_pin)
    return await _call(sa.list_columns, spec)


@router.post("/test")
async def test_source(spec: Dict[str, Any] = Body(...), x_admin_pin: Optional[str] = Header(None)):
    _guard(x_admin_pin)
    return await _call(sa.test_source, spec)


@router.post("/reload")
async def reload_sources(x_admin_pin: Optional[str] = Header(None)):
    _guard(x_admin_pin)
    return await _call(sa.reload)


@router.post("")
async def save_source(spec: Dict[str, Any] = Body(...), x_admin_pin: Optional[str] = Header(None)):
    _guard(x_admin_pin)
    res = await _call(sa.save_source, spec)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error"))
    return res


@router.post("/{name}/enabled")
async def set_enabled(name: str, body: Dict[str, Any] = Body(...),
                      x_admin_pin: Optional[str] = Header(None)):
    _guard(x_admin_pin)
    res = await _call(sa.set_enabled, name, bool(body.get("enabled")))
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error"))
    return res


@router.delete("/{name}")
async def remove_source(name: str, x_admin_pin: Optional[str] = Header(None)):
    _guard(x_admin_pin)
    res = await _call(sa.remove_source, name)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error"))
    return res
