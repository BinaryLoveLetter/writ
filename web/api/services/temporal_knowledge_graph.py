"""
时序知识图谱 (Temporal Knowledge Graph) + 时序冲突分析器 (Temporal Conflict Analyzer)
借鉴 DOME (NAACL 2025) 的 TKG + TCA 机制

核心升级：
1. 从4种边类型扩展到16种边类型（时间/因果/叙事/角色四维度）
2. 时序冲突分析器：检测时间环、因果矛盾、角色状态矛盾、知识边界违反
3. 语义过滤检索：基于时序关系检索相关事件
4. 图谱可视化数据输出
"""

import asyncio
import json
import logging
from typing import Optional, Dict, List, Set, Tuple
from collections import defaultdict, deque

from web.database import fetch_one, fetch_all, execute_query

logger = logging.getLogger(__name__)

TEMPORAL_EDGES = {
    "BEFORE": {"label": "A在B之前发生", "category": "temporal", "inverse": "AFTER"},
    "AFTER": {"label": "A在B之后发生", "category": "temporal", "inverse": "BEFORE"},
    "DURING": {"label": "A在B期间发生", "category": "temporal", "inverse": "DURING"},
    "SIMULTANEOUS": {"label": "A与B同时发生", "category": "temporal", "inverse": "SIMULTANEOUS"},

    "CAUSES": {"label": "A导致B发生", "category": "causal", "inverse": "CAUSED_BY"},
    "ENABLES": {"label": "A使B成为可能", "category": "causal", "inverse": "ENABLED_BY"},
    "PREVENTS": {"label": "A阻止B发生", "category": "causal", "inverse": "PREVENTED_BY"},
    "TRIGGERS": {"label": "A触发B（条件因果）", "category": "causal", "inverse": "TRIGGERED_BY"},

    "FORESHADOWS": {"label": "A伏笔B", "category": "narrative", "inverse": "FORESHADOWED_BY"},
    "RESOLVES": {"label": "A回收伏笔B", "category": "narrative", "inverse": "RESOLVED_BY"},
    "CONTRASTS": {"label": "A与B形成对比", "category": "narrative", "inverse": "CONTRASTS"},
    "PARALLELS": {"label": "A与B平行/呼应", "category": "narrative", "inverse": "PARALLELS"},

    "INVOLVES": {"label": "事件A涉及角色B", "category": "character", "inverse": "INVOLVED_IN"},
    "AFFECTS": {"label": "事件A影响角色B的状态", "category": "character", "inverse": "AFFECTED_BY"},
    "MOTIVATES": {"label": "A是B的动机", "category": "character", "inverse": "MOTIVATED_BY"},
    "KNOWS": {"label": "角色A知道事件B", "category": "character", "inverse": "KNOWN_BY"},
}

VALID_EDGE_TYPES = set(TEMPORAL_EDGES.keys())
TEMPORAL_CATEGORY = {"BEFORE", "AFTER", "DURING", "SIMULTANEOUS"}
CAUSAL_CATEGORY = {"CAUSES", "ENABLES", "PREVENTS", "TRIGGERS"}
NARRATIVE_CATEGORY = {"FORESHADOWS", "RESOLVES", "CONTRASTS", "PARALLELS"}
CHARACTER_CATEGORY = {"INVOLVES", "AFFECTS", "MOTIVATES", "KNOWS"}

CONFLICT_SEVERITY_MAP = {
    "temporal_cycle": "critical",
    "causal_contradiction": "critical",
    "character_state_contradiction": "critical",
    "knowledge_boundary_violation": "warning",
    "orphan_foreshadowing": "warning",
    "unresolved_resolution": "warning",
    "duplicate_event": "info",
}


