class Retriever:
    """Embeds a query and retrieves top-k chunks from Qdrant (RAG)."""

    def __init__(self, client, embedder, collection, top_k):
        self.__client = client
        self.__embedder = embedder
        self.__collection = collection
        self.__top_k = top_k

    def retrieve(self, query, k=None):
        limit = k or self.__top_k
        vector = self.__embedder.embed([query], task_type="RETRIEVAL_QUERY")[0]
        response = self.__client.query_points(
            collection_name=self.__collection, query=vector, limit=limit
        )
        return [self.__format(hit) for hit in response.points]

    def __format(self, hit):
        return {
            "text": hit.payload.get("text", ""),
            "source": hit.payload.get("source", ""),
            "score": hit.score,
        }
