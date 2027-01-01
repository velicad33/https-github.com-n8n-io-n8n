import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from downloader import DownloadError, download_video, validate_youtube_url


class ValidateYouTubeUrlTests(unittest.TestCase):
    def test_accepts_youtube_urls(self):
        urls = [
            "https://www.youtube.com/watch?v=abc123",
            "https://youtube.com/shorts/abc123",
            "https://m.youtube.com/watch?v=abc123",
            "https://youtu.be/abc123",
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(validate_youtube_url(url), url)

    def test_rejects_non_youtube_urls(self):
        urls = [
            "",
            "not a url",
            "https://example.com/watch?v=abc123",
            "https://youtube.com.example.com/watch?v=abc123",
            "https://youtube.com@example.com/watch?v=abc123",
            "https://user@youtube.com/watch?v=abc123",
            "ftp://youtube.com/watch?v=abc123",
        ]
        for url in urls:
            with self.subTest(url=url):
                with self.assertRaises(DownloadError):
                    validate_youtube_url(url)


class DownloadVideoTests(unittest.TestCase):
    @patch("downloader.subprocess.run")
    def test_downloads_video(self, run_mock):
        def fake_run(command, **kwargs):
            output_template = Path(command[command.index("--output") + 1])
            output = output_template.parent / "Test_video_[abc123].mp4"
            output.write_bytes(b"video content")
            return subprocess.CompletedProcess(command, 0, "", "")

        run_mock.side_effect = fake_run
        with download_video("https://www.youtube.com/watch?v=abc123", "mp4") as video:
            self.assertEqual(video.path.read_bytes(), b"video content")
            self.assertEqual(video.filename, "Test_video_[abc123].mp4")
            self.assertEqual(video.content_type, "video/mp4")
            path = video.path
        self.assertFalse(path.exists())
        command = run_mock.call_args.args[0]
        self.assertIn("--no-playlist", command)
        self.assertEqual(command[-1], "https://www.youtube.com/watch?v=abc123")

    @patch("downloader.subprocess.run")
    def test_reports_yt_dlp_errors(self, run_mock):
        run_mock.return_value = subprocess.CompletedProcess(
            [], 1, "", "ERROR: Video unavailable"
        )
        with self.assertRaisesRegex(DownloadError, "Video unavailable"):
            with download_video("https://youtu.be/abc123", "mp4"):
                pass

    @patch("downloader.subprocess.run")
    def test_rejects_unknown_format(self, run_mock):
        with self.assertRaisesRegex(DownloadError, "MP4 ili WebM"):
            with download_video("https://youtu.be/abc123", "avi"):
                pass
        run_mock.assert_not_called()

    @patch("downloader.subprocess.run")
    def test_reports_timeout(self, run_mock):
        run_mock.side_effect = subprocess.TimeoutExpired("yt-dlp", 300)
        with self.assertRaisesRegex(DownloadError, "trajalo predugo"):
            with download_video("https://youtu.be/abc123", "mp4"):
                pass


if __name__ == "__main__":
    unittest.main()
