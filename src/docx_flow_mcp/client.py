"""Thin async client for docx-flow-be authenticated API."""
import base64
import mimetypes
import re
from dataclasses import dataclass
from pathlib import Path

import httpx
from fastmcp.exceptions import ToolError
from fastmcp.server.dependencies import get_http_headers

from .config import settings


@dataclass
class FileInput:
    name: str
    data: bytes
    content_type: str


def _auth_headers() -> dict[str, str]:
    # Prefer caller's Authorization header (HTTP transport), else env token.
    try:
        incoming = get_http_headers().get("authorization", "")
    except Exception:
        incoming = ""
    if incoming:
        return {"Authorization": incoming}
    if settings.DOCX_FLOW_API_TOKEN:
        return {"Authorization": f"Bearer {settings.DOCX_FLOW_API_TOKEN}"}
    raise ToolError("No API token: set DOCX_FLOW_API_TOKEN or send an Authorization header")


def _safe_path(raw: str) -> Path:
    base = settings.FILES_DIR.resolve()
    p = (base / raw).resolve() if not Path(raw).is_absolute() else Path(raw).resolve()
    if base != p and base not in p.parents:
        raise ToolError(f"Path must be inside {base}")
    if not p.is_file():
        raise ToolError(f"File not found: {p}")
    return p


async def load_file(
    file_path: str | None, file_url: str | None, file_base64: str | None, filename: str | None
) -> FileInput:
    given = [x for x in (file_path, file_url, file_base64) if x]
    if len(given) != 1:
        raise ToolError("Provide exactly one of file_path, file_url, file_base64")

    if file_path:
        p = _safe_path(file_path)
        data, name = p.read_bytes(), p.name
    elif file_url:
        async with httpx.AsyncClient(follow_redirects=True, timeout=60) as c:
            r = await c.get(file_url)
        if r.status_code >= 400:
            raise ToolError(f"Download failed ({r.status_code}) for {file_url}")
        data = r.content
        name = filename or Path(file_url.split("?")[0]).name or "file"
    else:
        if not filename:
            raise ToolError("filename required with file_base64")
        try:
            data = base64.b64decode(file_base64 or "", validate=True)
        except Exception:
            raise ToolError("file_base64 is not valid base64")
        name = filename

    name = filename or name
    ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
    return FileInput(name=name, data=data, content_type=ctype)


async def post_multipart(
    path: str,
    files: list[tuple[str, FileInput]],
    data: dict | None = None,
) -> httpx.Response:
    headers = _auth_headers()
    multipart = [(field, (f.name, f.data, f.content_type)) for field, f in files]
    async with httpx.AsyncClient(timeout=settings.REQUEST_TIMEOUT_SECONDS) as c:
        try:
            r = await c.post(
                f"{settings.DOCX_FLOW_API_URL}{path}",
                files=multipart,
                data=data or {},
                headers=headers,
            )
        except httpx.HTTPError as e:
            raise ToolError(f"Backend unreachable: {e}")
    if r.status_code >= 400:
        try:
            detail = r.json().get("detail", r.text)
        except Exception:
            detail = r.text
        raise ToolError(f"Backend error {r.status_code}: {detail}")
    return r


def save_output(name: str, content: bytes) -> dict:
    """Persist result to OUTPUT_DIR; inline base64 if small."""
    settings.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", name) or "output"
    out = settings.OUTPUT_DIR / safe
    i = 1
    while out.exists():
        out = settings.OUTPUT_DIR / f"{out.stem.rsplit('__', 1)[0]}__{i}{out.suffix}"
        i += 1
    out.write_bytes(content)
    result = {"output_path": str(out), "size_bytes": len(content)}
    if len(content) <= settings.MAX_INLINE_BYTES:
        result["base64"] = base64.b64encode(content).decode()
    return result
