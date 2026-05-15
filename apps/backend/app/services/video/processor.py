"""
FFmpeg-based video processor service.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import structlog

logger = structlog.get_logger(__name__)


class VideoProcessor:
    """
    Wraps ffmpeg-python for metadata probing and thumbnail generation.
    """

    def __init__(self, clip_id: str, file_path: str):
        self.clip_id = clip_id
        self.file_path = file_path
        self.path = Path(file_path)

    def probe_metadata(self) -> dict:
        """Use ffprobe to extract video metadata."""
        import json
        import ffmpeg

        logger.info("video.probe", clip_id=self.clip_id)
        try:
            probe = ffmpeg.probe(self.file_path)
        except ffmpeg.Error as exc:
            raise RuntimeError(f"ffprobe failed: {exc.stderr.decode()}") from exc

        video_stream = next(
            (s for s in probe["streams"] if s["codec_type"] == "video"), None
        )
        audio_stream = next(
            (s for s in probe["streams"] if s["codec_type"] == "audio"), None
        )

        duration = float(probe["format"].get("duration", 0))
        width = int(video_stream.get("width", 0)) if video_stream else None
        height = int(video_stream.get("height", 0)) if video_stream else None

        fps = None
        if video_stream and "r_frame_rate" in video_stream:
            num, den = video_stream["r_frame_rate"].split("/")
            fps = round(int(num) / int(den), 3) if int(den) else None

        metadata = {
            "duration": duration,
            "width": width,
            "height": height,
            "fps": fps,
            "codec": video_stream.get("codec_name") if video_stream else None,
            "audio_codec": audio_stream.get("codec_name") if audio_stream else None,
            "size_bytes": int(probe["format"].get("size", 0)),
            "bitrate": int(probe["format"].get("bit_rate", 0)),
        }
        logger.info("video.probe.done", clip_id=self.clip_id, **metadata)
        return metadata

    def generate_thumbnail(self, at_second: float = 1.0) -> str:
        """Extract a single frame as JPEG thumbnail."""
        import ffmpeg

        thumb_dir = self.path.parent / "thumbnails"
        thumb_dir.mkdir(parents=True, exist_ok=True)
        thumb_path = thumb_dir / f"{self.clip_id}.jpg"

        logger.info("video.thumbnail", clip_id=self.clip_id)
        (
            ffmpeg
            .input(self.file_path, ss=at_second)
            .filter("scale", 640, -1)
            .output(str(thumb_path), vframes=1, format="image2")
            .overwrite_output()
            .run(quiet=True)
        )
        return str(thumb_path)

    def extract_audio(self, output_path: str | None = None) -> str:
        """Extract audio track to WAV for WhisperX."""
        import ffmpeg

        out = output_path or str(self.path.with_suffix(".wav"))
        logger.info("video.extract_audio", clip_id=self.clip_id, out=out)
        (
            ffmpeg
            .input(self.file_path)
            .output(out, acodec="pcm_s16le", ar="16000", ac=1)
            .overwrite_output()
            .run(quiet=True)
        )
        return out

    def transcode_hls(self, output_dir: str) -> str:
        """Transcode to HLS for adaptive streaming."""
        import ffmpeg

        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        playlist = out_dir / "index.m3u8"

        logger.info("video.transcode_hls", clip_id=self.clip_id)
        (
            ffmpeg
            .input(self.file_path)
            .output(
                str(playlist),
                codec="copy",
                start_number=0,
                hls_time=6,
                hls_list_size=0,
                format="hls",
            )
            .overwrite_output()
            .run(quiet=True)
        )
        return str(playlist)
