"""
WhisperX transcription service.
"""
from __future__ import annotations

from typing import Any

import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)


class TranscriptionService:
    """
    Wraps WhisperX for audio extraction, transcription,
    and speaker diarization.
    """

    def __init__(self):
        self._model = None
        self._device = "cpu"
        self._compute_type = "int8"

    def _load_model(self):
        if self._model is None:
            import whisperx
            logger.info("whisperx.load_model", model=settings.WHISPER_MODEL)
            self._model = whisperx.load_model(
                settings.WHISPER_MODEL,
                device=self._device,
                compute_type=self._compute_type,
            )

    def transcribe(self, file_path: str) -> dict[str, Any]:
        """
        Returns:
            {
              "language": str,
              "segments": [
                {
                  "start": float, "end": float,
                  "text": str, "words": [...], "speaker": str | None
                }
              ]
            }
        """
        import whisperx

        self._load_model()

        logger.info("whisperx.transcribe.start", file_path=file_path)
        audio = whisperx.load_audio(file_path)

        # Step 1: Transcribe
        result = self._model.transcribe(audio, batch_size=16)
        language = result.get("language", "en")

        # Step 2: Align
        align_model, metadata = whisperx.load_align_model(
            language_code=language, device=self._device
        )
        result = whisperx.align(
            result["segments"], align_model, metadata, audio, self._device,
            return_char_alignments=False,
        )

        # Step 3: Diarize (optional — requires HuggingFace token)
        try:
            diarize_model = whisperx.DiarizationPipeline(
                use_auth_token=settings.HUGGINGFACE_API_KEY,
                device=self._device,
            )
            diarize_segments = diarize_model(audio)
            result = whisperx.assign_word_speakers(diarize_segments, result)
        except Exception as exc:
            logger.warning("whisperx.diarization.skipped", reason=str(exc))

        logger.info(
            "whisperx.transcribe.done",
            language=language,
            n_segments=len(result.get("segments", [])),
        )
        return {"language": language, "segments": result.get("segments", [])}
