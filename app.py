from __future__ import annotations

import html
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

from infographic import InfographicGenerator


ROOT = Path(__file__).parent
STATIC_DIR = ROOT / "static"
OUTPUT_DIR = STATIC_DIR / "generated"
GENERATOR = InfographicGenerator(OUTPUT_DIR)


def render_page(error: str = "", image_url: str = "", facts: list[str] | None = None) -> str:
    facts = facts or []
    facts_html = "".join(f"<li>{html.escape(f)}</li>" for f in facts)
    result_block = ""
    if image_url:
        result_block = f"""
          <div class=\"result\">
            <h2>Generated Infographic</h2>
            <img src=\"{html.escape(image_url)}\" alt=\"Generated infographic\" />
            <h3>Extracted insights</h3>
            <ul>{facts_html}</ul>
          </div>
        """

    error_html = f"<div class='error'>{html.escape(error)}</div>" if error else ""

    return f"""<!doctype html>
<html>
  <head>
    <meta charset=\"UTF-8\" />
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\" />
    <title>Infogen</title>
    <style>
      body{{font-family:Arial,sans-serif;background:#f3f7fc;margin:0;padding:0;color:#111827;}}
      .container{{max-width:1000px;margin:2rem auto;padding:0 1rem;}}
      .card{{background:#fff;border-radius:14px;box-shadow:0 8px 25px rgba(0,0,0,.08);padding:1.4rem;}}
      form{{display:grid;grid-template-columns:1fr auto;gap:.8rem;margin-top:1rem;}}
      input{{padding:.8rem;border:1px solid #d1d5db;border-radius:10px;}}
      button{{padding:.8rem 1.1rem;border:none;background:#2563eb;color:#fff;border-radius:10px;font-weight:700;}}
      .error{{margin-top:1rem;background:#fee2e2;color:#991b1b;border:1px solid #fecaca;padding:.7rem;border-radius:8px;}}
      .result{{margin-top:1.4rem;}}
      img{{max-width:900px;width:100%;border-radius:10px;border:1px solid #e5e7eb;}}
    </style>
  </head>
  <body>
    <div class=\"container\"><div class=\"card\">
      <h1>Infogen</h1>
      <p>Search the internet and auto-create an infographic from collected data.</p>
      <form method=\"POST\">
        <input name=\"query\" type=\"text\" required placeholder=\"e.g. AI market growth 2024\"/>
        <button type=\"submit\">Generate</button>
      </form>
      {error_html}
      {result_block}
    </div></div>
  </body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path.startswith("/static/"):
            self.serve_static()
            return

        body = render_page().encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        payload = self.rfile.read(length).decode("utf-8", errors="ignore")
        query = parse_qs(payload).get("query", [""])[0].strip()

        error = ""
        image_url = ""
        facts: list[str] = []

        if not query:
            error = "Please enter a query."
        else:
            try:
                data, path = GENERATOR.generate(query)
                image_url = "/" + path.relative_to(ROOT).as_posix()
                facts = data.facts
            except Exception as exc:  # noqa: BLE001
                error = f"Failed to generate infographic: {exc}"

        body = render_page(error=error, image_url=image_url, facts=facts).encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def serve_static(self) -> None:
        file_path = ROOT / self.path.lstrip("/")
        if not file_path.exists() or not file_path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        suffix = file_path.suffix.lower()
        mime = "image/svg+xml" if suffix == ".svg" else "application/octet-stream"

        content = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", 5000), Handler)
    print("Infogen running at http://127.0.0.1:5000")
    server.serve_forever()
