"""
FFmpeg-based video exporter: renders timeline JSON to final video.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import ffmpeg
import structlog

logger = structlog.get_logger(__name__)


class VideoExporter:
    """
    Reads a timeline dict and renders the final video using FFmpeg concat demuxer.
    """

    def __init__(self, export_job_id: str, timeline: dict, settings: dict):
        self.export_job_id = export_job_id
        self.timeline = timeline
        self.settings = settings
        self.output_dir = Path("./exports") / export_job_id
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def render(self) -> str:
        """Assemble clips according to timeline and render output video."""
        clips = self.timeline.get("clips", [])
        if not clips:
            raise ValueError("No clips in timeline")

        concat_list_path = self.output_dir / "concat.txt"
        output_path = self.output_dir / "output.mp4"

        # Build FFmpeg concat list
        with open(concat_list_path, "w") as f:
            for clip in clips:
                storage_path = clip.get("storage_path")
                start = clip.get("trim_start", 0)
                end = clip.get("trim_end")
                if not storage_path:
                    continue
                # Use subclip approach
                f.write(f"file '{storage_path}'\n")
                f.write(f"inpoint {start}\n")
                if end:
                    f.write(f"outpoint {end}\n")

        logger.info("export.render.start", job=self.export_job_id, clips=len(clips))

        resolution = self.settings.get("resolution", "1920x1080")
        width, height = resolution.split("x")
        crf = self.settings.get("crf", 23)
        fps = self.settings.get("fps", 30)

        (
            ffmpeg
            .input(str(concat_list_path), format="concat", safe=0)
            .filter("scale", int(width), int(height))
            .output(
                str(output_path),
                vcodec="libx264",
                crf=crf,
                preset="fast",
                r=fps,
                acodec="aac",
                audio_bitrate="192k",
                movflags="+faststart",
            )
            .overwrite_output()
            .run(quiet=True)
        )

        logger.info("export.render.done", job=self.export_job_id, output=str(output_path))
        return str(output_path)
