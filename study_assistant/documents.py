"""Extract text from educational PDFs and images, preserving page references."""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
from PIL import Image
from pypdf import PdfReader


@dataclass(frozen=True)
class Passage:
    document: str
    page: int
    text: str


def split_text(text, size=650, overlap=100):
    text = " ".join(text.split())
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            boundary = text.rfind(" ", start + size // 2, end)
            if boundary > start:
                end = boundary
        yield text[start:end].strip()
        if end == len(text):
            break
        start = max(start + 1, end - overlap)


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", text)
            if len(s.strip()) >= 20]


def extract_pages(name, content, models=None):
    suffix = Path(name).suffix.lower()
    if suffix == ".pdf":
        try:
            pages = []
            for page in PdfReader(BytesIO(content)).pages:
                raw = page.extract_text() or ""
                lines = raw.splitlines()
                if len(lines) >= 2 and lines[1].startswith("Course notes | Page "):
                    raw = " ".join(lines[2:])
                pages.append(raw)
        except Exception as exc:
            raise ValueError(f"Could not read {name} as a PDF.") from exc
    elif suffix in {".png", ".jpg", ".jpeg"}:
        try:
            with Image.open(BytesIO(content)) as image:
                if models is None:
                    raise ValueError("Image recognition is unavailable.")
                pages = [models.read_image(image.convert("RGB"))]
        except Exception as exc:
            raise ValueError("Could not extract text from this image with TrOCR.") from exc
    elif suffix == ".txt":
        try:
            pages = [content.decode("utf-8")]
        except UnicodeDecodeError as exc:
            raise ValueError("Text files must use UTF-8.") from exc
    else:
        raise ValueError("Upload a PDF, UTF-8 text file, or PNG/JPEG image.")
    if not any(p.strip() for p in pages):
        raise ValueError(f"{name} has no extractable text. Scanned PDFs need OCR first.")
    return pages


class Collection:
    def __init__(self):
        self.documents = {}
        self.passages = []
        self.vectors = None

    def add(self, name, content, encoder):
        if len(content) > 10 * 1024 * 1024:
            raise ValueError("Each document must be at most 10 MB.")
        name = Path(name).name
        digest = sha256(content).hexdigest()[:12]
        doc_id = f"{name}:{digest}"
        if doc_id in self.documents:
            return doc_id
        pages = extract_pages(name, content, encoder)
        chunks = [Passage(doc_id, i, chunk) for i, page in enumerate(pages, 1)
                  for chunk in split_text(page) if chunk]
        vectors = encoder.encode([c.text for c in chunks])
        import numpy as np
        self.vectors = vectors if self.vectors is None else np.concatenate([self.vectors, vectors])
        self.documents[doc_id] = pages
        self.passages.extend(chunks)
        return doc_id

    def retrieve(self, question, scope, encoder, k=6):
        import numpy as np
        if not scope or any(d not in self.documents for d in scope):
            raise ValueError("Select valid documents before asking a question.")
        query = encoder.encode([question])[0]
        scores = self.vectors @ query
        indices = [i for i, p in enumerate(self.passages) if p.document in scope]
        indices.sort(key=lambda i: -float(scores[i]))
        return [(self.passages[i], float(scores[i])) for i in indices[:k]]
