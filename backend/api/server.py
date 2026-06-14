from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from composition import Container
from observability.logger import EventLogger
from schemas.models import AnalyzeRequest

from .stream import EventStream


class Api:
    """Builds the API-only FastAPI app (CORS-enabled) with streaming + RAG routes."""

    def __init__(self, settings):
        self.__settings = settings
        container = Container(settings)
        self.__graph = container.graph()
        self.__documents = container.document_service()
        self.__logger = EventLogger()

    def create(self):
        app = FastAPI(title="Stock Market Researcher")
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_methods=["*"],
            allow_headers=["*"],
        )
        app.add_api_route("/", self.__root, methods=["GET"])
        app.add_api_route("/api/health", self.__health, methods=["GET"])
        app.add_api_route("/api/analyze", self.__analyze, methods=["POST"])
        app.add_api_route("/api/documents", self.__list_documents, methods=["GET"])
        app.add_api_route("/api/documents", self.__upload_document, methods=["POST"])
        app.add_api_route(
            "/api/documents/{source:path}", self.__delete_document, methods=["DELETE"]
        )
        return app

    async def __analyze(self, request: AnalyzeRequest):
        stream = EventStream(self.__graph, self.__logger)
        return StreamingResponse(
            stream.run(request.query),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    async def __list_documents(self):
        return {"documents": self.__documents.list()}

    async def __upload_document(self, file: UploadFile = File(...)):
        content = await file.read()
        try:
            return self.__documents.upload(file.filename, content)
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error))

    async def __delete_document(self, source: str):
        return self.__documents.delete(source)

    async def __root(self):
        return {
            "service": "Stock Market Researcher API",
            "analyze": "POST /api/analyze",
            "documents": "GET/POST /api/documents, DELETE /api/documents/{source}",
        }

    async def __health(self):
        return {"status": "ok"}
