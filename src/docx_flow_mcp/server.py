import json
import re
from typing import Annotated, Literal

import httpx
from fastmcp import FastMCP
from pydantic import Field

from .client import load_file, post_multipart, save_output
from .config import settings

mcp = FastMCP(
    name="docx-flow",
    instructions=(
        "Tools for docx-flow: convert DOCX/images to PDF and compress files. "
        "Give each file via exactly one of file_path (relative to the shared files dir), "
        "file_url, or file_base64 (+ filename). Results are written to the output dir "
        "and returned as output_path (plus base64 when small)."
    ),
)

@mcp.custom_route("/health", methods=["GET"])
async def health(request):
    from starlette.responses import JSONResponse

    return JSONResponse({"status": "ok"})


PathArg = Annotated[str | None, Field(description="Path inside the shared files dir")]
UrlArg = Annotated[str | None, Field(description="HTTP(S) URL to download the file from")]
B64Arg = Annotated[str | None, Field(description="Base64 file content (needs filename)")]
NameArg = Annotated[str | None, Field(description="Filename, required for file_base64")]


@mcp.tool
async def docx_to_pdf(
    file_path: PathArg = None,
    file_url: UrlArg = None,
    file_base64: B64Arg = None,
    filename: NameArg = None,
) -> dict:
    """Convert a .docx file to PDF."""
    f = await load_file(file_path, file_url, file_base64, filename)
    r = await post_multipart("/file-convertor/convert/docx-to-pdf", [("file", f)])
    return save_output(re.sub(r"\.docx$", "", f.name, flags=re.I) + ".pdf", r.content)


@mcp.tool
async def images_to_pdf(
    file_paths: Annotated[list[str] | None, Field(description="Image paths inside files dir")] = None,
    file_urls: Annotated[list[str] | None, Field(description="Image URLs")] = None,
    rotations: Annotated[
        list[int] | None, Field(description="Per-image rotation degrees (0/90/180/270)")
    ] = None,
) -> dict:
    """Merge one or more images (JPEG/PNG/WebP...) into a single PDF, in order."""
    files = []
    for p in file_paths or []:
        files.append(("files", await load_file(p, None, None, None)))
    for u in file_urls or []:
        files.append(("files", await load_file(None, u, None, None)))
    if not files:
        from fastmcp.exceptions import ToolError
        raise ToolError("Provide file_paths and/or file_urls")
    data = {"rotations": [str(x) for x in rotations]} if rotations else None
    r = await post_multipart("/file-convertor/convert/img-to-pdf", files, data)
    return save_output("Images_to_PDF.pdf", r.content)


@mcp.tool
async def compress_file(
    file_type: Annotated[Literal["image", "pdf", "docx"], Field(description="Kind of file")],
    quality: Literal["low", "medium", "high"] = "medium",
    file_path: PathArg = None,
    file_url: UrlArg = None,
    file_base64: B64Arg = None,
    filename: NameArg = None,
) -> dict:
    """Compress an image, PDF or DOCX. Returns output plus compression stats."""
    f = await load_file(file_path, file_url, file_base64, filename)
    r = await post_multipart(
        "/file-compressor/compress",
        [("file", f)],
        {"file_type": file_type, "quality": quality},
    )
    cd = r.headers.get("content-disposition", "")
    m = re.search(r'filename="([^"]+)"', cd)
    out = save_output(m.group(1) if m else f"compressed_{f.name}", r.content)
    stats = r.headers.get("x-compression-stats")
    if stats:
        try:
            out["stats"] = json.loads(stats)
        except ValueError:
            pass
    return out


@mcp.tool
async def backend_health() -> dict:
    """Check docx-flow backend health."""
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.get(f"{settings.DOCX_FLOW_API_URL}/health")
    return {"status_code": r.status_code, "body": r.json() if r.content else None}


def main() -> None:
    if settings.MCP_TRANSPORT == "http":
        mcp.run(transport="http", host=settings.MCP_HOST, port=settings.MCP_PORT, path=settings.MCP_PATH)
    else:
        mcp.run()


if __name__ == "__main__":
    main()
