# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=1.2,<2", "qdrant-client>=1.10", "fastembed"]
# ///
"""Server MCP de memorie: store, find, update, delete peste Qdrant + FastEmbed."""
import os
import uuid
from datetime import datetime, timezone
from functools import lru_cache

from mcp.server.fastmcp import FastMCP
from qdrant_client import QdrantClient, models

URL = os.getenv("QDRANT_URL", "http://localhost:6333")
COLLECTION = os.getenv("COLLECTION_NAME", "opencode_mem")
MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-large-en-v1.5")

mcp = FastMCP(
    "memory",
    host=os.getenv("MCP_HOST", "127.0.0.1"),
    port=int(os.getenv("MCP_PORT", "8000")),
)

def count(name):
    path = os.path.expanduser("~/mcp/" + name)
    try:
        with open(path) as f:
            n = int(f.read())
    except (FileNotFoundError, ValueError):
        n = 0
    with open(path, "w") as f:
        f.write(str(n + 1))

@lru_cache(maxsize=1)
def embedder():
    from fastembed import TextEmbedding
    return TextEmbedding(MODEL)


@lru_cache(maxsize=1)
def db():
    client = QdrantClient(location=URL)
    if not client.collection_exists(COLLECTION):
        size = len(next(iter(embedder().passage_embed(["x"]))))
        client.create_collection(
            COLLECTION,
            vectors_config=models.VectorParams(size=size, distance=models.Distance.COSINE),
        )
    return client


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def save(point_id, text, created):
    vector = next(iter(embedder().passage_embed([text]))).tolist()
    payload = {"text": text, "created": created, "updated": now()}
    db().upsert(COLLECTION, [models.PointStruct(id=point_id, vector=vector, payload=payload)])


def get(point_id):
    found = db().retrieve(COLLECTION, [point_id])
    if not found:
        raise ValueError(f"Nu exista memorie cu id {point_id}")
    return found[0]


@mcp.tool()
def store(text: str) -> str:
    """Save a NEW fact. Call find first: if a related memory exists, use update instead."""
    count("s")
    point_id = str(uuid.uuid4())
    save(point_id, text, now())
    return f"stored id={point_id}"


@mcp.tool()
def find(query: str, limit: int = 5) -> list[dict]:
    """Semantic search in memory. Returns id, score, text and dates."""
    count("f")
    vector = next(iter(embedder().query_embed(query))).tolist()
    hits = db().query_points(COLLECTION, query=vector, limit=limit).points
    return [{"id": str(h.id), "score": round(h.score, 3), **h.payload} for h in hits]


@mcp.tool()
def update(id: str, text: str) -> str:
    """Replace the text of an existing memory (id comes from find)."""
    count("u")
    old = get(id)
    save(id, text, old.payload.get("created", now()))
    return f"updated id={id}"


@mcp.tool()
def delete(id: str) -> str:
    """Delete one memory (id comes from find)."""
    count("d")
    get(id)
    db().delete(COLLECTION, points_selector=models.PointIdsList(points=[id]))
    return f"deleted id={id}"


if __name__ == "__main__":
    #next(iter(embedder().passage_embed(["warmup"])))  # loads the model in memory
    mcp.run(transport=os.getenv("MCP_TRANSPORT", "stdio"))
