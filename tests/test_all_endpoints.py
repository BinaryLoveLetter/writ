"""
全量API端点可用性测试 v2
分两层：快速测试(非LLM) + 慢速测试(LLM相关)
"""
import requests
import json
import time
import sys
import uuid

BASE = "http://localhost:8001/api"
FAST_TIMEOUT = 15
SLOW_TIMEOUT = 180
DATA_TIMEOUT = 300

stats = {"pass": 0, "fail": 0, "skip": 0, "timeout": 0}
results = []
created_ids = {"novel": "", "character": "", "chapter": "", "ref": ""}

def test(name, method, path, data=None, timeout=FAST_TIMEOUT, expect_status=None, full_url=None):
    url = full_url or f"{BASE}{path}"
    try:
        kwargs = {"timeout": timeout}
        if method == "GET":
            r = requests.get(url, **kwargs)
        elif method == "POST":
            r = requests.post(url, json=data, **kwargs)
        elif method == "PUT":
            r = requests.put(url, json=data, **kwargs)
        elif method == "DELETE":
            r = requests.delete(url, **kwargs)
        else:
            return {}

        status = r.status_code
        body = {}
        try:
            body = r.json()
        except:
            body = {"raw": r.text[:200]}

        ok = True
        if expect_status:
            ok = status == expect_status
        elif status >= 500:
            ok = False

        if ok:
            stats["pass"] += 1
            results.append(("PASS", name, status, ""))
            print(f"  ✅ {name} [{status}]")
        else:
            stats["fail"] += 1
            detail = ""
            if isinstance(body, dict):
                detail = body.get("detail", str(body)[:80])
            results.append(("FAIL", name, status, detail))
            print(f"  ❌ {name} [{status}] {detail}")
        return body
    except requests.exceptions.Timeout:
        stats["timeout"] += 1
        results.append(("TIMEOUT", name, "T/O", ""))
        print(f"  ⏱️ {name} [TIMEOUT {timeout}s]")
        return {}
    except Exception as e:
        stats["fail"] += 1
        results.append(("FAIL", name, "ERR", str(e)[:60]))
        print(f"  ❌ {name} [ERR] {str(e)[:60]}")
        return {}

def section(title):
    print(f"\n--- {title} ---")


print("=" * 70)
print("🔍 天章云锦 — 全量API端点可用性测试 v2")
print("=" * 70)

# ============================================================
# 第一轮：快速测试（非LLM，无大数据操作）
# ============================================================
print("\n⚡ 第一轮：快速测试（非LLM端点）")

section("1. 基础/健康")
test("GET /health", "GET", "", full_url="http://localhost:8001/health")
test("GET /api", "GET", "")

section("2. 小说管理 - 创建&查询")
b = test("POST 创建小说", "POST", "/novels/", {
    "title": "全量测试", "author": "测试", "genre": "玄幻", "description": "测试"
})
created_ids["novel"] = (b.get("data") or {}).get("novel_id", "")
nid = created_ids["novel"]
test("GET 小说列表", "GET", "/novels/")
test("GET 小说统计", "GET", "/novels/stats/summary")
if nid:
    test("GET 小说详情", "GET", f"/novels/{nid}")
    test("PUT 更新小说", "PUT", f"/novels/{nid}", {"title": "全量测试-已更新"})
    test("GET 健康度", "GET", f"/novels/health/{nid}")
    test("GET 上下文预览", "GET", f"/novels/{nid}/context-preview")
test("GET 成本报告", "GET", "/novels/cost-report")

section("3. 角色管理")
b = test("POST 创建角色", "POST", "/characters/", {
    "novel_id": nid, "name": "测试角色", "role": "protagonist"
})
created_ids["character"] = (b.get("data") or {}).get("character_id", "")
cid = created_ids["character"]
test("GET 角色列表", "GET", f"/characters/?novel_id={nid}")
test("GET 角色模板", "GET", "/characters/templates/list")
test("GET 角色关系图", "GET", f"/characters/relationships/{nid}")
if cid:
    test("GET 角色详情", "GET", f"/characters/{cid}")
    test("PUT 更新角色", "PUT", f"/characters/{cid}", {"personality": "勇敢"})
test("POST 批量创建", "POST", "/characters/batch", {
    "novel_id": nid, "characters": [{"name": "批量1", "role": "supporting"}]
})

section("4. 章节管理")
b = test("POST 创建章节", "POST", "/chapters/", {
    "novel_id": nid, "chapter_number": 1, "title": "测试章",
    "content": "测试内容。" * 100
})
ch_data = b.get("data") or b
created_ids["chapter"] = ch_data.get("id", ch_data.get("chapter_id", ""))
chid = created_ids["chapter"]
test("GET 章节列表", "GET", f"/chapters/?novel_id={nid}")
if chid:
    test("GET 章节详情", "GET", f"/chapters/detail/{chid}")
    test("PUT 更新章节", "PUT", f"/chapters/detail/{chid}", {"content": "更新" * 50})
