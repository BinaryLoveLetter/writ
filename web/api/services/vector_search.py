import logging
import os
import json
import numpy as np
from pathlib import Path
from typing import List, Dict, Optional, Any

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
VECTOR_DIR = Path(os.environ.get("VECTOR_INDEX_DIR", str(PROJECT_ROOT / "data" / "vector_index")))
try:
    VECTOR_DIR.as_posix().encode('ascii')
except UnicodeEncodeError:
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(512)
        ctypes.windll.kernel32.GetShortPathNameW(str(VECTOR_DIR), buf, 512)
        short_path = buf.value
        if short_path and short_path != str(VECTOR_DIR):
            VECTOR_DIR = Path(short_path)
        else:
            VECTOR_DIR = Path("C:/writ_vector_index")
    except Exception:
        VECTOR_DIR = Path("C:/writ_vector_index")
META_PATH = VECTOR_DIR / "metadata.json"
INDEX_PATH = VECTOR_DIR / "index.faiss"
ID_MAP_PATH = VECTOR_DIR / "id_map.json"

HF_CACHE_DIR = PROJECT_ROOT / ".cache" / "huggingface"
HF_CACHE_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("HF_HOME", str(HF_CACHE_DIR))

_bge_model = None
_faiss_index = None
_id_map = None
_metadata = None

BGE_MODEL_NAME = "BAAI/bge-m3"


def _get_bge_model():
    global _bge_model
    if _bge_model is None:
        import torch

        device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"加载 BGE-M3 模型到 {device}...")

        try:
            from FlagEmbedding import BGEM3FlagModel
            _bge_model = {
                "type": "flag",
                "model": BGEM3FlagModel(
                    BGE_MODEL_NAME,
                    use_fp16=(device == "cuda"),
                    device=device,
                ),
                "device": device,
            }
            logger.info(f"BGE-M3 模型加载完成 (FlagEmbedding, {device})")
        except ImportError:
            from sentence_transformers import SentenceTransformer
            _bge_model = {
                "type": "st",
                "model": SentenceTransformer(
                    BGE_MODEL_NAME,
                    device=device,
                ),
                "device": device,
            }
            logger.info(f"BGE-M3 模型加载完成 (sentence-transformers, {device})")
    return _bge_model


def get_embeddings(texts: List[str]) -> List[List[float]]:
    model_info = _get_bge_model()

    if model_info["type"] == "flag":
        model = model_info["model"]
        result = model.encode(texts, max_length=8192)
        if len(texts) == 1:
            return [result["dense_vecs"].tolist()]
        return [vec.tolist() for vec in result["dense_vecs"]]
    else:
        model = model_info["model"]
        embeddings = model.encode(
            texts,
            normalize_embeddings=True,
            batch_size=len(texts) if len(texts) <= 16 else 16,
            show_progress_bar=False,
        )
        if len(texts) == 1:
            return [embeddings[0].tolist()]
        return [emb.tolist() for emb in embeddings]


def get_embedding(text: str) -> List[float]:
    return get_embeddings([text])[0]


def _load_index():
    global _faiss_index, _id_map, _metadata

    if _faiss_index is not None:
        return

    VECTOR_DIR.mkdir(parents=True, exist_ok=True)

    if INDEX_PATH.exists() and ID_MAP_PATH.exists():
        import faiss
        _faiss_index = faiss.read_index(str(INDEX_PATH))
        with open(ID_MAP_PATH, "r", encoding="utf-8") as f:
            _id_map = json.load(f)
        with open(META_PATH, "r", encoding="utf-8") as f:
            _metadata = json.load(f)
        logger.info(f"加载 FAISS 索引: {_faiss_index.ntotal} 条")
    else:
        import faiss
        _faiss_index = faiss.IndexFlatIP(1024)
        _id_map = []
        _metadata = {}
        logger.info("创建新的 FAISS 索引")


def _save_index():
    global _faiss_index, _id_map, _metadata

    if _faiss_index is None:
        return

    VECTOR_DIR.mkdir(parents=True, exist_ok=True)

    import faiss
    faiss.write_index(_faiss_index, str(INDEX_PATH))

    tmp_id = ID_MAP_PATH.with_suffix(".tmp")
    with open(tmp_id, "w", encoding="utf-8") as f:
        json.dump(_id_map, f, ensure_ascii=False)
    if ID_MAP_PATH.exists():
        ID_MAP_PATH.unlink()
    tmp_id.rename(ID_MAP_PATH)

    tmp_meta = META_PATH.with_suffix(".tmp")
    with open(tmp_meta, "w", encoding="utf-8") as f:
        json.dump(_metadata, f, ensure_ascii=False)
    if META_PATH.exists():
        META_PATH.unlink()
    tmp_meta.rename(META_PATH)

    logger.info(f"保存 FAISS 索引: {_faiss_index.ntotal} 条")


