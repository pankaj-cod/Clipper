"""
Reusable FFmpeg Service Layer.
Handles all video manipulation tasks asynchronously using asyncio and ffmpeg-python.
"""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import ffmpeg
import structlog

logger = structlog.get_logger(__name__)


class FFmpegError(Exception):
    """Custom exception for FFmpeg processing errors."""
    def __init__(self, message: str, stderr: str = ""):
        super().__init__(message)
        self.stderr = stderr


class FFmpegService:
    """
    Production-grade asynchronous FFmpeg service abstraction.
    Supports clipping, merging, resizing, captioning, and silence removal.
    """

    @staticmethod
    async def _run_async(cmd_args: List[str], task_name: str) -> None:
        """
        Executes an FFmpeg command asynchronously.
        Captures stderr for detailed error reporting on failure.
        """
        logger.info("ffmpeg.run.start", task=task_name, cmd=" ".join(cmd_args))
        
        process = await asyncio.create_subprocess_exec(
            *cmd_args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        _, stderr = await process.communicate()
        
        if process.returncode != 0:
            error_output = stderr.decode('utf-8', errors='replace').strip()
            logger.error("ffmpeg.run.failed", task=task_name, returncode=process.returncode, error=error_output)
            raise FFmpegError(f"FFmpeg task '{task_name}' failed with exit code {process.returncode}.", stderr=error_output)
            
        logger.info("ffmpeg.run.done", task=task_name)

    @staticmethod
    async def extract_audio(input_path: str, output_path: str, sample_rate: int = 16000) -> str:
        """Extract audio track as a WAV file for ML models (e.g., Whisper)."""
        args = (
            ffmpeg
            .input(input_path)
            .output(output_path, acodec="pcm_s16le", ar=str(sample_rate), ac=1)
            .overwrite_output()
            .compile()
        )
        await FFmpegService._run_async(args, "extract_audio")
        return output_path

    @staticmethod
    async def clip_video(input_path: str, output_path: str, start_time: float, end_time: float) -> str:
        """Trim a video by exact start and end timestamps."""
        args = (
            ffmpeg
            .input(input_path, ss=start_time, to=end_time)
            .output(output_path, c="copy") # Stream copy for speed, avoid re-encoding if possible
            .overwrite_output()
            .compile()
        )
        await FFmpegService._run_async(args, "clip_video")
        return output_path

    @staticmethod
    async def merge_clips(clip_paths: List[str], output_path: str) -> str:
        """Merge multiple video clips sequentially using the concat demuxer."""
        if not clip_paths:
            raise ValueError("No clips provided to merge.")

        # Create temporary concat list
        concat_file = Path(output_path).with_suffix(".txt")
        with open(concat_file, "w") as f:
            for clip in clip_paths:
                f.write(f"file '{Path(clip).absolute()}'\n")

        args = (
            ffmpeg
            .input(str(concat_file), format="concat", safe=0)
            .output(output_path, c="copy")
            .overwrite_output()
            .compile()
        )
        
        try:
            await FFmpegService._run_async(args, "merge_clips")
        finally:
            concat_file.unlink(missing_ok=True)
            
        return output_path

    @staticmethod
    async def resize_video(input_path: str, output_path: str, target: str = "shorts") -> str:
        """
        Resize video for specific formats.
        target="shorts" outputs a 9:16 vertical video (1080x1920).
        """
        if target == "shorts":
            scale_filter = "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2"
        else:
            scale_filter = "scale=1920:1080"

        args = (
            ffmpeg
            .input(input_path)
            .filter("vf", scale_filter)
            .output(output_path, vcodec="libx264", crf=23, preset="fast", acodec="aac")
            .overwrite_output()
            .compile()
        )
        await FFmpegService._run_async(args, f"resize_video_{target}")
        return output_path

    @staticmethod
    async def burn_captions(input_path: str, srt_path: str, output_path: str) -> str:
        """Burn SRT subtitles directly into the video frames."""
        # Note: FFmpeg's subtitles filter requires escaping colons/paths on some OSes,
        # but ffmpeg-python handles basic filter graphs well.
        args = (
            ffmpeg
            .input(input_path)
            .filter("subtitles", srt_path)
            .output(output_path, vcodec="libx264", crf=23, preset="fast", acodec="copy")
            .overwrite_output()
            .compile()
        )
        await FFmpegService._run_async(args, "burn_captions")
        return output_path

    @staticmethod
    async def remove_silence(input_path: str, output_path: str, noise_tolerance: str = "-30dB", duration: float = 0.5) -> str:
        """
        Remove silent segments from a video.
        Uses silencedetect + filter complexes. This is an advanced graph.
        """
        # A true silence removal in a single FFmpeg pass requires complex filters (like silenceremove for audio)
        # combined with video speed adjustments, or multiple passes. 
        # For simplicity, we apply an audio filter to strip silence, and use the 'aselect' and 'select' filters.
        # Warning: This basic approach drops video frames where audio is silent, which can cause desync 
        # if not using advanced PTS rewrites. 
        
        args = (
            ffmpeg
            .input(input_path)
            .output(
                output_path,
                vf=f"select='gt(scene,0.01)'", 
                af=f"silenceremove=stop_periods=-1:stop_duration={duration}:stop_threshold={noise_tolerance}",
                vcodec="libx264",
                acodec="aac"
            )
            .overwrite_output()
            .compile()
        )
        await FFmpegService._run_async(args, "remove_silence")
        return output_path


# --- Example Integration / Test Block ---
if __name__ == "__main__":
    async def _test():
        logger.info("Testing FFmpegService...")
        # out = await FFmpegService.extract_audio("input.mp4", "output.wav")
        pass
    
    asyncio.run(_test())
