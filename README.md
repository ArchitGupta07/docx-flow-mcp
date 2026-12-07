# docx-flow-mcp

FastMCP server for [docx-flow-be](../docx-flow-be). Wraps its token-authenticated API.

## Tools
| Tool | Backend endpoint | Scope needed |
|------|------------------|--------------|
| `docx_to_pdf` | `POST /file-convertor/convert/docx-to-pdf` | `conversion:docx_to_pdf` |
| `images_to_pdf` | `POST /file-convertor/convert/img-to-pdf` | `conversion:img_to_pdf` |
| `compress_file` | `POST /file-compressor/compress` | `compression:compress` |
| `backend_health` | `GET /health` | – |

Files in: `file_path` (under `FILES_DIR`), `file_url`, or `file_base64`+`filename`.
Files out: written to `OUTPUT_DIR`; base64 also returned when ≤ `MAX_INLINE_BYTES`.

## Auth
Backend bearer token: `DOCX_FLOW_API_TOKEN` env, or client `Authorization: Bearer ...` header on the HTTP transport (wins over env).

## Run
```bash
cp .env.example .env   # set token
# local stdio
pip install -e . && MCP_TRANSPORT=stdio docx-flow-mcp
# docker (HTTP at http://localhost:8000/mcp)
docker compose up --build
```

Claude Code: `claude mcp add --transport http docx-flow http://localhost:8000/mcp`
# docx-flow-mcp