class TemporalKnowledgeGraph:
    """时序知识图谱 — 16种边类型"""

    def __init__(self, novel_id: str):
        self.novel_id = novel_id
        self._nodes: Dict[str, Dict] = {}
        self._edges: List[Dict] = []
        self._adjacency: Dict[str, List[Dict]] = defaultdict(list)
        self._reverse_adj: Dict[str, List[Dict]] = defaultdict(list)
        self._loaded = False

    def _ensure_loaded(self):
        if not self._loaded:
            self.load_from_db()

    def load_from_db(self):
        self._nodes.clear()
        self._edges.clear()
        self._adjacency.clear()
        self._reverse_adj.clear()

        rows = fetch_all(
            "SELECT * FROM temporal_kg WHERE novel_id = ? ORDER BY chapter_number",
            (self.novel_id,)
        )
        if not rows:
            self._loaded = True
            return

        for row in rows:
            edge = {
                "id": row.get("id", ""),
                "from_node": row.get("from_node", ""),
                "to_node": row.get("to_node", ""),
                "edge_type": row.get("edge_type", ""),
                "chapter": row.get("chapter_number", 0),
                "metadata": {},
            }
            meta_str = row.get("metadata", "")
            if meta_str:
                try:
                    edge["metadata"] = json.loads(meta_str)
                except (json.JSONDecodeError, TypeError):
                    edge["metadata"] = {}

            self._edges.append(edge)
            from_n = edge["from_node"]
            to_n = edge["to_node"]
            if from_n not in self._nodes:
                self._nodes[from_n] = {"name": from_n, "first_seen": edge["chapter"]}
            if to_n not in self._nodes:
                self._nodes[to_n] = {"name": to_n, "first_seen": edge["chapter"]}

            self._adjacency[from_n].append(edge)
            self._reverse_adj[to_n].append(edge)

        self._loaded = True
        logger.info(f"TKG加载完成: {len(self._nodes)}节点, {len(self._edges)}边")

    def add_edge(self, from_node: str, to_node: str, edge_type: str,
                 chapter: int, metadata: Dict = None) -> Optional[str]:
        if edge_type not in VALID_EDGE_TYPES:
            logger.warning(f"无效的边类型: {edge_type}")
            return None

        if not from_node or not to_node:
            return None

        for existing in self._adjacency.get(from_node, []):
            if (existing["from_node"] == from_node and
                    existing["to_node"] == to_node and
                    existing["edge_type"] == edge_type):
                return existing.get("id", "")

        import uuid
        edge_id = f"tkg_{self.novel_id[:8]}_{uuid.uuid4().hex[:8]}"

        edge = {
            "id": edge_id,
            "from_node": from_node,
            "to_node": to_node,
            "edge_type": edge_type,
            "chapter": chapter,
            "metadata": metadata or {},
        }

        self._edges.append(edge)
        if from_node not in self._nodes:
            self._nodes[from_node] = {"name": from_node, "first_seen": chapter}
        if to_node not in self._nodes:
            self._nodes[to_node] = {"name": to_node, "first_seen": chapter}

        self._adjacency[from_node].append(edge)
        self._reverse_adj[to_node].append(edge)

        try:
            meta_json = json.dumps(metadata or {}, ensure_ascii=False)
            execute_query(
                """INSERT INTO temporal_kg (id, novel_id, from_node, to_node, edge_type, chapter_number, metadata)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (edge_id, self.novel_id, from_node, to_node, edge_type, chapter, meta_json)
            )
        except Exception as e:
            logger.warning(f"TKG边写入数据库失败: {e}")

        return edge_id

    def add_edges_batch(self, edges: List[Dict], chapter: int) -> int:
        added = 0
        for edge_data in edges:
            from_n = edge_data.get("from_node", edge_data.get("from_event", ""))
            to_n = edge_data.get("to_node", edge_data.get("to_event", ""))
            edge_type = edge_data.get("edge_type", edge_data.get("relation_type", ""))
            metadata = edge_data.get("metadata", {})

            if not from_n or not to_n or not edge_type:
                continue

            if edge_type not in VALID_EDGE_TYPES:
                continue

            eid = self.add_edge(from_n, to_n, edge_type, chapter, metadata)
            if eid:
                added += 1

        return added

    def get_neighbors(self, node: str, direction: str = "outgoing") -> List[Dict]:
        if direction == "outgoing":
            return self._adjacency.get(node, [])
        elif direction == "incoming":
            return self._reverse_adj.get(node, [])
        else:
            return self._adjacency.get(node, []) + self._reverse_adj.get(node, [])

    def get_events_for_character(self, character_name: str) -> List[Dict]:
        involved = []
        for edge in self._edges:
            if edge["edge_type"] in CHARACTER_CATEGORY and edge["to_node"] == character_name:
                involved.append(edge)
            elif edge["from_node"] == character_name:
                involved.append(edge)
        return involved

    def get_causal_chain(self, event: str, max_depth: int = 5) -> List[Dict]:
        chain = []
        visited = set()
        queue = deque([(event, 0)])

        while queue:
            current, depth = queue.popleft()
            if depth >= max_depth or current in visited:
                continue
            visited.add(current)

            for edge in self._adjacency.get(current, []):
                if edge["edge_type"] in CAUSAL_CATEGORY:
                    chain.append(edge)
                    queue.append((edge["to_node"], depth + 1))

        return chain

    def get_foreshadow_chain(self, event: str) -> Dict:
        planted = []
        resolved = []

        for edge in self._reverse_adj.get(event, []):
            if edge["edge_type"] == "FORESHADOWS":
                planted.append(edge)

        for edge in self._adjacency.get(event, []):
            if edge["edge_type"] == "RESOLVES":
                resolved.append(edge)

        return {"event": event, "foreshadowed_by": planted, "resolves": resolved}

    def semantic_filter(self, query_event: str, edge_categories: List[str] = None,
                        max_results: int = 10) -> List[Dict]:
        self._ensure_loaded()

        results = []
        categories = set(edge_categories) if edge_categories else None

        for edge in self._edges:
            if categories and TEMPORAL_EDGES.get(edge["edge_type"], {}).get("category") not in categories:
                continue

            if edge["from_node"] == query_event or edge["to_node"] == query_event:
                results.append(edge)

            query_chars = set(query_event)
            from_chars = set(edge["from_node"])
            to_chars = set(edge["to_node"])
            overlap = len(query_chars & from_chars) + len(query_chars & to_chars)
            if overlap > len(query_chars) * 0.5 and overlap > 1:
                if edge not in results:
                    results.append(edge)

        results.sort(key=lambda e: abs(e.get("chapter", 0)))
        return results[:max_results]

    def get_statistics(self) -> Dict:
        self._ensure_loaded()

        category_counts = defaultdict(int)
        type_counts = defaultdict(int)
        for edge in self._edges:
            type_counts[edge["edge_type"]] += 1
            cat = TEMPORAL_EDGES.get(edge["edge_type"], {}).get("category", "unknown")
            category_counts[cat] += 1

        return {
            "total_nodes": len(self._nodes),
            "total_edges": len(self._edges),
            "category_distribution": dict(category_counts),
            "type_distribution": dict(type_counts),
        }

    def to_visualization_data(self) -> Dict:
        self._ensure_loaded()

        nodes = []
        for name, info in self._nodes.items():
            nodes.append({
                "id": name,
                "label": name,
                "first_seen": info.get("first_seen", 0),
            })

        edges = []
        for edge in self._edges:
            edges.append({
                "source": edge["from_node"],
                "target": edge["to_node"],
                "type": edge["edge_type"],
                "label": TEMPORAL_EDGES.get(edge["edge_type"], {}).get("label", ""),
                "chapter": edge["chapter"],
            })

        return {"nodes": nodes, "edges": edges}


class TemporalConflictAnalyzer:
    """时序冲突分析器 — 借鉴DOME的TCA"""

    def __init__(self, tkg: TemporalKnowledgeGraph, truth_files: Dict = None):
        self.tkg = tkg
        self.truth_files = truth_files or {}

    def analyze(self) -> List[Dict]:
        self.tkg._ensure_loaded()
        conflicts = []

        conflicts.extend(self._detect_temporal_cycles())
        conflicts.extend(self._detect_causal_contradictions())
        conflicts.extend(self._detect_character_state_contradictions())
        conflicts.extend(self._detect_knowledge_boundary_violations())
        conflicts.extend(self._detect_orphan_foreshadowing())
        conflicts.extend(self._detect_unresolved_resolutions())

        return conflicts

    def _detect_temporal_cycles(self) -> List[Dict]:
        conflicts = []
        temporal_edges = [e for e in self.tkg._edges if e["edge_type"] in TEMPORAL_CATEGORY]

        graph = defaultdict(set)
        for edge in temporal_edges:
            f = edge["from_node"]
            t = edge["to_node"]
            if edge["edge_type"] == "BEFORE":
                graph[f].add(t)
            elif edge["edge_type"] == "AFTER":
                graph[t].add(f)
            elif edge["edge_type"] == "SIMULTANEOUS":
                graph[f].add(t)
                graph[t].add(f)
            elif edge["edge_type"] == "DURING":
                graph[f].add(t)

        WHITE, GRAY, BLACK = 0, 1, 2
        color = defaultdict(int)
        parent = {}

        def dfs(node, path):
            color[node] = GRAY
            for neighbor in graph.get(node, set()):
                if color[neighbor] == GRAY:
                    cycle_start = neighbor
                    cycle = [neighbor, node]
                    current = node
                    while current != cycle_start and current in parent:
                        current = parent[current]
                        cycle.append(current)
                    cycle.reverse()
                    conflicts.append({
                        "type": "temporal_cycle",
                        "severity": CONFLICT_SEVERITY_MAP["temporal_cycle"],
                        "description": f"时间环检测：{' → '.join(cycle)} 形成循环",
                        "involved_events": cycle,
                        "suggestion": "检查这些事件的时间顺序是否一致，消除循环依赖",
                    })
                elif color[neighbor] == WHITE:
                    parent[neighbor] = node
                    dfs(neighbor, path + [neighbor])
            color[node] = BLACK

        for node in list(graph.keys()):
            if color[node] == WHITE:
                dfs(node, [node])

        return conflicts[:5]

    def _detect_causal_contradictions(self) -> List[Dict]:
        conflicts = []

        causal_pairs = defaultdict(list)
        for edge in self.tkg._edges:
            if edge["edge_type"] in CAUSAL_CATEGORY:
                pair_key = (edge["from_node"], edge["to_node"])
                causal_pairs[pair_key].append(edge)

        for (f, t), edges in causal_pairs.items():
            types = set(e["edge_type"] for e in edges)
            if "CAUSES" in types and "PREVENTS" in types:
                conflicts.append({
                    "type": "causal_contradiction",
                    "severity": CONFLICT_SEVERITY_MAP["causal_contradiction"],
                    "description": f"因果矛盾：{f}既导致又阻止{t}",
                    "involved_events": [f, t],
                    "suggestion": f"确认{f}对{t}的因果方向，消除矛盾",
                })
            if "ENABLES" in types and "PREVENTS" in types:
                conflicts.append({
                    "type": "causal_contradiction",
                    "severity": CONFLICT_SEVERITY_MAP["causal_contradiction"],
                    "description": f"因果矛盾：{f}既使{t}可能又阻止{t}",
                    "involved_events": [f, t],
                    "suggestion": f"确认{f}对{t}的因果方向，消除矛盾",
                })

        return conflicts[:5]

    def _detect_character_state_contradictions(self) -> List[Dict]:
        conflicts = []

        character_matrix = self.truth_files.get("character_matrix", {})
        characters = character_matrix.get("characters", [])

        dead_chars = {}
        for ch in characters:
            name = ch.get("name", "")
            status = ch.get("status", "")
            if status in ("死亡", "dead", "已死亡", "阵亡", "陨落"):
                dead_chars[name] = ch

        if not dead_chars:
            return conflicts

        for edge in self.tkg._edges:
            if edge["edge_type"] == "INVOLVES":
                char_name = edge["to_node"]
                if char_name in dead_chars:
                    event_ch = edge.get("chapter", 0)
                    char = dead_chars[char_name]
                    location_timeline = char.get("location_timeline", [])
                    death_ch = 0
                    for lt in location_timeline:
                        if "死" in lt.get("location", "") or "亡" in lt.get("location", ""):
                            death_ch = lt.get("chapter", 0)
                            break

                    if death_ch > 0 and event_ch > death_ch:
                        conflicts.append({
                            "type": "character_state_contradiction",
                            "severity": CONFLICT_SEVERITY_MAP["character_state_contradiction"],
                            "description": f"角色状态矛盾：{char_name}在第{death_ch}章已死亡，但第{event_ch}章仍INVOLVES事件「{edge['from_node']}」",
                            "involved_events": [edge["from_node"]],
                            "suggestion": f"确认{char_name}是否真的死亡，或移除后续事件中的{char_name}参与",
                        })

        return conflicts[:5]

    def _detect_knowledge_boundary_violations(self) -> List[Dict]:
        conflicts = []

        character_matrix = self.truth_files.get("character_matrix", {})
        characters = character_matrix.get("characters", [])

        char_knowledge = {}
        for ch in characters:
            name = ch.get("name", "")
            k_timeline = ch.get("knowledge_timeline", [])
            if name and k_timeline:
                known_events = []
                for kt in k_timeline:
                    known_events.append({
                        "chapter": kt.get("chapter", 0),
                        "learned": kt.get("learned", ""),
                    })
                char_knowledge[name] = known_events

        knows_edges = [e for e in self.tkg._edges if e["edge_type"] == "KNOWS"]

        for edge in knows_edges:
            char_name = edge["from_node"]
            event_name = edge["to_node"]
            knows_chapter = edge.get("chapter", 0)

            if char_name in char_knowledge:
                has_prior_knowledge = any(
                    kt["chapter"] <= knows_chapter and event_name[:4] in kt["learned"]
                    for kt in char_knowledge[char_name]
                )
                if not has_prior_knowledge:
                    inv_edges = [e for e in self.tkg._edges
                                 if e["edge_type"] == "INVOLVES" and e["to_node"] == char_name]
                    if inv_edges:
                        involved_events = {e["from_node"] for e in inv_edges}
                        if event_name not in involved_events:
                            conflicts.append({
                                "type": "knowledge_boundary_violation",
                                "severity": CONFLICT_SEVERITY_MAP["knowledge_boundary_violation"],
                                "description": f"知识边界违反：{char_name}在第{knows_chapter}章知道「{event_name}」，但无获取途径记录",
                                "involved_events": [event_name],
                                "suggestion": f"确认{char_name}是否通过合理途径获知「{event_name}」",
                            })

        return conflicts[:5]

    def _detect_orphan_foreshadowing(self) -> List[Dict]:
        conflicts = []

        foreshadow_edges = [e for e in self.tkg._edges if e["edge_type"] == "FORESHADOWS"]

        for fs_edge in foreshadow_edges:
            target = fs_edge["to_node"]
            has_resolution = any(
                e["edge_type"] == "RESOLVES" and e["to_node"] == target
                for e in self.tkg._edges
            )
            has_later_event = any(
                e["from_node"] == target and e["chapter"] > fs_edge["chapter"]
                for e in self.tkg._edges
            )

            if not has_resolution and not has_later_event:
                fs_ch = fs_edge.get("chapter", 0)
                max_ch = max((e.get("chapter", 0) for e in self.tkg._edges), default=0)
                age = max_ch - fs_ch
                if age > 15:
                    conflicts.append({
                        "type": "orphan_foreshadowing",
                        "severity": CONFLICT_SEVERITY_MAP["orphan_foreshadowing"],
                        "description": f"孤立伏笔：{fs_edge['from_node']}伏笔了{target}，但{age}章后仍未回收",
                        "involved_events": [fs_edge["from_node"], target],
                        "suggestion": f"考虑在第{max_ch + 5}章前回收伏笔「{target}」，或标记为放弃",
                    })

        return conflicts[:5]

    def _detect_unresolved_resolutions(self) -> List[Dict]:
        conflicts = []

        resolve_edges = [e for e in self.tkg._edges if e["edge_type"] == "RESOLVES"]

        for res_edge in resolve_edges:
            target = res_edge["to_node"]
            has_foreshadow = any(
                e["edge_type"] == "FORESHADOWS" and e["to_node"] == target
                for e in self.tkg._edges
            )
            if not has_foreshadow:
                conflicts.append({
                    "type": "unresolved_resolution",
                    "severity": CONFLICT_SEVERITY_MAP["unresolved_resolution"],
                    "description": f"无源回收：{res_edge['from_node']}回收了{target}，但没有对应的伏笔种植记录",
                    "involved_events": [res_edge["from_node"], target],
                    "suggestion": f"确认是否遗漏了「{target}」的伏笔种植，或移除此回收记录",
                })

        return conflicts[:3]

    def quick_check(self, new_edges: List[Dict]) -> List[Dict]:
        conflicts = []

        for edge in new_edges:
            f = edge.get("from_node", edge.get("from_event", ""))
            t = edge.get("to_node", edge.get("to_event", ""))
            etype = edge.get("edge_type", edge.get("relation_type", ""))

            if etype == "BEFORE":
                existing_after = [e for e in self.tkg._edges
                                  if e["from_node"] == t and e["to_node"] == f and e["edge_type"] == "BEFORE"]
                if existing_after:
                    conflicts.append({
                        "type": "temporal_cycle",
                        "severity": "critical",
                        "description": f"时间矛盾：已有{t}在{f}之前，新边声称{f}在{t}之前",
                        "involved_events": [f, t],
                        "suggestion": "检查事件时间顺序",
                    })

            if etype in ("CAUSES", "ENABLES"):
                existing_prevent = [e for e in self.tkg._edges
                                    if e["from_node"] == f and e["to_node"] == t and e["edge_type"] == "PREVENTS"]
                if existing_prevent:
                    conflicts.append({
                        "type": "causal_contradiction",
                        "severity": "critical",
                        "description": f"因果矛盾：已有{f}阻止{t}，新边声称{f}{etype}{t}",
                        "involved_events": [f, t],
                        "suggestion": "确认因果方向",
                    })

            if etype == "PREVENTS":
                existing_cause = [e for e in self.tkg._edges
                                  if e["from_node"] == f and e["to_node"] == t and e["edge_type"] in ("CAUSES", "ENABLES")]
                if existing_cause:
                    conflicts.append({
                        "type": "causal_contradiction",
                        "severity": "critical",
                        "description": f"因果矛盾：已有{f}导致/使能{t}，新边声称{f}阻止{t}",
                        "involved_events": [f, t],
                        "suggestion": "确认因果方向",
                    })

        return conflicts


async def extract_tkg_from_chapter(chapter_content: str, chapter_number: int,
                                    novel_id: str, llm_client=None) -> List[Dict]:
    """从章节内容中提取时序知识图谱的边"""
    preview = chapter_content[:2000] if len(chapter_content) > 2000 else chapter_content

    edge_types_desc = "\n".join([
        f"- {k}: {v['label']}" for k, v in TEMPORAL_EDGES.items()
    ])

    prompt = f"""分析以下章节内容，提取事件之间的时序、因果、叙事和角色关系。
对每对有关系的事件/角色，请提供：
1. from_node: 源事件/角色（简短描述，10字以内）
2. to_node: 目标事件/角色（简短描述，10字以内）
3. edge_type: 关系类型（从以下16种中选择最合适的）
4. metadata: 可选的额外信息（如时间跨度、因果强度等）

## 可用的边类型
{edge_types_desc}

## 章节内容（第{chapter_number}章）
{preview}

## 输出格式（JSON数组）
[
  {{
    "from_node": "事件A",
    "to_node": "事件B",
    "edge_type": "CAUSES",
    "metadata": {{}}
  }}
]

只返回JSON数组，不要其他内容。如果没有发现关系，返回空数组。"""

    if not llm_client:
        return []

    try:
        loop = asyncio.get_running_loop()
        result = await loop.run_in_executor(
            None, lambda: llm_client.generate_json(prompt, max_tokens=800, temperature=0.2)
        )
        if isinstance(result, dict):
            result = result.get("edges", result.get("relations", []))
        if not isinstance(result, list):
            return []

        valid_edges = []
        for item in result:
            if not isinstance(item, dict):
                continue
            from_n = item.get("from_node", "")
            to_n = item.get("to_node", "")
            etype = item.get("edge_type", "")
            if from_n and to_n and etype in VALID_EDGE_TYPES:
                valid_edges.append({
                    "from_node": from_n,
                    "to_node": to_n,
                    "edge_type": etype,
                    "metadata": item.get("metadata", {}),
                })

        return valid_edges
    except Exception as e:
        logger.warning(f"TKG提取失败（第{chapter_number}章）: {e}")
        return []


def ensure_tkg_table():
    """确保temporal_kg表存在"""
    try:
        execute_query("""
            CREATE TABLE IF NOT EXISTS temporal_kg (
                id TEXT PRIMARY KEY,
                novel_id TEXT NOT NULL,
                from_node TEXT NOT NULL,
                to_node TEXT NOT NULL,
                edge_type TEXT NOT NULL,
                chapter_number INTEGER DEFAULT 0,
                metadata TEXT DEFAULT '{}',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (novel_id) REFERENCES novels(id)
            )
        """)
        try:
            execute_query("CREATE INDEX IF NOT EXISTS idx_tkg_novel ON temporal_kg(novel_id)")
            execute_query("CREATE INDEX IF NOT EXISTS idx_tkg_from ON temporal_kg(from_node)")
            execute_query("CREATE INDEX IF NOT EXISTS idx_tkg_to ON temporal_kg(to_node)")
            execute_query("CREATE INDEX IF NOT EXISTS idx_tkg_type ON temporal_kg(edge_type)")
        except Exception as e:
            logger.warning(f"操作失败: {e}")
    except Exception as e:
        logger.warning(f"创建temporal_kg表失败: {e}")
