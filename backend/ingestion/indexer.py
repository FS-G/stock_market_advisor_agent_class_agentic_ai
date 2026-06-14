import uuid

from qdrant_client.models import Distance, PointStruct, VectorParams


class Indexer:
    """Embeds records and upserts them into the Qdrant collection."""

    def __init__(self, client, embedder, collection, vector_size):
        self.__client = client
        self.__embedder = embedder
        self.__collection = collection
        self.__size = vector_size

    def index(self, records):
        self.__ensure_collection()
        points = self.__build_points(records)
        self.__client.upsert(collection_name=self.__collection, points=points)
        return len(points)

    def __ensure_collection(self):
        exists = self.__client.collection_exists(self.__collection)
        actions = {True: lambda: None, False: self.__create_collection}
        actions[exists]()

    def __create_collection(self):
        self.__client.create_collection(
            collection_name=self.__collection,
            vectors_config=VectorParams(size=self.__size, distance=Distance.COSINE),
        )

    def __build_points(self, records):
        texts = [record["text"] for record in records]
        vectors = self.__embed_all(texts)
        pairs = zip(records, vectors)
        return [
            PointStruct(
                id=str(uuid.uuid4()),
                vector=vector,
                payload={"text": record["text"], "source": record["source"]},
            )
            for record, vector in pairs
        ]

    def __embed_all(self, texts):
        batches = [texts[i : i + 50] for i in range(0, len(texts), 50)]
        nested = [self.__embedder.embed(batch) for batch in batches]
        return [vector for batch in nested for vector in batch]
