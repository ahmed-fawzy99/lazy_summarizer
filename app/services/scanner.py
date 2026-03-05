from pathlib import Path

VIDEO_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v", ".ts", ".mts"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".wma", ".opus"}
SUBTITLE_EXTENSIONS = {".srt", ".vtt"}

MEDIA_EXTENSIONS = VIDEO_EXTENSIONS | AUDIO_EXTENSIONS


def find_media_files(folder: str) -> list[Path]:
    """Recursively find all video/audio files under folder."""
    root = Path(folder)
    return sorted(p for p in root.rglob("*") if p.suffix.lower() in MEDIA_EXTENSIONS)


def find_subtitle_files(folder: str) -> list[Path]:
    """Recursively find all .srt/.vtt files under folder."""
    root = Path(folder)
    return sorted(p for p in root.rglob("*") if p.suffix.lower() in SUBTITLE_EXTENSIONS)


def subtitle_exists(media_path: Path) -> bool:
    """Return True if a .srt or .vtt file with the same stem exists next to the media file."""
    for ext in SUBTITLE_EXTENSIONS:
        if media_path.with_suffix(ext).exists():
            return True
    return False


def srt_path_for(media_path: Path) -> Path:
    """Return the expected .srt output path for a given media file."""
    return media_path.with_suffix(".srt")
