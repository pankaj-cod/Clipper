"""
Transcription service — uses faster-whisper as the default backend.
Falls back to a stub if no whisper library is available.
"""
from __future__ import annotations

from typing import Any

import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)


class TranscriptionService:
    """
    Wraps faster-whisper for audio transcription.
    Produces word-level timestamps.
    """

    def __init__(self):
        self._model = None
        self._device = "cpu"

    def _load_model(self):
        if self._model is None:
            try:
                from faster_whisper import WhisperModel
                logger.info("whisper.load_model", model=settings.WHISPER_MODEL)
                self._model = WhisperModel(
                    settings.WHISPER_MODEL,
                    device=self._device,
                    compute_type="int8",
                )
            except ImportError:
                logger.warning("whisper.not_available", reason="faster-whisper not installed")
                raise RuntimeError(
                    "No whisper backend available. Install faster-whisper."
                )

    def transcribe(self, file_path: str) -> dict[str, Any]:
        """
        Returns:
            {
              "language": str,
              "segments": [
                {
                  "start": float, "end": float,
                  "text": str, "words": [...], "speaker": None
                }
              ]
            }
        """
        self._load_model()

        logger.info("whisper.transcribe.start", file_path=file_path)

        segments_raw, info = self._model.transcribe(
            file_path,
            beam_size=5,
            word_timestamps=True,
        )

        segments = []
        for seg in segments_raw:
            words = []
            if seg.words:
                words = [
                    {"start": w.start, "end": w.end, "word": w.word, "probability": w.probability}
                    for w in seg.words
                ]
            segments.append({
                "start": seg.start,
                "end": seg.end,
                "text": seg.text.strip(),
                "words": words,
                "speaker": None,
            })

        language = info.language if info else "en"
        logger.info(
            "whisper.transcribe.done",
            language=language,
            n_segments=len(segments),
        )
        return {"language": language, "segments": segments}
