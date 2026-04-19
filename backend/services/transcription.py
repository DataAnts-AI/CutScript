"""
faster-whisper based transcription service with word-level timestamps.
Replaces whisperX to avoid pyannote/speechbrain/k2 dependency issues.
"""

import logging
import os
from pathlib import Path
from typing import Optional

from faster_whisper import WhisperModel

from utils.cache import load_from_cache, save_to_cache
from utils.audio_processing import extract_audio

logger = logging.getLogger(__name__)

_model_cache: dict = {}


def _load_model(model_name: str, device: str = "cpu", compute_type: str = "int8"):
    cache_key = f"{model_name}_{device}"
    if cache_key in _model_cache:
        return _model_cache[cache_key]

    logger.info(f"Loading model: {model_name} on {device}")
    model = WhisperModel(model_name, device=device, compute_type=compute_type)
    _model_cache[cache_key] = model
    return model


def transcribe_audio(
    file_path: str,
    model_name: str = "base",
    use_gpu: bool = True,
    use_cache: bool = True,
    language: Optional[str] = None,
) -> dict:
    """
    Transcribe audio/video file and return word-level timestamps.

    Returns:
        dict with keys: words, segments, language
    """
    file_path = Path(file_path)

    if use_cache:
        cached = load_from_cache(file_path, model_name, "transcribe_fw")
        if cached:
            logger.info("Using cached transcription")
            return cached

    # Extract audio if video file
    video_extensions = {".mp4", ".avi", ".mov", ".mkv", ".webm"}
    if file_path.suffix.lower() in video_extensions:
        audio_path = extract_audio(file_path)
    else:
        audio_path = file_path

    # Use CPU for now (change to "cuda" and "float16" once CUDA is sorted)
    device = "cuda"
    compute_type = "float16"

    model = _load_model(model_name, device, compute_type)

    logger.info(f"Transcribing: {file_path}")

    transcribe_opts = {"word_timestamps": True}
    if language:
        transcribe_opts["language"] = language

    segments_gen, info = model.transcribe(str(audio_path), **transcribe_opts)
    detected_language = info.language

    words = []
    segments = []

    for i, seg in enumerate(segments_gen):
        seg_words = []
        if seg.words:
            for w in seg.words:
                word_obj = {
                    "word": w.word.strip(),
                    "start": round(w.start, 3),
                    "end": round(w.end, 3),
                    "confidence": round(w.probability, 3),
                }
                words.append(word_obj)
                seg_words.append(word_obj)

        segments.append({
            "id": i,
            "start": round(seg.start, 3),
            "end": round(seg.end, 3),
            "text": seg.text.strip(),
            "words": seg_words,
        })

    result = {
        "words": words,
        "segments": segments,
        "language": detected_language,
    }

    if use_cache:
        save_to_cache(file_path, result, model_name, "transcribe_fw")

    return result
