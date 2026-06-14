from pathlib import Path


class DocumentService:
    """Handles runtime RAG document upload, listing and deletion."""

    SUPPORTED = {".pdf", ".csv", ".txt", ".md"}

    def __init__(self, loader, chunker, indexer, store, upload_dir):
        self.__loader = loader
        self.__chunker = chunker
        self.__indexer = indexer
        self.__store = store
        self.__upload_dir = Path(upload_dir)
        self.__upload_dir.mkdir(parents=True, exist_ok=True)

    def upload(self, filename, content):
        name = Path(filename).name
        suffix = Path(name).suffix.lower()
        if suffix not in self.SUPPORTED:
            raise ValueError(
                f"Unsupported file type '{suffix}'. Allowed: {sorted(self.SUPPORTED)}"
            )
        path = self.__upload_dir / name
        path.write_bytes(content)
        text = self.__loader.load(str(path))
        records = [{"text": chunk, "source": name} for chunk in self.__chunker.chunk(text)]
        count = self.__indexer.index(records) if records else 0
        return {"source": name, "chunks": count}

    def list(self):
        return self.__store.list_sources()

    def delete(self, source):
        name = Path(source).name
        self.__store.delete_source(name)
        (self.__upload_dir / name).unlink(missing_ok=True)
        return {"source": name, "deleted": True}
