from pathlib import Path

from pypdf import PdfReader


class DocumentLoader:
    """Loads raw text from a source document by extension dispatch."""

    def load(self, path):
        readers = {
            ".pdf": self.__read_pdf,
            ".csv": self.__read_text,
            ".txt": self.__read_text,
            ".md": self.__read_text,
        }
        return readers[Path(path).suffix.lower()](path)

    def __read_pdf(self, path):
        reader = PdfReader(path)
        pages = (page.extract_text() or "" for page in reader.pages)
        return "\n".join(pages)

    def __read_text(self, path):
        return Path(path).read_text(encoding="utf-8", errors="ignore")
