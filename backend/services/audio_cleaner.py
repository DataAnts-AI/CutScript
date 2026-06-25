"""
Audio noise reduction using DeepFilterNet.
Falls back to a basic FFmpeg noise filter if DeepFilterNet is not installed.
"""

import logging
import subprocess
import tempfile
from pathlib import Path

logger = logging.getLogger(__name__)

DEEPFILTER_AVAILABLE = None
_df_enhance = None
_df_init = None
_df_load_audio = None
_df_save_audio = None


_df_model = None
_df_state = None


def _load_deepfilter() -> bool:
    global DEEPFILTER_AVAILABLE
    global _df_enhance, _df_init, _df_load_audio, _df_save_audio

    if DEEPFILTER_AVAILABLE is not None:
        return DEEPFILTER_AVAILABLE

    try:
        from df.enhance import enhance, init_df, load_audio, save_audio
        _df_enhance = enhance
        _df_init = init_df
        _df_load_audio = load_audio
        _df_save_audio = save_audio
        DEEPFILTER_AVAILABLE = True
    except ImportError:
        DEEPFILTER_AVAILABLE = False

    return DEEPFILTER_AVAILABLE


def _init_deepfilter():
    global _df_model, _df_state
    if _df_model is None:
        logger.info("Initializing DeepFilterNet model")
        _load_deepfilter()
        _df_model, _df_state, _ = _df_init()
    return _df_model, _df_state


def clean_audio(
    input_path: str,
    output_path: str = "",
) -> str:
    """
    Apply noise reduction to an audio file.

    If DeepFilterNet is available, uses it for high-quality results.
    Otherwise falls back to FFmpeg's anlmdn filter.

    Returns: path to the cleaned audio file.
    """
    input_path = Path(input_path)
    if not output_path:
        output_path = str(input_path.with_stem(input_path.stem + "_clean"))

    if _load_deepfilter():
        return _clean_with_deepfilter(str(input_path), output_path)
    else:
        return _clean_with_ffmpeg(str(input_path), output_path)


def _clean_with_deepfilter(input_path: str, output_path: str) -> str:
    model, state = _init_deepfilter()
    audio, info = _df_load_audio(input_path, sr=state.sr())
    enhanced = _df_enhance(model, state, audio)
    _df_save_audio(output_path, enhanced, sr=state.sr())
    logger.info(f"DeepFilterNet cleaned audio saved to {output_path}")
    return output_path


def _clean_with_ffmpeg(input_path: str, output_path: str) -> str:
    """Fallback: basic noise reduction using FFmpeg's anlmdn filter."""
    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-af", "anlmdn=s=7:p=0.002:r=0.002:m=15",
        output_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg audio cleaning failed: {result.stderr[-300:]}")
    logger.info(f"FFmpeg cleaned audio saved to {output_path}")
    return output_path


def is_deepfilter_available() -> bool:
    return _load_deepfilter()
