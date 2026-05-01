import logging
import os
from pathlib import Path
from typing import List, Dict, Optional, Any

import chromadb
from chromadb.config import Settings as ChromaSettings

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
CHROMA_DIR = PROJECT_ROOT / "data" / "chroma_db"

HF_CACHE_DIR = PROJECT_ROOT / ".cache" / "huggingface"
HF_CACHE_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("HF_HOME", str(HF_CACHE_DIR))

_chroma_client = None
_collection = None
_bge_model = None

BGE_MODEL_NAME = "BAAI/bge-m3"


def _get_chroma_client():
    global _chroma_client
    if _chroma_client is None:
        CHROMA_DIR.mkdir(parents=True, exist_ok=True)
        _chroma_client = chromadb.PersistentClient(
            path=str(CHROMA_DIR),
            settings=ChromaSettings(anonymized_telemetry=False)
        )
    return _chroma_client


def _get_collection():
    global _collection
    if _collection is None:
        client = _get_chroma_client()
        _collection = client.get_or_create_collection(
            name="references",
            metadata={"hnsw:space": "cosine"}
        )
    return _collection


def _get_bge_model():
    global _bge_model
    if _bge_model is None:
        from FlagEmbedding import BGEM3FlagModel
        import torch

        device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"加载 BGE-M3 模型到 {device}...")

        _bge_model = BGEM3FlagModel(
            BGE_MODEL_NAME,
            use_fp16=(device == "cuda"),
            device=device,
        )
        logger.info(f"BGE-M3 模型加载完成 ({device})")
    return _bge_model


def get_embeddings(texts: List[str]) -> List[List[float]]:
    model = _get_bge_model()

    if len(texts) == 1:
        result = model.encode(texts[0], max_length=8192)
        return [result["dense_vecs"].tolist()]

    result = model.encode(texts, max_length=8192)
    return [vec.tolist() for vec in result["dense_vecs"]]


def get_embedding(text: str) -> List[float]:
    return get_embeddings([text])[0]


def build_index():
    from web.database import fetch_all

    collection = _get_collection()
    existing_ids = set(collection.get()["ids"]) if collection.count() > 0 else set()

    refs = fetch_all(
        'SELECT id, title, author, plot_types, summary, preview, word_count, analysis_status '
        'FROM "references"'
    )

    new_ids = []
    new_docs = []
    new_metadatas = []

    for ref in refs:
        if ref['id'] in existing_ids:
            continue

        doc_parts = []
        if ref.get('title'):
            doc_parts.append(f"标题：{ref['title']}")
        if ref.get('author'):
            doc_parts.append(f"作者：{ref['author']}")
        if ref.get('plot_types'):
            doc_parts.append(f"题材：{ref['plot_types']}")
        if ref.get('summary'):
            doc_parts.append(f"简介：{ref['summary']}")
        if ref.get('preview'):
            preview = ref['preview'][:500]
            doc_parts.append(f"内容预览：{preview}")

        doc = "\n".join(doc_parts)
        if not doc.strip():
            continue

        new_ids.append(ref['id'])
        new_docs.append(doc)
        new_metadatas.append({
            "title": ref.get('title', '')[:200],
            "author": ref.get('author', '')[:100],
            "plot_types": ref.get('plot_types', '')[:200],
            "word_count": ref.get('word_count', 0) or 0,
            "analysis_status": ref.get('analysis_status', 'pending'),
        })

    if not new_ids:
        logger.info(f"向量索引已是最新，共{len(existing_ids)}条")
        return {"total": len(existing_ids), "new": 0}

    logger.info(f"开始为 {len(new_ids)} 部小说生成Embedding (BGE-M3)...")

    batch_size = 32
    for i in range(0, len(new_ids), batch_size):
        batch_ids = new_ids[i:i + batch_size]
        batch_docs = new_docs[i:i + batch_size]
        batch_metas = new_metadatas[i:i + batch_size]

        try:
            embeddings = get_embeddings(batch_docs)
            collection.add(
                ids=batch_ids,
                documents=batch_docs,
                embeddings=embeddings,
                metadatas=batch_metas
            )
            logger.info(f"  已索引 {min(i + batch_size, len(new_ids))}/{len(new_ids)}")
        except Exception as e:
            logger.error(f"  批次 {i}-{i+batch_size} 索引失败: {e}")
            for j, single_id in enumerate(batch_ids):
                try:
                    single_emb = get_embeddings([batch_docs[j]])
                    collection.add(
                        ids=[single_id],
                        documents=[batch_docs[j]],
                        embeddings=single_emb,
                        metadatas=[batch_metas[j]]
                    )
                except Exception as e2:
                    logger.error(f"  单条 {single_id} 也失败: {e2}")
            continue

    total = collection.count()
    logger.info(f"向量索引构建完成，共 {total} 条")
    return {"total": total, "new": len(new_ids)}


