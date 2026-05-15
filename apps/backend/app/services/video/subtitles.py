"""
AI Subtitle Generation Engine.
Converts word-level transcriptions into animated ASS and standard SRT subtitles.
Supports karaoke-style highlighting, multiple presets, and dynamic positioning.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional

import structlog

logger = structlog.get_logger(__name__)


@dataclass
class WordTimestamp:
    word: str
    start: float
    end: float
    score: float = 1.0


@dataclass
class TranscriptSegment:
    start: float
    end: float
    text: str
    words: List[WordTimestamp]
    speaker: Optional[str] = None


@dataclass
class SubtitleStyle:
    name: str
    font_name: str = "Arial"
    font_size: int = 24
    primary_color: str = "&H00FFFFFF"  # BGR format in ASS (White)
    secondary_color: str = "&H0000FFFF"  # Yellow for highlighted/karaoke words
    outline_color: str = "&H00000000"
    back_color: str = "&H80000000"
    bold: int = 1
    italic: int = 0
    alignment: int = 2  # 2 = Bottom Center, 5 = Top Left, 8 = Top Center
    margin_v: int = 30
    outline: int = 2
    shadow: int = 1


# --- Reusable Caption Presets ---
PRESETS = {
    "default": SubtitleStyle(
        name="Default",
        font_size=20,
    ),
    "tiktok": SubtitleStyle(
        name="TikTok",
        font_name="Montserrat",
        font_size=28,
        bold=-1,
        alignment=2,
        margin_v=80,  # Higher up to avoid TikTok UI
        primary_color="&H00FFFFFF",
        secondary_color="&H0000FF00", # Green highlight
        outline=3,
        shadow=2
    ),
    "cinematic": SubtitleStyle(
        name="Cinematic",
        font_name="Times New Roman",
        font_size=18,
        bold=0,
        alignment=2,
        margin_v=40,
        primary_color="&H00E5E5E5",
        outline=0,
        shadow=1,
        back_color="&H99000000" # Translucent background
    )
}


class SubtitleGenerator:
    """
    Renders AI transcripts into stylized subtitle formats.
    """

    @staticmethod
    def _format_time_srt(seconds: float) -> str:
        """Format seconds into SRT timestamp (HH:MM:SS,mmm)."""
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        ms = int((seconds - int(seconds)) * 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    @staticmethod
    def _format_time_ass(seconds: float) -> str:
        """Format seconds into ASS timestamp (H:MM:SS.cs)."""
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        cs = int((seconds - int(seconds)) * 100)
        return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

    @staticmethod
    def generate_srt(segments: List[TranscriptSegment]) -> str:
        """Generate standard SRT format without advanced animations."""
        lines = []
        for i, seg in enumerate(segments, 1):
            start_ts = SubtitleGenerator._format_time_srt(seg.start)
            end_ts = SubtitleGenerator._format_time_srt(seg.end)
            text = seg.text.strip()
            lines.append(f"{i}\n{start_ts} --> {end_ts}\n{text}\n")
        return "\n".join(lines)

    @staticmethod
    def generate_ass(
        segments: List[TranscriptSegment],
        preset_name: str = "tiktok",
        video_width: int = 1080,
        video_height: int = 1920
    ) -> str:
        """
        Generate Advanced SubStation Alpha (.ass) format.
        Injects karaoke-style \k tags and color animations per word.
        """
        style = PRESETS.get(preset_name, PRESETS["default"])

        # ASS Header
        header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {video_width}
PlayResY: {video_height}
WrapStyle: 1

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: {style.name},{style.font_name},{style.font_size},{style.primary_color},{style.secondary_color},{style.outline_color},{style.back_color},{style.bold},{style.italic},0,0,100,100,0,0,1,{style.outline},{style.shadow},{style.alignment},20,20,{style.margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
        
        events = []
        for seg in segments:
            start_ts = SubtitleGenerator._format_time_ass(seg.start)
            end_ts = SubtitleGenerator._format_time_ass(seg.end)
            
            # If word-level timestamps are provided, create karaoke animation
            if seg.words and len(seg.words) > 0:
                ass_text = ""
                # Pre-calculate karaoke duration tags
                for i, word_obj in enumerate(seg.words):
                    # \K duration is in centiseconds (1/100s)
                    duration_cs = max(1, int((word_obj.end - word_obj.start) * 100))
                    
                    # Add karaoke tag and color switch tag for popping effects
                    # \K gives smooth filling, \k gives block color change.
                    # We will use {\c&H...&} override for a hard pop effect if preferred, 
                    # but \K is the native karaoke standard.
                    clean_word = word_obj.word.strip()
                    if not clean_word:
                        continue
                        
                    # Example format: {\K20}Hello
                    ass_text += f"{{\\K{duration_cs}}}{clean_word} "
                
                ass_text = ass_text.strip()
            else:
                ass_text = seg.text.strip()

            # Optional: dynamic positioning or speaker emojis can be injected here
            if seg.speaker:
                ass_text = f"[{seg.speaker}] {ass_text}"

            event_line = f"Dialogue: 0,{start_ts},{end_ts},{style.name},,0,0,0,,{ass_text}"
            events.append(event_line)

        return header + "\n".join(events)


# --- FFmpeg Integration Helper ---
async def burn_animated_subtitles(
    input_video: str,
    output_video: str,
    segments: List[TranscriptSegment],
    preset: str = "tiktok",
) -> str:
    """
    End-to-end pipeline: Generates .ass script and burns it into the video.
    """
    from app.services.video.ffmpeg_service import FFmpegService
    import tempfile
    
    # 1. Probe video to get resolution (needed for proper ASS scaling)
    # Using a sync ffprobe here for simplicity, or hardcode/fallback
    # Assuming video is vertical by default (1080x1920)
    
    # 2. Generate ASS file
    ass_content = SubtitleGenerator.generate_ass(
        segments=segments,
        preset_name=preset,
        video_width=1080,
        video_height=1920
    )
    
    # Write temporary .ass file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.ass', delete=False) as f:
        f.write(ass_content)
        ass_path = f.name
        
    logger.info("subtitles.ass_generated", path=ass_path, preset=preset)
    
    # 3. Burn via FFmpeg Service
    try:
        # FFmpeg filter: "ass=filename.ass"
        await FFmpegService._run_async(
            [
                "ffmpeg", "-y", "-i", input_video, 
                "-vf", f"ass='{ass_path}'", 
                "-c:v", "libx264", "-crf", "23", "-preset", "fast", 
                "-c:a", "copy", output_video
            ],
            task_name="burn_animated_subtitles"
        )
    finally:
        import os
        os.remove(ass_path)
        
    return output_video
