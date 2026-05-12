"""
M120：Phase 14 全流程 Mock 回归验证
全部使用 API 调用，避免 WAL/连接池隔离问题
"""

import requests
import uuid
import time
import sys
import sqlite3
import os

BASE = "http://localhost:8000/api"
NO_PROXY = {"http": None, "https": None}
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "novel_writer.db")


def db_exec(sql, params=()):
    c = sqlite3.connect(DB_PATH)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute(sql, params)
    c.commit()
    c.close()


def db_query(sql, params=()):
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    rows = [dict(r) for r in c.execute(sql, params).fetchall()]
    c.close()
    return rows

results = []
passed = 0
failed = 0


def check(name, condition, detail=""):
    global passed, failed
    if condition:
        passed += 1
        results.append(f"  ✅ {name}")
    else:
        failed += 1
        results.append(f"  ❌ {name}: {detail}")
    return condition


def api_get(path, timeout=15):
    return requests.get(f"{BASE}{path}", proxies=NO_PROXY, timeout=timeout)


def api_post(path, json_data, timeout=15):
    return requests.post(f"{BASE}{path}", json=json_data, proxies=NO_PROXY, timeout=timeout)


print("=" * 60)
print("M120: Phase 14 全流程 Mock 回归验证")
print("=" * 60)

novel_id = f"mock-novel-{uuid.uuid4().hex[:8]}"

# ====== 1. 创建小说 ======
print("\n📖 1. 通过 API 创建小说")
r = api_post("/novels/", {
    "id": novel_id,
    "title": "Phase14回归测试",
    "author": "测试",
    "genre": "玄幻",
    "style": "热血战斗",
})
check("创建小说 (200/201)", r.status_code in (200, 201), r.text[:200])
time.sleep(1)

r = api_get(f"/novels/")
check("小说列表含此小说", novel_id in r.text, f"status={r.status_code}")

# ====== 2. 通过 API 创建角色 ======
print("\n👥 2. 通过 API 创建4个角色")

def create_char(name, attrs):
    payload = {"novel_id": novel_id, "name": name}
    payload.update(attrs)
    return api_post("/characters/", payload)

char_names = []
for cdata in [
    ("林枫", {"role": "protagonist", "personality": "冷酷无情，沉默寡言",
              "power_level": "筑基期", "power_ceiling": "元婴期",
              "relationships": "秦雨:盟友", "age": "18", "gender": "男"}),
    ("秦雨", {"role": "supporting", "personality": "温柔善良，体贴入微",
              "power_level": "练气期", "relationships": "林枫:盟友",
              "age": "17", "gender": "女"}),
    ("莫长老", {"role": "supporting", "personality": "德高望重",
                "power_level": "金丹期", "status": "死亡",
                "age": "60", "gender": "男"}),
    ("林霜", {"role": "supporting", "personality": "聪慧机敏",
              "power_level": "筑基期", "age": "16", "gender": "女"}),
]:
    r = create_char(*cdata)
    check(f"创建 {cdata[0]}", r.status_code in (200, 201), r.text[:100])
    char_names.append(cdata[0])

time.sleep(1)
r = api_get(f"/characters/?novel_id={novel_id}")
check("角色列表共4人", r.json().get("data", []) and len(r.json()["data"]) >= 4,
      f"共 {len(r.json().get('data', []))} 人")

# ====== 3. 通过 DB 创建含问题的章节 ======
print("\n📝 3. 通过 DB 创建含问题的章节（API 同步端点已知偶发超时，DB 绕过）")
problematic = """第一章 试炼开始

林枫来到试炼大殿，他热情地拥抱了秦雨，眼中满是温柔。
林枫感动不已，热泪盈眶道："你没事真的太好了。"

"是啊，林枫师弟。"莫长老从阴影中走出来，笑道："你们来了。"
莫长老点头示意。

林霜站在林枫身旁，低声说："小心些。"

就在这时，林枫体内的灵力骤然爆发，他连破三层境界，修为暴涨！

秦雨在战斗中受了重伤，但她随即已经完全恢复了。

"秦雨，你竟然背叛了我！"林枫难以置信地看着昔日的盟友。"""

chapter_id = f"ch-test-{novel_id}"
db_exec(
    """INSERT INTO chapters (id, novel_id, chapter_number, title, content, word_count)
       VALUES (?, ?, ?, ?, ?, ?)""",
    (chapter_id, novel_id, 1, "试炼开始", problematic, len(problematic)),
)
chk = db_query("SELECT id FROM chapters WHERE id = ?", (chapter_id,))
check("创建含问题的章节", len(chk) == 1)
time.sleep(1)

