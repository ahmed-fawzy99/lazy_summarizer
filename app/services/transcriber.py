import ctypes
import logging
from pathlib import Path
from app.config import settings

logger = logging.getLogger(__name__)

_model_cache: dict = {}


def _load_cuda_libs() -> None:
    """Load CUDA shared libraries manually if CUDA_LIB_BASE is set."""
    base = settings.cuda_lib_base
    if not base:
        return
    try:
        ctypes.CDLL(f"{base}/cublas/lib/libcublas.so.12")
        ctypes.CDLL(f"{base}/cudnn/lib/libcudnn.so.9")
        logger.info("CUDA libraries loaded from %s", base)
    except OSError as e:
        logger.warning("Could not load CUDA libraries: %s", e)


def _get_model(model_size: str):
    """Load (or return cached) WhisperModel for the given size."""
    if model_size not in _model_cache:
        _load_cuda_libs()
        from faster_whisper import WhisperModel
        logger.info("Loading Whisper model '%s' on %s/%s", model_size, settings.whisper_device, settings.whisper_compute_type)
        _model_cache[model_size] = WhisperModel(
            model_size,
            device=settings.whisper_device,
            compute_type=settings.whisper_compute_type,
        )
    return _model_cache[model_size]


def _seconds_to_srt_time(seconds: float) -> str:
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int(round((seconds % 1) * 1000))
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def _segments_to_srt(segments) -> str:
    lines = []
    for i, segment in enumerate(segments, start=1):
        start = _seconds_to_srt_time(segment.start)
        end = _seconds_to_srt_time(segment.end)
        lines.append(str(i))
        lines.append(f"{start} --> {end}")
        lines.append(segment.text.strip())
        lines.append("")
    return "\n".join(lines)


def transcribe_file(media_path: Path, model_size: str = "large-v3") -> Path:
    """
    Transcribe a media file and write an .srt file next to it.
    Returns the path to the generated .srt file.
    """
    model = _get_model(model_size)
    logger.info("Transcribing: %s", media_path)

    segments, info = model.transcribe(str(media_path), beam_size=5)
    logger.info("Detected language '%s' (probability %.2f)", info.language, info.language_probability)

    # Materialise the generator so we can iterate once
    srt_content = _segments_to_srt(list(segments))

    srt_path = media_path.with_suffix(".srt")
    srt_path.write_text(srt_content, encoding="utf-8")
    logger.info("Saved SRT: %s", srt_path)
    return srt_path