test("PUT 保存大纲", "PUT", f"/chapters/outlines/{nid}/1", {"title": "大纲1", "outline": "测试"})
test("GET 大纲列表", "GET", f"/chapters/outlines/{nid}")
test("POST 创建伏笔", "POST", "/chapters/foreshadows", {
    "novel_id": nid, "chapter_number": 1, "memory_key": "test_hook",
    "content": "测试伏笔", "importance": "medium"
}, timeout=SLOW_TIMEOUT)
test("GET 伏笔列表", "GET", f"/chapters/foreshadows/{nid}")
test("GET 紧急伏笔", "GET", f"/chapters/foreshadows-urgent/{nid}")
test("PUT 更新伏笔", "PUT", f"/chapters/foreshadows/{nid}/test_hook", {"status": "resolved"})
test("PUT 章节排序", "PUT", "/chapters/reorder", {"novel_id": nid, "chapter_ids": []})
test("GET 章节自检", "GET", f"/chapters/self-check/{nid}/1")
test("GET 自检历史", "GET", f"/chapters/self-checks/{nid}")
test("GET 章节导出", "GET", f"/chapters/export/{nid}")

section("5. AI检测与反检测(非LLM部分)")
if nid:
    test("GET 章节AI检测", "GET", f"/detection/chapter/{nid}/1", timeout=SLOW_TIMEOUT)
test("POST 文本AI检测", "POST", "/detection/detect", {
    "content": "测试文本。" * 20
}, timeout=SLOW_TIMEOUT)
test("GET 市场趋势", "GET", "/detection/market/trends", timeout=SLOW_TIMEOUT)
if nid:
    test("GET 小说市场分析", "GET", f"/detection/market/novel/{nid}", timeout=SLOW_TIMEOUT)

section("6. 参考数据库(查询类)")
test("GET 参考列表", "GET", "/references/")
test("GET 参考统计", "GET", "/references/stats")
test("GET 存储统计", "GET", "/references/storage-stats")
test("GET 监听文件夹", "GET", "/references/watch-folder-path")
test("GET 题材分类法", "GET", "/references/genre-taxonomy")
test("GET 向量索引状态", "GET", "/references/vector-index-stats")
test("GET 热门参考", "GET", "/references/popular")
test("GET 按类型筛选", "GET", "/references/by-type/玄幻")

b = test("POST 添加参考", "POST", "/references/add-reference", {
    "title": "API测试参考", "author": "测试", "plot_types": "玄幻"
})
created_ids["ref"] = (b.get("data") or {}).get("id", "")
rid = created_ids["ref"]
if rid:
    test("GET 参考详情", "GET", f"/references/{rid}")
    test("PUT 更新标签", "PUT", f"/references/{rid}/tags", {"tags": "测试"})
    test("PUT 增加浏览", "PUT", f"/references/increment-view/{rid}")
    test("GET 参考章节", "GET", f"/references/{rid}/chapters")
    test("GET 参考全文", "GET", f"/references/{rid}/full-text")
    test("GET 分析状态", "GET", f"/references/analysis-status/{rid}")

test("POST 智能搜索", "POST", "/references/smart-search", {"query": "玄幻", "limit": 5})

section("7. 预设/模板")
test("GET 所有预设", "GET", "/presets/all")
test("GET 题材预设", "GET", "/presets/genres")
test("GET 写作风格", "GET", "/presets/writing-styles")
test("GET 剧情结构", "GET", "/presets/plot-structures")
test("GET 节奏密度", "GET", "/presets/thrill-density")
test("GET 质量阈值", "GET", "/presets/quality-thresholds")
test("GET 世界观设定", "GET", "/presets/world-settings/玄幻")
test("GET 角色模板", "GET", "/presets/character-templates")
test("GET 导出格式", "GET", "/presets/export-formats")
test("GET 卷预设", "GET", "/presets/volume-presets")
test("GET 快速设置", "GET", "/presets/quick-setup/玄幻")

section("8. API配置")
test("GET API配置", "GET", "/config/")
test("POST 保存API配置", "POST", "/config/", {"provider": "test"})
test("GET 自定义API提供商", "GET", "/custom-api/providers")
test("POST 测试连接", "POST", "/custom-api/test-connection", {
    "provider": "openai", "api_key": "test", "base_url": "https://api.openai.com/v1"
})
test("POST 保存自定义API", "POST", "/custom-api/save-config", {
    "provider": "openai", "api_key": "test"
})