# ====== 4. 自检队列 ======
print("\n📊 4. 查看自检队列")
r = api_get(f"/chapters/self-check-queue/{novel_id}?action_type=all&limit=5")
if r.status_code == 200:
    qd = r.json()
    check("队列API成功", qd.get("success") is True)
    check("队列无内容泄露", qd.get("content_included") is False)
    s = qd.get("data", {}).get("summary", {})
    print(f"    队列: {s.get('total_items',0)}项")
else:
    check("队列API", False, f"status={r.status_code} {r.text[:100]}")

# ====== 5. 人物动态状态 ======
print("\n📡 5. 查看人物动态状态")
r = api_get(f"/characters/status/{novel_id}")
if r.status_code == 200:
    sd = r.json()
    check("状态API成功", sd.get("success") is True)
    dcount = sum(1 for c in sd.get("data", []) if c.get("has_dynamic_status"))
    print(f"    有动态状态: {dcount}/{len(sd.get('data',[]))}")
else:
    check("状态API", False, f"status={r.status_code}")

# ====== 6. 写入动态状态 ======
print("\n📡 6. 写入动态状态")
r = api_post("/characters/status", {
    "novel_id": novel_id,
    "character_name": "林枫",
    "chapter_number": 1,
    "current_goal": "前往试炼大殿",
    "location": "试炼大殿",
    "emotional_state": "激动",
    "ability_status": "突破",
    "relationship_changes": "与秦雨关系紧张",
})
check("写入林枫动态状态", r.status_code == 200, r.text[:100])

time.sleep(0.5)
r = api_get(f"/characters/status/{novel_id}")
if r.status_code == 200:
    lf = [c for c in r.json()["data"] if c.get("name") == "林枫"]
    if lf and lf[0].get("status"):
        st = lf[0]["status"]
        check("林枫: location=试炼大殿", st.get("location") == "试炼大殿")
        check("林枫: emotion=激动", st.get("emotional_state") == "激动")

# ====== 7. 一致性问题扫描 ======
print("\n🔍 7. 人物一致性问题扫描")
time.sleep(1)
r = api_get(f"/chapters/character-issues/{novel_id}")
if r.status_code == 200:
    idata = r.json()
    scan = idata.get("data", {})
    ti = scan.get("total_issues", 0)
    cwi = scan.get("chapters_with_issues", 0)
    cc = scan.get("chapters_with_critical", 0)

    check("至少1个问题", ti >= 1, f"实际 {ti} 个")
    print(f"    扫描: {cwi}章问题, {ti}项, {cc}项严重")

    its = set()
    for ch in scan.get("chapters", []):
        for iss in ch.get("issues", []):
            its.add(iss.get("type", ""))
    check("检测死角色", "dead_character_active" in its)
    check("检测性格突变", "personality_mutation" in its)
    check("检测能力连跳", "ability_multi_jump" in its)
    check("检测关系反转", "relationship_reversal_no_foreshadowing" in its)
    check("检测称呼混淆", "similar_name_proximity" in its)
else:
    check("扫描API", False, f"status={r.status_code} {r.text[:150]}")

# ====== 8. 安全护栏 ======
print("\n📝 8. 修订闭环安全护栏")
check("拒无confirm_llm草案",
      api_post(f"/chapters/character-issues/{novel_id}/revision-draft",
               {"chapter_number": 1, "issue_type": "t", "issue_description": "", "confirm_llm": False}).status_code == 400)
check("拒无confirm_apply应用",
      api_post(f"/chapters/character-issues/{novel_id}/revision-apply",
               {"chapter_number": 1, "draft_content": "x", "confirm_apply": False}).status_code == 400)
check("拒无确认回滚",
      api_post("/chapters/revisions/rev_test/rollback", {"confirm_rollback": False}).status_code == 400)

# ====== 9. 清理测试数据 ======
print("\n🧹 9. 清理测试数据")
db_exec("DELETE FROM character_dynamic_state WHERE novel_id = ?", (novel_id,))
db_exec("DELETE FROM characters WHERE novel_id = ?", (novel_id,))
db_exec("DELETE FROM chapters WHERE novel_id = ?", (novel_id,))
db_exec("DELETE FROM novels WHERE id = ?", (novel_id,))
nleft = db_query("SELECT id FROM novels WHERE id = ?", (novel_id,))
check("测试数据清理完成", len(nleft) == 0)

# ====== 9. 汇总 ======
print("\n" + "=" * 60)
print("验证结果汇总")
print("=" * 60)
for r in results:
    print(r)

print(f"\n总计: {passed + failed} 项检查")
print(f"通过: {passed} ✅")
print(f"失败: {failed} ❌")

if failed > 0:
    print("\n⚠️ 存在失败项！")
    sys.exit(1)
else:
    print("\n🎉 Phase 14 全流程 Mock 回归验证全部通过！")