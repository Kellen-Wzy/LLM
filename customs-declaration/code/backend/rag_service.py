import os
import chromadb
from sentence_transformers import SentenceTransformer

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "chroma_data")

_model = None
_collection = None


def _get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer("shibing624/text2vec-base-chinese")
    return _model


def _get_collection():
    global _collection
    if _collection is None:
        client = chromadb.PersistentClient(path=DB_PATH)
        _collection = client.get_or_create_collection(
            name="customs_history",
            metadata={"hnsw:space": "cosine"},
        )
        # 如果集合为空，自动加载种子数据
        if _collection.count() == 0:
            _load_seed_data(_collection)
    return _collection


def _load_seed_data(collection):
    """从hs_data.py加载种子数据到ChromaDB。"""
    from backend.hs_data import SEED_DATA

    model = _get_model()
    documents = [item["text"] for item in SEED_DATA]
    metadatas = [item["metadata"] for item in SEED_DATA]
    ids = [item["id"] for item in SEED_DATA]
    embeddings = model.encode(documents).tolist()

    collection.add(
        documents=documents,
        metadatas=metadatas,
        ids=ids,
        embeddings=embeddings,
    )


def search_similar(query_text: str, top_k: int = 3) -> tuple[list[str], list[dict]]:
    """根据文本查询相似的历史报关记录。"""
    collection = _get_collection()
    model = _get_model()
    query_embedding = model.encode([query_text]).tolist()

    results = collection.query(
        query_embeddings=query_embedding,
        n_results=top_k,
    )
    return results["documents"][0], results["metadatas"][0]


def add_record(doc_id: str, text: str, metadata: dict):
    """添加或更新一条记录到知识库。"""
    collection = _get_collection()
    model = _get_model()
    embedding = model.encode([text]).tolist()

    # 先尝试删除已有记录（如果存在）
    try:
        collection.delete(ids=[doc_id])
    except Exception:
        pass

    collection.add(
        documents=[text],
        metadatas=[metadata],
        ids=[doc_id],
        embeddings=embedding,
    )
