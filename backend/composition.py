from pathlib import Path

from agents.analyst import AnalystAgent
from agents.critic import CriticAgent
from agents.reporter import ReporterAgent
from agents.research import ResearchAgent
from agents.sentiment import SentimentAgent
from agents.technical import TechnicalAnalystAgent
from documents.service import DocumentService
from documents.store import DocumentStore
from embeddings.embedder import Embedder
from graph.builder import GraphBuilder
from graph.router import Router
from ingestion.chunker import Chunker
from ingestion.indexer import Indexer
from ingestion.loader import DocumentLoader
from llm.gemini import Gemini
from persistence.store import ReportStore
from qdrant.client_factory import ClientFactory
from retrieval.retriever import Retriever
from websearch.searcher import WebSearcher


class Container:
    """Composition root: wires every dependency into the compiled graph."""

    def __init__(self, settings):
        self.__settings = settings

    def graph(self):
        s = self.__settings
        research = ResearchAgent(
            self.__retriever(),
            self.__searcher(),
            self.__llm(s.research_model),
            s.max_gap_searches,
        )
        analyst = AnalystAgent(self.__llm(s.analyst_model), s.analyst_reflection_passes)
        technical = TechnicalAnalystAgent(self.__llm(s.technical_model))
        sentiment = SentimentAgent(self.__llm(s.sentiment_model))
        critic = CriticAgent(self.__llm(s.critic_model), max_loop_depth=s.max_loop_depth)
        reporter = ReporterAgent(self.__llm(s.reporter_model), self.__store())
        builder = GraphBuilder(
            research, analyst, technical, sentiment, critic, reporter, Router()
        )
        return builder.build()

    def document_service(self):
        s = self.__settings
        client = self.__qdrant()
        indexer = Indexer(
            client, self.__embedder(), s.qdrant_collection, s.vector_size
        )
        store = DocumentStore(client, s.qdrant_collection)
        upload_dir = Path(__file__).resolve().parent / "data" / "uploads"
        return DocumentService(DocumentLoader(), self.__chunker(), indexer, store, upload_dir)

    def __llm(self, model):
        return Gemini(self.__settings.gemini_api_key, model)

    def __embedder(self):
        return Embedder(
            self.__settings.gemini_api_key,
            self.__settings.embedding_model,
            self.__settings.vector_size,
        )

    def __chunker(self):
        return Chunker(
            self.__settings.chunk_size_chars, self.__settings.chunk_overlap_chars
        )

    def __qdrant(self):
        return ClientFactory(
            self.__settings.qdrant_url,
            self.__settings.qdrant_api_key,
            self.__settings.qdrant_verify_ssl,
        ).create()

    def __retriever(self):
        return Retriever(
            self.__qdrant(),
            self.__embedder(),
            self.__settings.qdrant_collection,
            self.__settings.top_k,
        )

    def __searcher(self):
        return WebSearcher(
            self.__settings.tavily_api_key,
            self.__settings.max_web_results,
            self.__settings.tavily_max_query_chars,
        )

    def __store(self):
        return ReportStore(self.__settings.database_url)
