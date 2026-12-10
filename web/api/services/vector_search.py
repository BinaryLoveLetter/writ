import logging
import os
import json
import threading
import importlib.metadata
import importlib.util
import re
from pathlib import Path
from typing import List, Dict, Optional, Any

logger = logging.getLogger(__name__)


def _env_value(key: str, default: str = "") -> str:
    raw_value = os.environ.get(key, default)
    if raw_value is None:
        return default
    return str(raw_value).strip()

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
VECTOR_DIR = Path(
    _env_value("VECTOR_INDEX_DIR", str(PROJECT_ROOT / "data" / "vector_index"))
)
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
    except Exception as e:
        logger.warning(f"向量索引目录初始化失败: {e}")
        VECTOR_DIR = Path("C:/writ_vector_index")
META_PATH = VECTOR_DIR / "metadata.json"
INDEX_PATH = VECTOR_DIR / "index.faiss"
ID_MAP_PATH = VECTOR_DIR / "id_map.json"
FAISS_ID_MAP_PATH = VECTOR_DIR / "faiss_id_map.json"

HF_CACHE_DIR = Path(
    _env_value("HF_HOME", str(PROJECT_ROOT / ".cache" / "huggingface"))
)
if not HF_CACHE_DIR.is_absolute():
    HF_CACHE_DIR = PROJECT_ROOT / HF_CACHE_DIR
HF_CACHE_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("HF_HOME", str(HF_CACHE_DIR))

_bge_model = None
_faiss_index = None
_id_map = None
_faiss_id_map = None
_faiss_id_reverse = None
_metadata = None
_next_faiss_id = 0
_lock = threading.RLock()
_index_type = "flat"
_numpy_module = None

BGE_MODEL_NAME = "BAAI/bge-m3"
IVF_NLIST = 256
IVF_NPROBE = 32
IVF_THRESHOLD = 10000

DEPENDENCY_CHECKS = [
    {"name": "numpy", "module": "numpy", "package": "numpy", "required": True},
    {"name": "faiss", "module": "faiss", "package": "faiss-cpu", "required": True},
    {"name": "torch", "module": "torch", "package": "torch", "required": True},
    {"name": "FlagEmbedding", "module": "FlagEmbedding", "package": "FlagEmbedding", "required": False},
    {"name": "sentence_transformers", "module": "sentence_transformers", "package": "sentence-transformers", "required": False},
    {"name": "transformers", "module": "transformers", "package": "transformers", "required": False},
    {"name": "torchvision", "module": "torchvision", "package": "torchvision", "required": False},
]

SECRET_PATTERNS = [
    re.compile(r"sk-(?:cp|ant|proj)-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"Bearer\s+\S+", re.IGNORECASE),
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),
]


def _get_numpy():
    global _numpy_module
    if _numpy_module is None:
        import numpy as np
        _numpy_module = np
    return _numpy_module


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
    np = _get_numpy()
    model_info = _get_bge_model()

    if model_info["type"] == "flag":
        model = model_info["model"]
        result = model.encode(texts, max_length=512)
        dense_vecs = np.asarray(result["dense_vecs"], dtype=np.float32)
        if dense_vecs.ndim == 1:
            return [dense_vecs.tolist()]
        if dense_vecs.ndim == 2:
            return [vec.tolist() for vec in dense_vecs]
        raise ValueError(f"Unexpected FlagEmbedding dense_vecs shape: {dense_vecs.shape}")
    else:
        model = model_info["model"]
        embeddings = model.encode(
            texts,
            normalize_embeddings=True,
            batch_size=len(texts) if len(texts) <= 16 else 16,
            show_progress_bar=False,
        )
        dense_vecs = np.asarray(embeddings, dtype=np.float32)
        if dense_vecs.ndim == 1:
            return [dense_vecs.tolist()]
        return [vec.tolist() for vec in dense_vecs]


def get_embedding(text: str) -> List[float]:
    return get_embeddings([text])[0]


def _safe_error_summary(exc: BaseException) -> str:
    message = f"{type(exc).__name__}: {exc}"
    for pattern in SECRET_PATTERNS:
        message = pattern.sub("[REDACTED]", message)
    return message[:600]


