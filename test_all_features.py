import requests
import json
import time
import sys

BASE_URL = "http://localhost:8000"
results = {"pass": [], "fail": []}

def test(name, func):
    try:
        ok, detail = func()
        if ok:
            results["pass"].append(name)
            print(f"  ✅ {name}")
        else:
            results["fail"].append(f"{name}: {detail}")
            print(f"  ❌ {name}: {detail}")
    except Exception as e:
        results["fail"].append(f"{name}: {str(e)[:100]}")
        print(f"  ❌ {name}: {str(e)[:100]}")

def api(method, path, **kwargs):
    url = f"{BASE_URL}{path}"
    try:
        if method == "GET":
            r = requests.get(url, params=kwargs.get("params"), timeout=10)
        elif method == "POST":
            r = requests.post(url, json=kwargs.get("json"), files=kwargs.get("files"), timeout=kwargs.get("timeout", 10))
        elif method == "DELETE":
            r = requests.delete(url, timeout=10)
        elif method == "PUT":
            r = requests.put(url, json=kwargs.get("json"), timeout=10)
        return r
    except requests.exceptions.Timeout:
        return None
    except Exception as e:
        return None

# ============================================================
# 1. 仪表盘
# ============================================================
print("\n" + "="*60)
print("1. 仪表盘（Dashboard）")
print("="*60)

def test_dashboard_novels():
    r = api("GET", "/api/novels/")
    if r and r.status_code == 200:
        data = r.json()
        novels = data if isinstance(data, list) else data.get("data", [])
        return True, f"{len(novels)}部小说"
    return False, f"status={r.status_code if r else 'timeout'}"

test("获取小说列表", test_dashboard_novels)

def test_dashboard_create_novel():
    r = api("POST", "/api/novels/", json={
        "title": "全流程测试小说",
        "genre": "玄幻",
        "description": "全流程自检专用",
        "target_chapters": 5,
        "chapter_length": 2000
    })
    if r and r.status_code == 200:
        data = r.json()
        nid = data.get("novel_id") or data.get("id")
        if nid:
            test_dashboard_create_novel.novel_id = nid
            return True, f"ID={nid[:8]}..."
        return False, "no id"
    return False, f"status={r.status_code if r else 'timeout'}"

test("创建小说", test_dashboard_create_novel)
novel_id = getattr(test_dashboard_create_novel, 'novel_id', None)

# ============================================================
# 2. 小说管理
# ============================================================
print("\n" + "="*60)
print("2. 小说管理（Novels）")
print("="*60)

def test_novel_get():
    if not novel_id: return False, "no novel_id"
    r = api("GET", f"/api/novels/{novel_id}")
    if r and r.status_code == 200:
        data = r.json()
        title = data.get("title", "") if isinstance(data, dict) else ""
        return True, f"title={title}"
    return False, f"status={r.status_code if r else 'timeout'}"

test("查看小说详情", test_novel_get)

# ============================================================
# 3. 角色管理
# ============================================================
print("\n" + "="*60)
print("3. 角色管理（Characters）")
print("="*60)

def test_char_create():
    if not novel_id: return False, "no novel_id"
    r = api("POST", "/api/characters/", json={
        "name": "李明", "description": "测试角色", "novel_id": novel_id
    })
    if r and r.status_code in [200, 201]:
        return True, "created"
    return False, f"status={r.status_code if r else 'timeout'}"

test("创建角色", test_char_create)

def test_char_list():
    if not novel_id: return False, "no novel_id"
    r = api("GET", "/api/characters/", params={"novel_id": novel_id})
    if r and r.status_code == 200:
        data = r.json()
        chars = data if isinstance(data, list) else data.get("data", [])
        return True, f"{len(chars)}个角色"
    return False, f"status={r.status_code if r else 'timeout'}"

test("获取角色列表", test_char_list)

def test_char_relationships():
    if not novel_id: return False, "no novel_id"
    r = api("GET", f"/api/characters/relationships/{novel_id}")
    if r and r.status_code == 200:
        return True, "ok"
    return False, f"status={r.status_code if r else 'timeout'}"

test("获取角色关系", test_char_relationships)

# ============================================================
# 4. 参考数据库
# ============================================================
print("\n" + "="*60)
print("4. 参考数据库（References）")
print("="*60)

def test_ref_list():
    r = api("GET", "/api/references/")
    if r and r.status_code == 200:
        data = r.json()
        refs = data if isinstance(data, list) else data.get("data", [])
        return True, f"{len(refs)}条"
    return False, f"status={r.status_code if r else 'timeout'}"

test("获取参考列表", test_ref_list)

def test_ref_stats():
    r = api("GET", "/api/references/stats")
    if r and r.status_code == 200:
        return True, "ok"
    return False, f"status={r.status_code if r else 'timeout'}"

test("获取参考统计", test_ref_stats)

