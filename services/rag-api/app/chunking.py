"""Splits markdown documents into retrieval chunks that follow the document's headings."""
import hashlib
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Chunk:
    doc_path: str
    doc_title: str
    section: str
    content: str

    @property
    def content_hash(self) -> str:
        return hashlib.sha256(f"{self.doc_path}\n{self.section}\n{self.content}".encode()).hexdigest()


_HEADING_RE = re.compile(r"^(#{1,3})\s+(.*)$")


def chunk_markdown(text: str, doc_path: str, max_chars: int = 1000) -> list[Chunk]:
    lines = text.splitlines()
    doc_title = next((m.group(2).strip() for line in lines if (m := _HEADING_RE.match(line)) and m.group(1) == "#"), doc_path)

    sections: list[tuple[str, list[str]]] = []
    current_heading, current_lines = doc_title, []
    in_code = False
    for line in lines:
        if line.strip().startswith("```"):
            in_code = not in_code
        m = None if in_code else _HEADING_RE.match(line)
        if m:
            if current_lines:
                sections.append((current_heading, current_lines))
            current_heading, current_lines = m.group(2).strip(), []
        else:
            current_lines.append(line)
    if current_lines:
        sections.append((current_heading, current_lines))

    chunks: list[Chunk] = []
    for heading, body in sections:
        paragraphs = [p.strip() for p in "\n".join(body).split("\n\n") if p.strip()]
        buffer = ""
        for paragraph in paragraphs:
            if buffer and len(buffer) + len(paragraph) + 2 > max_chars:
                chunks.append(Chunk(doc_path, doc_title, heading, buffer))
                buffer = ""
            buffer = f"{buffer}\n\n{paragraph}" if buffer else paragraph
        if buffer:
            chunks.append(Chunk(doc_path, doc_title, heading, buffer))
    return chunks


def load_knowledge(directory: str) -> list[Chunk]:
    root = Path(directory)
    chunks: list[Chunk] = []
    for path in sorted(root.rglob("*.md")):
        chunks.extend(chunk_markdown(path.read_text(encoding="utf-8"), str(path.relative_to(root))))
    return chunks