def _semantic_dependency_advice(error_text: str) -> str:
    lowered = error_text.lower()
    if "pretrainedmodel" in lowered or "torchvision" in lowered:
        return (
            "sentence-transformers/transformers is installed but cannot load its "
            "runtime model class; install a torchvision build compatible with the "
            "current torch build, or install FlagEmbedding to use the preferred BGE-M3 backend."
        )
    if "flagembedding" in lowered:
        return "Install FlagEmbedding or keep sentence-transformers as the fallback embedding backend."
    if "sentence_transformers" in lowered or "sentence-transformers" in lowered:
        return "Install sentence-transformers, or install FlagEmbedding for the preferred BGE-M3 backend."
    if "faiss" in lowered:
        return "Install faiss-cpu/faiss-gpu and rebuild the vector index."
    return "Check optional semantic-search dependencies, then rerun vector index stats with runtime checking."


def get_semantic_dependency_status() -> list[dict[str, Any]]:
    statuses: list[dict[str, Any]] = []
    for item in DEPENDENCY_CHECKS:
        module_name = item["module"]
        package_name = item["package"]
        available = importlib.util.find_spec(module_name) is not None
        version = ""
        if available:
            try:
                version = importlib.metadata.version(package_name)
            except importlib.metadata.PackageNotFoundError:
                try:
                    version = importlib.metadata.version(module_name)
                except importlib.metadata.PackageNotFoundError:
                    version = ""
        statuses.append(
            {
                "name": item["name"],
                "module": module_name,
                "package": package_name,
                "available": available,
                "version": version,
                "required": bool(item["required"]),
            }
        )
    return statuses


def get_semantic_runtime_status(check_model: bool = False) -> dict[str, Any]:
    dependencies = get_semantic_dependency_status()
    backend = _bge_model.get("type", "unknown") if _bge_model is not None else "unknown"
    status: dict[str, Any] = {
        "model_checked": bool(check_model),
        "model_status": "available" if _bge_model is not None else "not_checked",
        "semantic_search_ready": _bge_model is not None,
        "model_backend": backend,
        "embedding_model": BGE_MODEL_NAME,
        "dependencies": dependencies,
        "error_type": "",
        "error": "",
        "operator_action": "",
    }

    if not check_model:
        return status

    try:
        model_info = _get_bge_model()
        status.update(
            {
                "model_status": "available",
                "semantic_search_ready": True,
                "model_backend": model_info.get("type", "unknown"),
            }
        )
    except Exception as exc:
        error = _safe_error_summary(exc)
        status.update(
            {
                "model_status": "unavailable",
                "semantic_search_ready": False,
                "model_backend": "unknown",
                "error_type": type(exc).__name__,
                "error": error,
                "operator_action": _semantic_dependency_advice(error),
            }
        )
    return status


def _migrate_old_index(faiss_index, old_id_map):
    """将旧版 IndexFlatIP 索引迁移为 IndexIDMap"""
    import faiss
    np = _get_numpy()
    if isinstance(faiss_index, faiss.IndexIDMap):
        return faiss_index, {}

    ntotal = faiss_index.ntotal
    if ntotal == 0:
        base = faiss.IndexFlatIP(1024)
        new_index = faiss.IndexIDMap(base)
        return new_index, {}

    vectors = faiss_index.reconstruct_n(0, ntotal)
    base = faiss.IndexFlatIP(1024)
    new_index = faiss.IndexIDMap(base)

    faiss_id_map = {}
    ids = np.arange(ntotal, dtype=np.int64)
    new_index.add_with_ids(vectors, ids)

    for i, uuid_str in enumerate(old_id_map):
        faiss_id_map[uuid_str] = i

    logger.info(f"迁移旧索引: {ntotal} 条向量, IndexFlatIP -> IndexIDMap")
    return new_index, faiss_id_map


def _maybe_upgrade_to_ivf():
    global _faiss_index, _index_type
    import faiss
    np = _get_numpy()

    ntotal = _faiss_index.ntotal
    if ntotal < IVF_THRESHOLD:
        _index_type = "flat"
        return

    base_index = _faiss_index
    if isinstance(base_index, faiss.IndexIDMap):
        base_index = base_index.index

    if isinstance(base_index, faiss.IndexIVFFlat):
        _index_type = "ivf"
        return

    nlist = min(IVF_NLIST, int(np.sqrt(ntotal)))
    quantizer = faiss.IndexFlatIP(1024)
    ivf = faiss.IndexIVFFlat(quantizer, 1024, nlist, faiss.METRIC_INNER_PRODUCT)

    vectors = _faiss_index.reconstruct_n(0, ntotal)
    ids = np.array([_faiss_id_map[uid] for uid in _id_map if uid in _faiss_id_map], dtype=np.int64)

    if len(ids) != ntotal:
        logger.warning(f"ID映射不完整 ({len(ids)}/{ntotal})，跳过IVF升级")
        _index_type = "flat"
        return

    ivf.train(vectors)
    ivf.add_with_ids(vectors, ids)
    ivf.nprobe = IVF_NPROBE

    _faiss_index = ivf
    _index_type = "ivf"
    logger.info(f"索引升级: IndexFlatIP -> IndexIVFFlat (nlist={nlist}, nprobe={IVF_NPROBE}, total={ntotal})")