def semantic_search(query: str, n_results: int = 50, filter_analyzed: bool = False,
                    genre: Optional[str] = None, min_words: int = 0) -> List[Dict[str, Any]]:
    collection = _get_collection()
    if collection.count() == 0:
        return []

    query_embedding = get_embedding(query)

    where_filter = None
    conditions = []
    if filter_analyzed:
        conditions.append({"analysis_status": "completed"})
    if genre:
        conditions.append({"plot_types": {"$contains": genre}})
    if min_words > 0:
        conditions.append({"word_count": {"$gte": min_words}})

    if len(conditions) == 1:
        where_filter = conditions[0]
    elif len(conditions) > 1:
        where_filter = {"$and": conditions}

    try:
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=min(n_results, collection.count()),
            where=where_filter,
            include=["documents", "metadatas", "distances"]
        )
    except Exception as e:
        logger.error(f"语义搜索失败: {e}")
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=min(n_results, collection.count()),
            include=["documents", "metadatas", "distances"]
        )

    if not results or not results["ids"] or not results["ids"][0]:
        return []

    output = []
    for i, ref_id in enumerate(results["ids"][0]):
        meta = results["metadatas"][0][i] if results["metadatas"] else {}
        distance = results["distances"][0][i] if results["distances"] else 0
        similarity = 1 - distance

        output.append({
            "id": ref_id,
            "title": meta.get("title", ""),
            "author": meta.get("author", ""),
            "plot_types": meta.get("plot_types", ""),
            "word_count": meta.get("word_count", 0),
            "analysis_status": meta.get("analysis_status", "pending"),
            "similarity": round(similarity, 4),
        })

    return output


def add_to_index(ref_id: str, title: str, author: str = "", plot_types: str = "",
                 summary: str = "", preview: str = "", word_count: int = 0,
                 analysis_status: str = "pending"):
    collection = _get_collection()

    doc_parts = []
    if title:
        doc_parts.append(f"标题：{title}")
    if author:
        doc_parts.append(f"作者：{author}")
    if plot_types:
        doc_parts.append(f"题材：{plot_types}")
    if summary:
        doc_parts.append(f"简介：{summary}")
    if preview:
        doc_parts.append(f"内容预览：{preview[:500]}")

    doc = "\n".join(doc_parts)
    if not doc.strip():
        return

    embedding = get_embedding(doc)

    collection.upsert(
        ids=[ref_id],
        documents=[doc],
        embeddings=[embedding],
        metadatas=[{
            "title": title[:200],
            "author": author[:100],
            "plot_types": plot_types[:200],
            "word_count": word_count or 0,
            "analysis_status": analysis_status,
        }]
    )


def update_analysis_status(ref_id: str, status: str):
    collection = _get_collection()
    try:
        existing = collection.get(ids=[ref_id], include=["metadatas", "documents", "embeddings"])
        if existing and existing["ids"]:
            meta = existing["metadatas"][0]
            meta["analysis_status"] = status
            collection.update(
                ids=[ref_id],
                metadatas=[meta]
            )
    except Exception as e:
        logger.debug(f"更新分析状态失败: {e}")


def get_index_stats() -> Dict:
    collection = _get_collection()
    import torch
    return {
        "total_vectors": collection.count(),
        "collection_name": collection.name,
        "chroma_dir": str(CHROMA_DIR),
        "embedding_model": BGE_MODEL_NAME,
        "device": "cuda" if torch.cuda.is_available() else "cpu",
        "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
    }