def test_ref_add():
    r = api("POST", "/api/references/add-reference", json={
        "title": "测试参考小说", "author": "测试作者",
        "plot_types": "都市", "summary": "测试摘要"
    })
    if r and r.status_code == 200:
        data = r.json()
        rid = data.get("reference_id") or data.get("id")
        if rid:
            test_ref_add.ref_id = rid
            return True, f"ID={rid[:8]}..."
        return True, "created"
    return False, f"status={r.status_code if r else 'timeout'}"

test("添加参考作品", test_ref_add)

def test_ref_popular():
    r = api("GET", "/api/references/popular")
    if r and r.status_code == 200:
        return True, "ok"
    return False, f"status={r.status_code if r else 'timeout'}, body={r.text[:100] if r else 'N/A'}"

test("获取热门参考", test_ref_popular)

def test_ref_by_type():
    r = api("GET", "/api/references/by-type/都市")
    if r and r.status_code == 200:
        return True, "ok"
    return False, f"status={r.status_code if r else 'timeout'}"

test("按类型查询参考", test_ref_by_type)

def test_ref_get_detail():
    rid = getattr(test_ref_add, 'ref_id', None)
    if not rid: return False, "no ref_id"
    r = api("GET", f"/api/references/{rid}")
    if r and r.status_code == 200:
        return True, "ok"
    return False, f"status={r.status_code if r else 'timeout'}"

test("获取参考详情", test_ref_get_detail)

def test_ref_search():
    r = api("POST", "/api/references/smart-search", json={"query": "都市"})
    if r and r.status_code == 200:
        return True, "ok"
    return False, f"status={r.status_code if r else 'timeout'}"

test("智能搜索参考", test_ref_search)

def test_ref_increment_view():
    rid = getattr(test_ref_add, 'ref_id', None)
    if not rid: return False, "no ref_id"
    r = api("PUT", f"/api/references/increment-view/{rid}")
    if r and r.status_code == 200:
        return True, "ok"
    return False, f"status={r.status_code if r else 'timeout'}"

test("增加浏览计数", test_ref_increment_view)

def test_ref_deep_analyze():
    rid = getattr(test_ref_add, 'ref_id', None)
    if not rid: return False, "no ref_id"
    try:
        import requests as req
        r = req.post(f"{BASE_URL}/api/references/deep-analyze/{rid}", timeout=15)
        if r.status_code in [200, 400]:
            if r.status_code == 400:
                data = r.json()
                if "无全文内容" in data.get("detail", ""):
                    return True, "正确返回：无全文内容无法分析"
            return True, "ok"
        return False, f"status={r.status_code}"
    except Exception as e:
        return False, f"{type(e).__name__}: {str(e)[:80]}"

test("深挖分析参考作品", test_ref_deep_analyze)

# ============================================================
# 5. 章节管理
# ============================================================
print("\n" + "="*60)
print("5. 章节管理（Chapters）")
print("="*60)

def test_chapter_create_outline():
    if not novel_id: return False, "no novel_id"
    r = api("POST", "/api/chapters/", json={
        "novel_id": novel_id, "chapter_number": 1,
        "title": "测试大纲章", "outline": "测试大纲内容"
    })
    if r and r.status_code == 200:
        return True, r.json().get("message", "ok")
    return False, f"status={r.status_code if r else 'timeout'}"

test("创建章节大纲", test_chapter_create_outline)

def test_chapter_create_content():
    if not novel_id: return False, "no novel_id"
    r = api("POST", "/api/chapters/", json={
        "novel_id": novel_id, "chapter_number": 99,
        "title": "测试正文章", "content": "这是测试正文内容，用于验证章节创建功能。"
    })
    if r and r.status_code == 200:
        return True, r.json().get("message", "ok")
    return False, f"status={r.status_code if r else 'timeout'}"

test("创建章节正文", test_chapter_create_content)

def test_chapter_list():
    if not novel_id: return False, "no novel_id"
    r = api("GET", "/api/chapters/", params={"novel_id": novel_id})
    if r and r.status_code == 200:
        data = r.json()
        chs = data.get("data", []) if isinstance(data, dict) else data
        return True, f"{len(chs)}个章节"
    return False, f"status={r.status_code if r else 'timeout'}"

test("获取章节列表", test_chapter_list)

def test_chapter_self_check():
    if not novel_id: return False, "no novel_id"
    r = api("GET", f"/api/chapters/self-check/{novel_id}/1")
    if r and r.status_code == 200:
        return True, "ok"
    return False, f"status={r.status_code if r else 'timeout'}"

test("获取章节自检结果", test_chapter_self_check)

def test_chapter_all_self_checks():
    if not novel_id: return False, "no novel_id"
    r = api("GET", f"/api/chapters/self-checks/{novel_id}")
    if r and r.status_code == 200:
        return True, "ok"
    return False, f"status={r.status_code if r else 'timeout'}"