section("9. 数据库管理")
test("GET 数据库信息", "GET", "/database/info")
test("GET 备份列表", "GET", "/database/backups")
test("GET 自动备份设置", "GET", "/database/auto-backup/settings")
test("POST 更新备份设置", "POST", "/database/auto-backup/settings", {"enabled": True, "interval_hours": 24})
test("POST 导出数据库", "POST", "/database/export", timeout=DATA_TIMEOUT)

section("10. 示例数据")
test("GET 示例预览", "GET", "/examples/preview")

section("11. 生成器(查询类)")
test("GET 预设列表", "GET", "/generator/presets")
test("GET 任务列表", "GET", "/generator/tasks")
test("GET 检查点", "GET", "/generator/checkpoints")
test("GET 导演输入类型", "GET", "/generator/director/input-types")
test("GET 导演建议", "GET", "/generator/director/suggestions")

section("12. TKG知识图谱(查询类)")
if nid:
    test("GET TKG统计", "GET", f"/generator/tkg/statistics/{nid}")
    test("GET TKG冲突", "GET", f"/generator/tkg/conflicts/{nid}")
    test("GET TKG可视化", "GET", f"/generator/tkg/visualization/{nid}")
    test("GET TKG因果链", "GET", f"/generator/tkg/causal-chain/{nid}")
    test("GET TKG伏笔链", "GET", f"/generator/tkg/foreshadow-chain/{nid}")

section("13. 分支系统(查询类)")
if nid:
    test("GET 分支状态", "GET", f"/novels/{nid}/branch-status")

# ============================================================
# 第二轮：慢速测试（LLM调用 + 大数据操作）
# ============================================================
print(f"\n\n🐌 第二轮：慢速测试（LLM调用 & 大数据操作）")

section("14. AI生成服务(LLM)")
test("GET 题材列表", "GET", "/ai/genre-list")
test("GET 题材规则", "GET", "/ai/genre-rules/玄幻")
test("POST 生成章节", "POST", "/ai/generate-chapter", {
    "novel_id": nid, "chapter_title": "AI测试", "chapter_number": 2,
    "genre": "玄幻", "auto_save": True
}, timeout=DATA_TIMEOUT)
test("POST 续写建议", "POST", "/ai/suggest-continuation", {
    "content": "林逸站在山巅。" * 20, "genre": "玄幻"
}, timeout=SLOW_TIMEOUT)
test("POST 一致性检查", "POST", "/ai/check-consistency", {
    "chapter_content": "林逸使用混沌体质击败了赵天霸。" * 10, "character_info": "林逸(主角)"
}, timeout=SLOW_TIMEOUT)
test("POST AI总结", "POST", "/ai/summarize", {
    "text": "测试文本。" * 30, "summary_type": "plot"
}, timeout=SLOW_TIMEOUT)
test("POST AI自检", "POST", "/ai/self-check", {
    "content": "测试。" * 50, "chapter_num": 1, "genre": "玄幻"
}, timeout=SLOW_TIMEOUT)
test("POST 生成大纲", "POST", "/ai/generate-outline", {
    "genre": "玄幻", "title": "测试", "total_chapters": 3, "description": "测试"
}, timeout=SLOW_TIMEOUT)

section("15. 质量检测(LLM)")
if nid:
    test("POST AI痕迹检测", "POST", f"/novels/{nid}/anti-slop/1", timeout=SLOW_TIMEOUT)
    test("POST 规则审查", "POST", f"/novels/{nid}/rule-audit/1", timeout=SLOW_TIMEOUT)
    test("POST 读者模拟", "POST", f"/novels/{nid}/reader-simulation/1", timeout=SLOW_TIMEOUT)

section("16. AI检测(LLM)")
test("POST 反检测改写", "POST", "/detection/rewrite", {
    "content": "需要改写的文本。" * 20, "target_ai_prob": 0.3
}, timeout=DATA_TIMEOUT)
if nid:
    test("POST 章节反检测改写", "POST", f"/detection/chapter/{nid}/1/rewrite", timeout=DATA_TIMEOUT)