def _maybe_downgrade_to_flat():
    global _faiss_index, _index_type
    import faiss
    np = _get_numpy()

    if _index_type != "ivf":
        return

    ntotal = _faiss_index.ntotal
    if ntotal >= IVF_THRESHOLD:
        return

    vectors = _faiss_index.reconstruct_n(0, ntotal)
    ids = np.array([_faiss_id_map[uid] for uid in _id_map if uid in _faiss_id_map], dtype=np.int64)

    base = faiss.IndexFlatIP(1024)
    new_index = faiss.IndexIDMap(base)
    if ntotal > 0 and len(ids) == ntotal:
        new_index.add_with_ids(vectors, ids)

    _faiss_index = new_index
    _index_type = "flat"
    logger.info(f"索引降级: IndexIVFFlat -> IndexIDMap (total={ntotal})")


def _load_index():
    global _faiss_index, _id_map, _faiss_id_map, _metadata, _next_faiss_id, _index_type

    if _faiss_index is not None:
        return

    with _lock:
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

            if FAISS_ID_MAP_PATH.exists():
                with open(FAISS_ID_MAP_PATH, "r", encoding="utf-8") as f:
                    _faiss_id_map = json.load(f)
                _next_faiss_id = max(_faiss_id_map.values()) + 1 if _faiss_id_map else 0
            else:
                _faiss_index, _faiss_id_map = _migrate_old_index(_faiss_index, _id_map)
                _next_faiss_id = len(_id_map)

            if not isinstance(_faiss_index, faiss.IndexIDMap):
                _faiss_index, _faiss_id_map = _migrate_old_index(_faiss_index, _id_map)
                _next_faiss_id = len(_id_map)

            _index_type = "ivf" if isinstance(_faiss_index, faiss.IndexIVFFlat) else "flat"
            _faiss_id_reverse = {fid: uid for uid, fid in _faiss_id_map.items()}
            logger.info(f"加载 FAISS 索引: {_faiss_index.ntotal} 条 (type={_index_type})")
        else:
            import faiss
            base = faiss.IndexFlatIP(1024)
            _faiss_index = faiss.IndexIDMap(base)
            _id_map = []
            _faiss_id_map = {}
            _faiss_id_reverse = {}
            _metadata = {}
            _next_faiss_id = 0
            _index_type = "flat"
            logger.info("创建新的 FAISS 索引 (IndexIDMap)")


def _save_index():
    global _faiss_index, _id_map, _faiss_id_map, _metadata

    if _faiss_index is None:
        return

    with _lock:
        VECTOR_DIR.mkdir(parents=True, exist_ok=True)

        import faiss
        faiss.write_index(_faiss_index, str(INDEX_PATH))

        tmp_id = ID_MAP_PATH.with_suffix(".tmp")
        with open(tmp_id, "w", encoding="utf-8") as f:
            json.dump(_id_map, f, ensure_ascii=False)
        if ID_MAP_PATH.exists():
            ID_MAP_PATH.unlink()
        tmp_id.rename(ID_MAP_PATH)

        tmp_fid = FAISS_ID_MAP_PATH.with_suffix(".tmp")
        with open(tmp_fid, "w", encoding="utf-8") as f:
            json.dump(_faiss_id_map, f, ensure_ascii=False)
        if FAISS_ID_MAP_PATH.exists():
            FAISS_ID_MAP_PATH.unlink()
        tmp_fid.rename(FAISS_ID_MAP_PATH)

        tmp_meta = META_PATH.with_suffix(".tmp")
        with open(tmp_meta, "w", encoding="utf-8") as f:
            json.dump(_metadata, f, ensure_ascii=False)
        if META_PATH.exists():
            META_PATH.unlink()
        tmp_meta.rename(META_PATH)

        logger.info(f"保存 FAISS 索引: {_faiss_index.ntotal} 条")


def _alloc_faiss_id():
    global _next_faiss_id
    fid = _next_faiss_id
    _next_faiss_id += 1
    return fid


