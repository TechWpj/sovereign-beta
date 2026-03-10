"""Media Processing Tool — YouTube audio extraction via yt-dlp."""
from __future__ import annotations

import logging
import os
from typing import Any, Dict

from sovereign_titan.tools.base import BaseTool, ToolResult


class MediaProcessingTool(BaseTool):
    """Download and process media from URLs (e.g., YouTube audio extraction)."""

    name = "media_processing"
    description = (
        "Process media from URLs. Actions: 'download_audio' (extract audio from "
        "a YouTube or video URL and save to the workspace for transcription)."
    )
    parameters = {
        "url": {
            "type": "string",
            "description": "The media URL (e.g., YouTube video URL)",
            "required": True,
        },
        "action": {
            "type": "string",
            "description": "Action to perform: 'download_audio'",
            "required": False,
        },
    }

    def __init__(self):
        super().__init__()
        self.logger = logging.getLogger("MediaProcessing")
        self._output_dir = os.path.join(".", "workspace", "media")

    def execute(self, url: str, action: str = "download_audio", **kwargs) -> ToolResult:
        action = action.lower().strip()

        if action == "download_audio":
            return self._download_audio(url)

        return ToolResult(False, None, f"Unknown action '{action}'. Use: download_audio")

    def _download_audio(self, url: str) -> ToolResult:
        try:
            import yt_dlp
        except ImportError:
            return ToolResult(
                False, None,
                "yt-dlp is not installed. Run: pip install yt-dlp",
            )

        os.makedirs(self._output_dir, exist_ok=True)

        outtmpl = os.path.join(self._output_dir, "%(title)s.%(ext)s")
        ydl_opts = {
            "format": "bestaudio/best",
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                },
            ],
            "outtmpl": outtmpl,
            "quiet": True,
            "no_warnings": True,
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                title = info.get("title", "unknown")
                # yt-dlp changes extension after postprocessing
                expected_path = os.path.join(self._output_dir, f"{title}.mp3")

                # Find the actual file if title has special chars
                if not os.path.exists(expected_path):
                    for f in os.listdir(self._output_dir):
                        if f.endswith(".mp3"):
                            expected_path = os.path.join(self._output_dir, f)
                            break

                size = os.path.getsize(expected_path) if os.path.exists(expected_path) else 0
                return ToolResult(
                    True,
                    f"Audio downloaded: {expected_path} ({size:,} bytes)",
                    metadata={
                        "path": expected_path,
                        "title": title,
                        "size": size,
                        "url": url,
                    },
                )
        except Exception as exc:
            return ToolResult(False, None, f"Audio download failed: {exc}")