def build_index():
    from web.database import fetch_all

    _load_index()

    existing_ids = set(_id_map)
    refs = fetch_all(
        'SELECT id, title, author, plot_types, summary, preview, word_count, analysis_status '
        'FROM "references"'
    )

    new_ids = []
    new_docs = []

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
            doc_parts.append(f"简介：{ref['summary'][:200]}")

        doc = "\n".join(doc_parts)
        if not doc.strip():
            continue

        new_ids.append(ref['id'])
        new_docs.append(doc)
        _metadata[ref['id']] = {
            "title": (ref.get('title') or '')[:200],
            "author": (ref.get('author') or '')[:100],
            "plot_types": (ref.get('plot_types') or '')[:200],
            "word_count": ref.get('word_count', 0) or 0,
            "analysis_status": ref.get('analysis_status') or 'pending',
        }

    if not new_ids:
        logger.info(f"向量索引已是最新，共{len(existing_ids)}条")
        return {"total": len(existing_ids), "new": 0}

    logger.info(f"开始为 {len(new_ids)} 部小说生成Embedding (BGE-M3)...")

    import faiss

    batch_size = 16
    save_interval = 1000
    for i in range(0, len(new_ids), batch_size):
        batch_ids = new_ids[i:i + batch_size]
        batch_docs = new_docs[i:i + batch_size]

        try:
            embeddings = get_embeddings(batch_docs)
            vectors = np.array(embeddings, dtype=np.float32)
            _faiss_index.add(vectors)
            _id_map.extend(batch_ids)
            logger.info(f"  已索引 {min(i + batch_size, len(new_ids))}/{len(new_ids)}")
        except Exception as e:
            logger.error(f"  批次 {i}-{i+batch_size} 索引失败: {e}")
            for j, single_id in enumerate(batch_ids):
                try:
                    single_emb = get_embeddings([batch_docs[j]])
                    vector = np.array(single_emb, dtype=np.float32)
                    _faiss_index.add(vector)
                    _id_map.append(single_id)
                except Exception as e2:
                    logger.error(f"  单条 {single_id} 也失败: {e2}")
            continue

        if (i + batch_size) % save_interval == 0:
            _save_index()
            logger.info(f"  增量保存完成 ({_faiss_index.ntotal} 条)")

    _save_index()

    total = _faiss_index.ntotal
    logger.info(f"向量索引构建完成，共 {total} 条")
    return {"total": total, "new": len(new_ids)}


def semantic_search(query: str, n_results: int = 50, filter_analyzed: bool = False,
                    genre: Optional[str] = None, min_words: int = 0) -> List[Dict[str, Any]]:
    _load_index()

    if _faiss_index.ntotal == 0:
        return []

    query_embedding = get_embedding(query)
    query_vector = np.array([query_embedding], dtype=np.float32)

    k = min(n_results * 3, _faiss_index.ntotal)
    distances, indices = _faiss_index.search(query_vector, k)

    output = []
    for i, idx in enumerate(indices[0]):
        if idx < 0 or idx >= len(_id_map):
            continue

        ref_id = _id_map[idx]
        meta = _metadata.get(ref_id, {})

        if filter_analyzed and meta.get("analysis_status") != "completed":
            continue
        if genre and genre not in (meta.get("plot_types") or ""):
            continue
        if min_words > 0 and (meta.get("word_count") or 0) < min_words:
            continue

        similarity = float(distances[0][i])
        output.append({
            "id": ref_id,
            "title": meta.get("title", ""),
            "author": meta.get("author", ""),
            "plot_types": meta.get("plot_types", ""),
            "word_count": meta.get("word_count", 0),
            "analysis_status": meta.get("analysis_status", "pending"),
            "similarity": round(similarity, 4),
        })

        if len(output) >= n_results:
            break

    return output


def add_to_index(ref_id: str, title: str, author: str = "", plot_types: str = "",
                 summary: str = "", preview: str = "", word_count: int = 0,
                 analysis_status: str = "pending"):
    _load_index()

    import faiss

    doc_parts = []
    if title:
        doc_parts.append(f"标题：{title}")
    if author:
        doc_parts.append(f"作者：{author}")
    if plot_types:
        doc_parts.append(f"题材：{plot_types}")
    if summary:
        doc_parts.append(f"简介：{summary[:200]}")

    doc = "\n".join(doc_parts)
    if not doc.strip():
        return

    if ref_id in _id_map:
        idx = _id_map.index(ref_id)
        ids_to_remove = [idx]
        _faiss_index.remove_ids(np.array(ids_to_remove, dtype=np.int64))
        _id_map.pop(idx)

    embedding = get_embedding(doc)
    vector = np.array([embedding], dtype=np.float32)
    _faiss_index.add(vector)
    _id_map.append(ref_id)
    _metadata[ref_id] = {
        "title": (title or '')[:200],
        "author": (author or '')[:100],
        "plot_types": (plot_types or '')[:200],
        "word_count": word_count or 0,
        "analysis_status": analysis_status or 'pending',
    }

    _save_index()


def update_analysis_status(ref_id: str, status: str):
    _load_index()
    if ref_id in _metadata:
        _metadata[ref_id]["analysis_status"] = status
        _save_index()


def get_index_stats() -> Dict:
    _load_index()
    import torch
    cuda_available = torch.cuda.is_available()
    model_type = "unknown"
    if _bge_model is not None:
        model_type = _bge_model.get("type", "unknown")
    return {
        "total_vectors": _faiss_index.ntotal if _faiss_index else 0,
        "index_dir": str(VECTOR_DIR),
        "embedding_model": BGE_MODEL_NAME,
        "model_backend": model_type,
        "device": "cuda" if cuda_available else "cpu",
        "gpu_name": torch.cuda.get_device_name(0) if cuda_available else None,
    }