def build_index():
    from web.database import fetch_all

    _load_index()
    np = _get_numpy()

    with _lock:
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

        batch_size = 16
        save_interval = 1000
        for i in range(0, len(new_ids), batch_size):
            batch_ids = new_ids[i:i + batch_size]
            batch_docs = new_docs[i:i + batch_size]

            try:
                embeddings = get_embeddings(batch_docs)
                vectors = np.array(embeddings, dtype=np.float32)
                faiss_ids = np.array([_alloc_faiss_id() for _ in batch_ids], dtype=np.int64)
                _faiss_index.add_with_ids(vectors, faiss_ids)
                for j, ref_id in enumerate(batch_ids):
                    _id_map.append(ref_id)
                    _faiss_id_map[ref_id] = int(faiss_ids[j])
                logger.info(f"  已索引 {min(i + batch_size, len(new_ids))}/{len(new_ids)}")
            except Exception as e:
                logger.error(f"  批次 {i}-{i+batch_size} 索引失败: {e}")
                for j, single_id in enumerate(batch_ids):
                    try:
                        single_emb = get_embeddings([batch_docs[j]])
                        vector = np.array(single_emb, dtype=np.float32)
                        fid = _alloc_faiss_id()
                        _faiss_index.add_with_ids(vector, np.array([fid], dtype=np.int64))
                        _id_map.append(single_id)
                        _faiss_id_map[single_id] = fid
                    except Exception as e2:
                        logger.error(f"  单条 {single_id} 也失败: {e2}")
                continue

            if (i + batch_size) % save_interval == 0:
                _save_index()
                logger.info(f"  增量保存完成 ({_faiss_index.ntotal} 条)")

        _save_index()

        _maybe_upgrade_to_ivf()
        if _index_type == "ivf":
            _save_index()

        total = _faiss_index.ntotal
        logger.info(f"向量索引构建完成，共 {total} 条 (type={_index_type})")
        return {"total": total, "new": len(new_ids), "index_type": _index_type}


def semantic_search(query: str, n_results: int = 50, filter_analyzed: bool = False,
                    genre: Optional[str] = None, min_words: int = 0) -> List[Dict[str, Any]]:
    _load_index()
    np = _get_numpy()

    with _lock:
        if _faiss_index.ntotal == 0:
            return []

        import faiss
        if isinstance(_faiss_index, faiss.IndexIVFFlat):
            _faiss_index.nprobe = IVF_NPROBE

        query_embedding = get_embedding(query)
        query_vector = np.array([query_embedding], dtype=np.float32)

        k = min(n_results * 3, _faiss_index.ntotal)
        distances, indices = _faiss_index.search(query_vector, k)

        uuid_set = set(_id_map)
        output = []
        for i, faiss_id in enumerate(indices[0]):
            if faiss_id < 0:
                continue

            ref_id = None
            if _faiss_id_reverse is not None:
                ref_id = _faiss_id_reverse.get(int(faiss_id))
            if ref_id is None:
                for uid, fid in _faiss_id_map.items():
                    if fid == faiss_id:
                        ref_id = uid
                        break

            if ref_id is None or ref_id not in uuid_set:
                continue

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
    np = _get_numpy()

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

    with _lock:
        if ref_id in _faiss_id_map:
            old_fid = _faiss_id_map[ref_id]
            _faiss_index.remove_ids(np.array([old_fid], dtype=np.int64))
            if ref_id in _id_map:
                _id_map.remove(ref_id)
            del _faiss_id_map[ref_id]

        embedding = get_embedding(doc)
        vector = np.array([embedding], dtype=np.float32)
        fid = _alloc_faiss_id()
        _faiss_index.add_with_ids(vector, np.array([fid], dtype=np.int64))
        _id_map.append(ref_id)
        _faiss_id_map[ref_id] = fid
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
    with _lock:
        if ref_id in _metadata:
            _metadata[ref_id]["analysis_status"] = status
            _save_index()


def _safe_index_dir() -> str:
    try:
        rel = VECTOR_DIR.relative_to(PROJECT_ROOT)
        return str(rel)
    except ValueError:
        return "data/vector_index"


def get_index_stats() -> Dict:
    load_error = ""
    try:
        _load_index()
    except ImportError as exc:
        load_error = _safe_error_summary(exc)
    except Exception as exc:
        load_error = _safe_error_summary(exc)

    cuda_available = False
    model_type = "unknown"
    try:
        import torch
        cuda_available = torch.cuda.is_available()
    except ImportError:
        pass
    if _bge_model is not None:
        model_type = _bge_model.get("type", "unknown")
    gpu_name = None
    if cuda_available:
        try:
            import torch
            gpu_name = torch.cuda.get_device_name(0)
        except Exception as e:
            logger.warning(f"操作失败: {e}")
    return {
        "total_vectors": _faiss_index.ntotal if _faiss_index else 0,
        "index_type": _index_type,
        "index_dir": _safe_index_dir(),
        "embedding_model": BGE_MODEL_NAME,
        "model_backend": model_type,
        "device": "cuda" if cuda_available else "cpu",
        "gpu_name": gpu_name,
        "runtime": get_semantic_runtime_status(check_model=False),
        "index_load_error": load_error,
    }


