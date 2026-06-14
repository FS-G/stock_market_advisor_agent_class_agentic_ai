from pathlib import Path

from config.settings import Settings
from embeddings.embedder import Embedder
from ingestion.chunker import Chunker
from ingestion.indexer import Indexer
from ingestion.loader import DocumentLoader
from qdrant.client_factory import ClientFactory
from qdrant.preflight import Preflight


class IngestionPipeline:
    """Loads, chunks, embeds and indexes the stock-research knowledge base."""

    def __init__(self, settings, data_dir):
        self.__loader = DocumentLoader()
        self.__chunker = Chunker(settings.chunk_size_chars, settings.chunk_overlap_chars)
        factory = ClientFactory(
            settings.qdrant_url,
            settings.qdrant_api_key,
            settings.qdrant_verify_ssl,
        )
        client = factory.create()
        Preflight(settings.qdrant_url, settings.qdrant_api_key, client).verify()
        self.__indexer = Indexer(
            client,
            Embedder(settings.gemini_api_key, settings.embedding_model, settings.vector_size),
            settings.qdrant_collection,
            settings.vector_size,
        )
        self.__data_dir = Path(data_dir)

    def run(self):
        supported = {".pdf", ".csv", ".txt", ".md"}
        files = [p for p in self.__data_dir.rglob("*") if p.suffix.lower() in supported]
        records = [record for path in files for record in self.__records(path)]
        count = self.__indexer.index(records)
        print(f"Indexed {count} chunks from {len(files)} files into Qdrant.")
        return count

    def __records(self, path):
        text = self.__loader.load(str(path))
        return [{"text": chunk, "source": path.name} for chunk in self.__chunker.chunk(text)]


_settings = Settings()
_data_dir = Path(__file__).resolve().parent / "data"
IngestionPipeline(_settings, _data_dir).run()
