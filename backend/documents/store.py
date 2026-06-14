from qdrant_client.models import FieldCondition, Filter, MatchValue


class DocumentStore:
    """Lists and deletes indexed documents in the Qdrant collection by source."""

    def __init__(self, client, collection):
        self.__client = client
        self.__collection = collection

    def list_sources(self):
        if not self.__client.collection_exists(self.__collection):
            return []
        counts = {}
        offset = None
        while True:
            points, offset = self.__client.scroll(
                collection_name=self.__collection,
                with_payload=True,
                with_vectors=False,
                limit=256,
                offset=offset,
            )
            for point in points:
                source = (point.payload or {}).get("source", "unknown")
                counts[source] = counts.get(source, 0) + 1
            if offset is None:
                break
        return [{"source": source, "chunks": count} for source, count in sorted(counts.items())]

    def delete_source(self, source):
        if not self.__client.collection_exists(self.__collection):
            return False
        self.__client.delete(
            collection_name=self.__collection,
            points_selector=Filter(
                must=[FieldCondition(key="source", match=MatchValue(value=source))]
            ),
        )
        return True
