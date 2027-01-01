from __future__ import annotations

import subprocess
import sys
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
    "www.youtu.be",
}
FORMAT_SELECTORS = {
    "mp4": "best[ext=mp4][height<=1080]/best[height<=1080]/best",
    "webm": "best[ext=webm][height<=1080]/best[height<=1080]/best",
}
DOWNLOAD_TIMEOUT_SECONDS = 300


class DownloadError(Exception):
    pass


@dataclass(frozen=True)
class DownloadedVideo:
    path: Path
    filename: str
    content_type: str


def validate_youtube_url(url: str) -> str:
    if not isinstance(url, str) or not url.strip():
        raise DownloadError("Unesite YouTube link.")
    try:
        parsed = urlparse(url.strip())
        hostname = parsed.hostname
    except ValueError:
        raise DownloadError("Neispravan YouTube link.") from None
    if (
        parsed.scheme not in {"http", "https"}
        or hostname not in YOUTUBE_HOSTS
        or parsed.username
        or parsed.password
    ):
        raise DownloadError("Link mora biti validan YouTube link.")
    return url.strip()


def get_format_selector(format_name: str) -> str:
    try:
        return FORMAT_SELECTORS[format_name]
    except (KeyError, TypeError):
        raise DownloadError("Izaberite MP4 ili WebM format.") from None


@contextmanager
def download_video(url: str, format_name: str):
    valid_url = validate_youtube_url(url)
    selector = get_format_selector(format_name)
    with tempfile.TemporaryDirectory(prefix="youtube-downloader-") as temp_dir:
        output_template = str(Path(temp_dir) / "%(title)s [%(id)s].%(ext)s")
        command = [
            sys.executable,
            "-m",
            "yt_dlp",
            "--no-playlist",
            "--no-progress",
            "--no-part",
            "--format",
            selector,
            "--output",
            output_template,
            "--restrict-filenames",
            valid_url,
        ]
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=DOWNLOAD_TIMEOUT_SECONDS,
                check=False,
            )
        except subprocess.TimeoutExpired:
            raise DownloadError("Preuzimanje je trajalo predugo.") from None
        except OSError as exc:
            raise DownloadError(f"Neuspešno pokretanje yt-dlp: {exc}") from None
        files = [path for path in Path(temp_dir).iterdir() if path.is_file()]
        output = (result.stderr or result.stdout).strip()
        if result.returncode != 0 or not files:
            if "No module named yt_dlp" in output:
                raise DownloadError(
                    "yt-dlp nije instaliran. Instalirajte zavisnosti iz requirements.txt."
                )
            details = output.splitlines()
            message = details[-1] if details else "yt-dlp nije uspeo da preuzme video."
            raise DownloadError(message)
        if len(files) != 1:
            raise DownloadError("Preuzimanje nije vratilo očekivan fajl.")
        path = files[0]
        content_types = {
            ".mp4": "video/mp4",
            ".webm": "video/webm",
        }
        yield DownloadedVideo(
            path=path,
            filename=path.name,
            content_type=content_types.get(path.suffix.lower(), "application/octet-stream"),
        )
