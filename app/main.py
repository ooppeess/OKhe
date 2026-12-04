"""Local synthetic-data workbench."""
from urllib.parse import unquote
import secrets

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from app.import_store import BillStore, MAX_BYTES

from app.paths import resource_root, database_path

ROOT = resource_root()


class CaseInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)


def create_app(db_path):
    app = FastAPI(title="OKhe", version="2.0.0.dev1", docs_url=None,
                  redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
    token = secrets.token_urlsafe(32)

    def store():
        return BillStore(db_path)

    @app.middleware("http")
    async def local_boundary(request, call_next):
        origin = request.headers.get("origin")
        expected = "http://" + request.headers.get("host", "")
        if origin is not None and origin != expected:
            return JSONResponse({"detail": "Origin rejected"}, status_code=403)
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            if not secrets.compare_digest(request.headers.get("x-okhe-token", ""), token):
                return JSONResponse({"detail": "Request token rejected"}, status_code=403)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"
        return response

    @app.get("/")
    def index():
        return FileResponse(ROOT / "templates" / "index.html")

    @app.get("/api/health")
    def health():
        return {"status": "ok", "phase": 1, "analysis_ready": False}

    @app.get("/api/session")
    def session():
        return {"token": token}

    @app.get("/api/cases")
    def cases():
        return store().list(include_archived=True)

    @app.post("/api/cases", status_code=201)
    def create_case(body: CaseInput):
        try:
            return {"id": store().create(body.name)}
        except ValueError:
            raise HTTPException(400, "案件名称无效") from None

    @app.post("/api/cases/{case_id}/archive")
    def archive(case_id: str):
        try:
            store().archive(case_id)
        except KeyError:
            raise HTTPException(404, "案件不存在") from None
        return {"archived": True}

    @app.post("/api/cases/{case_id}/import")
    async def import_bill(case_id: str, request: Request):
        if request.headers.get("content-type") != "application/octet-stream":
            raise HTTPException(415, "请选择账单文件")
        raw = bytearray()
        async for chunk in request.stream():
            if len(raw) + len(chunk) > MAX_BYTES:
                raise HTTPException(413, "文件超过10 MiB")
            raw.extend(chunk)
        try:
            file_id, count = await run_in_threadpool(
                lambda: store().import_tsv(case_id, unquote(request.headers.get("x-filename", "")),
                                          bytes(raw), request.headers.get("x-encoding", "utf-8-sig")))
        except KeyError:
            raise HTTPException(404, "案件不存在") from None
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from None
        return {"file_id": file_id, "count": count}

    @app.get("/api/cases/{case_id}/transactions")
    def transactions(case_id: str):
        s = store()
        try:
            s.get(case_id)
        except KeyError:
            raise HTTPException(404, "案件不存在") from None
        with s.connection() as db:
            rows = db.execute(
                "SELECT transaction_time,transaction_id,direction,amount_fen,source_row "
                "FROM transactions WHERE case_id=? ORDER BY source_file_id,source_row LIMIT 101",
                (case_id,)).fetchall()
        return {"truncated": len(rows) > 100, "rows": [
            {**dict(row), "amount_fen": str(row["amount_fen"]),
             "amount_yuan": f'{row["amount_fen"] // 100}.{row["amount_fen"] % 100:02d}'}
            for row in rows[:100]]}

    return app


app = create_app(database_path())

def run():
    uvicorn.run(app, host="127.0.0.1", port=8000, reload=False, access_log=False)


if __name__ == "__main__":
    run()
