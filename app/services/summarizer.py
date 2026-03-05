import logging
from pathlib import Path
from app.config import settings, PROVIDER_DEFAULT_MODELS

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# PROMPT TEMPLATE — edit this to change how the LLM summarizes transcriptions
# ---------------------------------------------------------------------------
SUMMARY_PROMPT = """You are an expert study assistant. You will be given transcriptions from educational videos.

Your task is to produce a well-structured Markdown study guide from these transcriptions.

Guidelines:
- Use clear headings and subheadings
- Highlight key concepts, definitions, and important points
- Use bullet points and numbered lists where appropriate
- Include a brief overview at the top
- Add a "Key Takeaways" section at the end

Transcriptions:
{transcriptions}

Generate the study guide now:"""
# ---------------------------------------------------------------------------


def _build_llm(provider: str, model: str):
    """Instantiate a LangChain chat model for the given provider."""
    if provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(model=model, base_url=settings.ollama_base_url)

    if provider == "anthropic":
        if not settings.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is not set in .env")
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(model=model, api_key=settings.anthropic_api_key)

    if provider == "google":
        if not settings.google_api_key:
            raise ValueError("GOOGLE_API_KEY is not set in .env")
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(model=model, google_api_key=settings.google_api_key)

    raise ValueError(f"Unsupported LLM provider: '{provider}'. Choose from: ollama, anthropic, google")


def _read_subtitle_file(path: Path) -> str:
    """Read an .srt or .vtt file and return plain text (strip cue markers)."""
    content = path.read_text(encoding="utf-8", errors="replace")
    lines = []
    for line in content.splitlines():
        stripped = line.strip()
        # Skip blank lines, index numbers, timestamp lines, and WEBVTT header
        if not stripped:
            continue
        if stripped == "WEBVTT":
            continue
        if stripped.isdigit():
            continue
        if "-->" in stripped:
            continue
        lines.append(stripped)
    return " ".join(lines)


def summarize(
    subtitle_paths: list[Path],
    output_path: Path,
    provider: str,
    model: str | None = None,
) -> Path:
    """
    Read subtitle files, call the LLM to summarize, and write a .md file.
    Returns the path to the generated markdown file.
    """
    resolved_model = model or settings.default_llm_model or PROVIDER_DEFAULT_MODELS.get(provider, "")
    if not resolved_model:
        raise ValueError(f"No model specified and no default for provider '{provider}'")

    logger.info("Summarizing %d subtitle file(s) with %s/%s", len(subtitle_paths), provider, resolved_model)

    # Build transcription block: label each file
    parts = []
    for path in subtitle_paths:
        text = _read_subtitle_file(path)
        parts.append(f"### {path.stem}\n\n{text}")
    combined = "\n\n---\n\n".join(parts)

    llm = _build_llm(provider, resolved_model)
    prompt = SUMMARY_PROMPT.format(transcriptions=combined)

    logger.info("Calling LLM...")
    response = llm.invoke(prompt)
    summary_text = response.content if hasattr(response, "content") else str(response)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(summary_text, encoding="utf-8")
    logger.info("Summary saved to: %s", output_path)
    return output_path