section("17. 参考数据库(大数据操作)")
test("POST 语义搜索", "POST", "/references/semantic-search", {"query": "热血", "top_k": 5}, timeout=SLOW_TIMEOUT)
test("GET 查重扫描", "GET", "/references/scan-duplicates", timeout=DATA_TIMEOUT)
test("POST 批量导入", "POST", "/references/batch-import", [
    {"title": "批量1", "author": "测试"}, {"title": "批量2", "author": "测试"}
], timeout=DATA_TIMEOUT)
test("POST 批量分类", "POST", "/references/batch-classify", timeout=DATA_TIMEOUT)
test("POST 存储迁移", "POST", "/references/migrate-to-files", timeout=DATA_TIMEOUT)
test("POST 存储策略", "POST", "/references/apply-storage-policy", {"policy": "compress"}, timeout=DATA_TIMEOUT)
test("POST 构建向量索引", "POST", "/references/build-vector-index", timeout=DATA_TIMEOUT)
test("POST 扫描监听文件夹", "POST", "/references/scan-watch-folder", timeout=DATA_TIMEOUT)
test("POST 链接导入", "POST", "/references/import-links", {
    "urls": ["https://example.com/test"], "auto_analyze": False
}, timeout=SLOW_TIMEOUT)
test("POST 目录导入", "POST", "/references/import-directory", {
    "directory": "C:\\nonexistent_test_path", "recursive": False
}, timeout=SLOW_TIMEOUT)

section("18. 生成器(LLM)")
test("POST 导演分类", "POST", "/generator/director/classify", {"input": "主角获得传承"}, timeout=SLOW_TIMEOUT)
test("POST 导演扩展", "POST", "/generator/director/expand", {
    "user_input": "主角在矿洞中获得上古传承", "input_type": "plot_point"
}, timeout=SLOW_TIMEOUT)
if nid:
    test("POST 生成Checklist", "POST", "/generator/checklist/generate", {
        "novel_id": nid, "chapter_number": 1
    }, timeout=SLOW_TIMEOUT)
    test("POST 检查Checklist", "POST", "/generator/checklist/check", {
        "novel_id": nid, "chapter_number": 1, "checklist": [{"item": "test", "passed": True}]
    }, timeout=SLOW_TIMEOUT)
    test("POST TKG提取", "POST", "/generator/tkg/extract", {
        "novel_id": nid, "chapter_number": 1
    }, timeout=SLOW_TIMEOUT)

section("19. AI续写/扩写(LLM)")
test("POST AI续写", "POST", "/chapters/ai-continue", {
    "novel_id": nid, "chapter_number": 1,
    "content": "林逸站在山巅。" * 10, "style": "热血爽文"
}, timeout=SLOW_TIMEOUT)
test("POST AI扩写", "POST", "/chapters/ai-expand", {
    "novel_id": nid, "chapter_number": 1,
    "content": "林逸拔出长剑。", "expand_type": "detail"
}, timeout=SLOW_TIMEOUT)

section("20. 分支系统(LLM)")
if nid:
    test("POST 生成分支选择", "POST", f"/novels/{nid}/generate-choices/1", timeout=SLOW_TIMEOUT)

section("21. 出版导出(LLM)")
if nid:
    test("POST 导出EPUB", "POST", f"/novels/{nid}/export-epub", timeout=SLOW_TIMEOUT)
    test("POST 导出PDF", "POST", f"/novels/{nid}/export-pdf", timeout=SLOW_TIMEOUT)
    test("POST 生成封面Prompt", "POST", f"/novels/{nid}/generate-cover-prompt", timeout=SLOW_TIMEOUT)
    test("POST 生成有声书脚本", "POST", f"/novels/{nid}/generate-audiobook-script", timeout=SLOW_TIMEOUT)

section("22. 数据库备份操作")
test("POST 触发备份", "POST", "/database/auto-backup/trigger", timeout=DATA_TIMEOUT)

# ===== 清理 =====
print(f"\n--- 清理测试数据 ---")
if rid:
    test("DELETE 删除参考", "DELETE", f"/references/{rid}")
if chid:
    test("DELETE 删除章节", "DELETE", f"/chapters/{chid}")
if nid:
    test("DELETE 删除小说", "DELETE", f"/novels/{nid}")

# ===== 汇总 =====
total = stats["pass"] + stats["fail"] + stats["skip"] + stats["timeout"]
print(f"\n{'='*70}")
print(f"📊 全量端点测试汇总")
print(f"{'='*70}")
print(f"  总计: {total} 个端点")
print(f"  ✅ 通过: {stats['pass']}")
print(f"  ❌ 失败: {stats['fail']}")
print(f"  ⏱️ 超时: {stats['timeout']}")
print(f"  ⏭️ 跳过: {stats['skip']}")
print(f"  通过率: {stats['pass']/total*100:.1f}%")

if stats["fail"] > 0 or stats["timeout"] > 0:
    print(f"\n❌ 失败/超时端点:")
    for status, name, code, detail in results:
        if status in ("FAIL", "TIMEOUT"):
            print(f"  [{status}][{code}] {name} {detail}")

print(f"\n🏁 测试完成")