def get_vector_diagnostics(check_model: bool = False) -> Dict[str, Any]:
    stats = get_index_stats()
    runtime = get_semantic_runtime_status(check_model=check_model)
    stats["runtime"] = runtime
    stats["semantic_search_ready"] = (
        stats.get("total_vectors", 0) > 0 and runtime.get("semantic_search_ready") is True
    )
    if stats["semantic_search_ready"]:
        stats["degraded_to_keyword"] = False
        stats["degrade_reason"] = ""
    else:
        stats["degraded_to_keyword"] = True
        stats["degrade_reason"] = stats.get("index_load_error") or runtime.get("error") or (
            "vector index is empty" if stats.get("total_vectors", 0) <= 0 else "embedding model has not been runtime-checked"
        )
    return stats


def generate_fix_suggestions(diagnostics: Dict[str, Any]) -> list[Dict[str, Any]]:
    suggestions: list[Dict[str, Any]] = []

    deps = diagnostics.get("dependencies") or diagnostics.get("runtime", {}).get("dependencies") or []
    missing_required = [d for d in deps if d.get("required") and not d.get("available")]
    missing_optional = [d for d in deps if not d.get("required") and not d.get("available")]

    if missing_required:
        names = ", ".join(d["package"] for d in missing_required)
        suggestions.append({
            "severity": "critical",
            "category": "dependency",
            "title": "缺少必要依赖",
            "detail": f"以下必需包未安装: {names}",
            "fix": f"运行 pip install {' '.join(d['package'] for d in missing_required)}",
        })

    if missing_optional:
        names = ", ".join(d["package"] for d in missing_optional)
        suggestions.append({
            "severity": "warning",
            "category": "dependency",
            "title": "可选依赖缺失（降级运行时）",
            "detail": f"以下可选包未安装: {names}",
            "fix": f"运行 pip install {' '.join(d['package'] for d in missing_optional)} 以获得完整功能",
        })

    total_vectors = diagnostics.get("total_vectors", 0)
    if total_vectors <= 0:
        suggestions.append({
            "severity": "warning",
            "category": "index",
            "title": "向量索引为空",
            "detail": "尚未构建任何参考小说的向量索引，语义检索不可用",
            "fix": "在参考数据库页面点击「构建向量索引」按钮",
        })

    if not diagnostics.get("semantic_search_ready"):
        suggestions.append({
            "severity": "info",
            "category": "runtime",
            "title": "语义检索已降级为关键词搜索",
            "detail": diagnostics.get("degrade_reason", "模型未加载"),
            "fix": "确认所有依赖已安装后，点击「运行时诊断」按钮检查模型加载状态",
        })

    runtime = diagnostics.get("runtime", {})
    if runtime.get("error_type") and runtime.get("operator_action"):
        suggestions.append({
            "severity": "error",
            "category": "model",
            "title": f"模型加载失败: {runtime['error_type']}",
            "detail": runtime.get("error", ""),
            "fix": runtime.get("operator_action", ""),
        })

    if diagnostics.get("device") == "cpu" and total_vectors > 5000:
        suggestions.append({
            "severity": "info",
            "category": "performance",
            "title": "建议使用 GPU 加速",
            "detail": f"当前使用 CPU，{total_vectors} 条向量的搜索可能较慢",
            "fix": "安装 CUDA 版 PyTorch 以启用 GPU 加速",
        })

    return suggestions


def get_comprehensive_diagnostics(check_model: bool = False) -> Dict[str, Any]:
    diagnostics = get_vector_diagnostics(check_model=check_model)
    deps = get_semantic_dependency_status()
    diagnostics["dependencies"] = deps
    diagnostics["fix_suggestions"] = generate_fix_suggestions(diagnostics)

    all_available = all(d.get("available") for d in deps if d.get("required"))
    index_ready = diagnostics.get("total_vectors", 0) > 0

    if all_available and index_ready and diagnostics.get("semantic_search_ready"):
        diagnostics["readiness"] = "ready"
    elif index_ready and not diagnostics.get("semantic_search_ready"):
        diagnostics["readiness"] = "degraded"
    elif not index_ready:
        diagnostics["readiness"] = "not_built"
    else:
        diagnostics["readiness"] = "unavailable"

    return diagnostics