test("获取所有自检结果", test_chapter_all_self_checks)

def test_chapter_delete():
    r = api("GET", "/api/chapters/", params={"novel_id": novel_id})
    if r and r.status_code == 200:
        data = r.json()
        chs = data.get("data", []) if isinstance(data, dict) else data
        for ch in chs:
            if ch.get("chapter_number") == 99:
                cid = ch.get("id")
                dr = api("DELETE", f"/api/chapters/{cid}")
                if dr and dr.status_code == 200:
                    return True, "deleted"
                return False, f"delete status={dr.status_code if dr else 'timeout'}"
        return True, "no test chapter to delete"
    return False, "cannot list chapters"

test("删除章节", test_chapter_delete)

# ============================================================
# 6. 一键生成
# ============================================================
print("\n" + "="*60)
print("6. 一键生成（Generator）")
print("="*60)

def test_generator_presets():
    r = api("GET", "/api/generator/presets")
    if r and r.status_code == 200:
        data = r.json()
        presets = data.get("data", {})
        return True, f"{len(presets)}个预设"
    return False, f"status={r.status_code if r else 'timeout'}"

test("获取生成预设", test_generator_presets)

def test_generator_tasks():
    r = api("GET", "/api/generator/tasks")
    if r and r.status_code == 200:
        return True, "ok"
    return False, f"status={r.status_code if r else 'timeout'}"

test("获取生成任务列表", test_generator_tasks)

# ============================================================
# 7. API配置
# ============================================================
print("\n" + "="*60)
print("7. API配置（Config）")
print("="*60)

def test_config_get():
    r = api("GET", "/api/config/")
    if r and r.status_code == 200:
        return True, "ok"
    return False, f"status={r.status_code if r else 'timeout'}"

test("获取API配置", test_config_get)

def test_config_save():
    r = api("POST", "/api/config/", json={
        "provider": "minimax", "api_key": "test-key",
        "model": "MiniMax-M2.7", "base_url": "https://api.minimaxi.com/v1"
    })
    if r and r.status_code == 200:
        return True, "ok"
    return False, f"status={r.status_code if r else 'timeout'}"

test("保存API配置", test_config_save)

# ============================================================
# 8. 自定义API
# ============================================================
print("\n" + "="*60)
print("8. 自定义API配置（CustomAPI）")
print("="*60)

def test_custom_api_providers():
    r = api("GET", "/api/custom-api/providers")
    if r and r.status_code == 200:
        data = r.json()
        providers = data.get("data", [])
        return True, f"{len(providers)}个提供商"
    return False, f"status={r.status_code if r else 'timeout'}"

test("获取提供商列表", test_custom_api_providers)

# ============================================================
# 9. 数据库管理
# ============================================================
print("\n" + "="*60)
print("9. 数据库管理（Database）")
print("="*60)

def test_db_info():
    r = api("GET", "/api/database/info")
    if r and r.status_code == 200:
        data = r.json()
        return True, f"tables={data.get('table_count', '?')}"
    return False, f"status={r.status_code if r else 'timeout'}"

test("获取数据库信息", test_db_info)

def test_db_backup():
    r = api("POST", "/api/database/backup")
    if r and r.status_code == 200:
        return True, "ok"
    return False, f"status={r.status_code if r else 'timeout'}"

test("创建数据库备份", test_db_backup)

def test_db_list_backups():
    r = api("GET", "/api/database/backups")
    if r and r.status_code == 200:
        data = r.json()
        backups = data if isinstance(data, list) else data.get("data", [])
        return True, f"{len(backups)}个备份"
    return False, f"status={r.status_code if r else 'timeout'}"

test("列出备份", test_db_list_backups)

def test_db_auto_backup_settings():
    r = api("GET", "/api/database/auto-backup/settings")
    if r and r.status_code == 200:
        return True, "ok"
    return False, f"status={r.status_code if r else 'timeout'}"

test("获取自动备份设置", test_db_auto_backup_settings)

# ============================================================
# 10. 示例数据
# ============================================================
print("\n" + "="*60)
print("10. 示例数据（Examples）")
print("="*60)

def test_examples_preview():
    r = api("GET", "/api/examples/preview")
    if r and r.status_code == 200:
        return True, "ok"
    return False, f"status={r.status_code if r else 'timeout'}"

test("预览示例数据", test_examples_preview)

# ============================================================
# 汇总
# ============================================================
print("\n" + "="*60)
print("测试汇总")
print("="*60)
print(f"  ✅ 通过: {len(results['pass'])}项")
print(f"  ❌ 失败: {len(results['fail'])}项")

if results["fail"]:
    print("\n失败详情:")
    for f in results["fail"]:
        print(f"  - {f}")
else:
    print("\n🎉 所有功能交互测试全部通过！")
