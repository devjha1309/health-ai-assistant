from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol, runtime_checkable

import structlog
from langchain_core.documents import Document

logger = structlog.get_logger(__name__)


@runtime_checkable
class DocumentLoader(Protocol):
    def load(self, path: Path) -> list[Document]: ...


def _base_metadata(path: Path, file_type: str, **extra: object) -> dict[str, object]:
    return {
        "source": str(path.resolve()),
        "file_type": file_type,
        "loaded_at": datetime.now(UTC).isoformat(),
        **extra,
    }


class PDFLoader:
    """Load PDF documents using pypdf."""

    def load(self, path: Path) -> list[Document]:
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        documents: list[Document] = []
        for page_index, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            if not text.strip():
                continue
            documents.append(
                Document(
                    page_content=text,
                    metadata=_base_metadata(path, "pdf", page=page_index + 1),
                )
            )
        logger.info("pdf_loaded", path=str(path), pages=len(documents))
        return documents


class MarkdownLoader:
    """Load markdown files as a single document."""

    def load(self, path: Path) -> list[Document]:
        content = path.read_text(encoding="utf-8")
        return [
            Document(
                page_content=content,
                metadata=_base_metadata(path, "markdown"),
            )
        ]


class CSVLoader:
    """Load CSV rows as individual documents."""

    def __init__(self, *, text_columns: list[str] | None = None) -> None:
        self._text_columns = text_columns

    def load(self, path: Path) -> list[Document]:
        import csv

        documents: list[Document] = []
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for row_index, row in enumerate(reader, start=1):
                columns = self._text_columns or list(row.keys())
                parts = [f"{column}: {row.get(column, '')}" for column in columns if row.get(column)]
                text = "\n".join(parts)
                if not text.strip():
                    continue
                documents.append(
                    Document(
                        page_content=text,
                        metadata=_base_metadata(path, "csv", row=row_index, **row),
                    )
                )
        logger.info("csv_loaded", path=str(path), rows=len(documents))
        return documents


class DirectoryLoader:
    """Recursively load supported files from a directory."""

    _LOADERS: dict[str, type[DocumentLoader]] = {
        ".pdf": PDFLoader,
        ".md": MarkdownLoader,
        ".markdown": MarkdownLoader,
        ".csv": CSVLoader,
    }

    def __init__(self, *, glob: str = "**/*") -> None:
        self._glob = glob

    def load(self, path: Path) -> list[Document]:
        if path.is_file():
            return self._load_file(path)

        documents: list[Document] = []
        for file_path in sorted(path.glob(self._glob)):
            if not file_path.is_file():
                continue
            documents.extend(self._load_file(file_path))
        logger.info("directory_loaded", path=str(path), documents=len(documents))
        return documents

    def _load_file(self, path: Path) -> list[Document]:
        suffix = path.suffix.lower()
        loader_cls = self._LOADERS.get(suffix)
        if loader_cls is None:
            logger.debug("unsupported_file_skipped", path=str(path), suffix=suffix)
            return []
        loader = loader_cls() if loader_cls is not CSVLoader else CSVLoader()
        return loader.load(path)
