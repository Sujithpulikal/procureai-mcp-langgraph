import uuid

from backend.config.settings import ROOT, WEAVIATE
from backend.services.memory.recall import similarity, vector, words


def documents():
    for path in sorted((ROOT / "data/documents").glob("*.md")):
        title, body = path.read_text(encoding="utf8").strip().split("\n", 1)
        yield {"source": path.name, "title": title, "body": body}


def hybrid(query):
    import weaviate
    from weaviate.classes.config import Configure, DataType, Property
    from weaviate.classes.query import HybridFusion

    with weaviate.connect_to_local(host=WEAVIATE) as client:
        name = "ProcurePolicy"
        if not client.collections.exists(name):
            client.collections.create(
                name,
                vector_config=Configure.Vectors.self_provided(),
                properties=[
                    Property(name=k, data_type=DataType.TEXT) for k in ("source", "title", "body")
                ],
            )
        collection = client.collections.get(name)
        for doc in documents():
            key = str(uuid.uuid5(uuid.NAMESPACE_URL, doc["source"]))
            obj = collection.query.fetch_object_by_id(key)
            if not obj or obj.properties != doc:
                method = collection.data.replace if obj else collection.data.insert
                method(uuid=key, properties=doc, vector=vector(doc["title"] + " " + doc["body"]))
        result = collection.query.hybrid(
            query=query,
            vector=vector(query),
            alpha=0.5,
            fusion_type=HybridFusion.RELATIVE_SCORE,
            limit=3,
        )
        return [obj.properties for obj in result.objects]


def search_policy(query: str) -> dict:
    """Retrieve up to three relevant procurement policy sections with file citations."""
    if WEAVIATE:
        return {"engine": "Weaviate hybrid", "docs": hybrid(query)}
    tokens, v = set(words(query)), vector(query)

    def score(doc):
        text = doc["title"] + " " + doc["body"]
        return (
            2 * len(tokens.intersection(words(doc["title"])))
            + len(tokens.intersection(words(text)))
            + similarity(v, vector(text))
        )

    return {
        "engine": "Local text + vector",
        "docs": sorted(documents(), key=score, reverse=True)[:3],
    }
