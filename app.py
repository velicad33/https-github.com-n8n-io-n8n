import json
import os
import shutil
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, urlsplit

from downloader import DownloadError, download_video

BASE_DIR = Path(__file__).resolve().parent
INDEX_FILE = BASE_DIR / "static" / "index.html"
MAX_BODY_SIZE = 16 * 1024


class AppHandler(BaseHTTPRequestHandler):
    server_version = "YouTubeDownloader/1.0"

    def do_GET(self):
        path = urlsplit(self.path).path
        if path in {"/", "/index.html"}:
            self.serve_index()
        elif path == "/health":
            self.send_json(200, {"status": "ok"})
        else:
            self.send_json(404, {"error": "Stranica nije pronađena."})

    def do_POST(self):
        if urlsplit(self.path).path != "/api/download":
            self.send_json(404, {"error": "Stranica nije pronađena."})
            return
        try:
            payload = self.read_json()
            with download_video(payload.get("url"), payload.get("format", "mp4")) as video:
                fallback_filename = f"youtube-video{video.path.suffix}"
                disposition = (
                    f'attachment; filename="{fallback_filename}"; '
                    f"filename*=UTF-8''{quote(video.filename)}"
                )
                self.send_response(200)
                self.send_header("Content-Type", video.content_type)
                self.send_header("Content-Disposition", disposition)
                self.send_header("Content-Length", str(video.path.stat().st_size))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                with video.path.open("rb") as source:
                    shutil.copyfileobj(source, self.wfile)
        except DownloadError as exc:
            self.send_json(400, {"error": str(exc)})
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception as exc:
            self.log_error("Neočekivana greška: %s", exc)
            self.send_json(500, {"error": "Došlo je do greške na serveru."})

    def read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise DownloadError("Neispravno Content-Length zaglavlje.") from None
        if length <= 0 or length > MAX_BODY_SIZE:
            raise DownloadError("Neispravna veličina zahteva.")
        try:
            payload = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise DownloadError("Telo zahteva mora biti validan JSON.") from None
        if not isinstance(payload, dict):
            raise DownloadError("Telo zahteva mora biti JSON objekat.")
        return payload

    def serve_index(self):
        try:
            content = INDEX_FILE.read_bytes()
        except OSError:
            self.send_json(500, {"error": "Početna stranica nije dostupna."})
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def send_json(self, status, payload):
        content = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)


def main():
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer(("127.0.0.1", port), AppHandler)
    print(f"Aplikacija je dostupna na http://127.0.0.1:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
