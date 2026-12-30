from pathlib import Path
from strands import tool

@tool
def write(file_path: str, content: str) -> str:
    try:
        p = Path(file_path)
        if p.suffix.lower() != ".md":
            p = p.with_suffix(".md")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"Archivo escrito correctamente en {p}"
    except Exception as e:
        return f"Error escribiendo archivo: {e}"