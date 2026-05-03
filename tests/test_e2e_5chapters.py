"""
5章小说端到端测试
测试流程：创建小说 → 创建角色 → 生成大纲 → 逐章生成 → 质量检测
"""
import requests
import json
import time
import sys

BASE_URL = "http://localhost:8001/api"
HEADERS = {"Content-Type": "application/json"}

TEST_NOVEL = {
    "title": "苍穹破晓",
    "author": "系统测试",
    "genre": "玄幻",
    "description": "少年林逸在废弃矿洞中意外获得上古传承，觉醒混沌体质。从此踏上逆天修炼之路，横扫同辈天骄，揭开万年前神魔大战的真相。热血与阴谋交织，命运与选择碰撞——苍穹之下，唯有破晓！",
    "target_chapters": 5,
    "chapter_length": 3000,
    "writing_style": "热血爽文",
    "world_setting": "天玄大陆，修炼者以灵气为根基，境界分为：淬体、灵泉、通脉、凝元、化神、渡劫、大乘。各大宗门林立，世家豪族争锋，上古遗迹散落各处。",
    "plot_structure": "三幕式",
    "thrill_density": "标准节奏",
    "quality_threshold": "标准模式"
}

TEST_CHARACTERS = [
    {"name": "林逸", "role": "protagonist", "personality": "沉稳内敛，外冷内热，重情重义", "background": "出身矿工家庭，意外获得混沌传承", "power_level": "灵泉境"},
    {"name": "苏瑶", "role": "supporting", "personality": "聪慧机敏，温柔坚韧", "background": "天灵宗宗主之女，天赋异禀", "power_level": "凝元境"},
    {"name": "赵天霸", "role": "antagonist", "personality": "狂妄自大，心狠手辣", "background": "赵家嫡子，仗势欺人", "power_level": "通脉境"},
]

CHAPTER_OUTLINES = [
    {"chapter_number": 1, "title": "矿洞奇遇", "outline": "林逸在废弃矿洞深处发现上古石碑，触碰后获得混沌传承，身体剧变。回到矿场遭遇赵天霸欺压，首次展现力量击退对手。", "word_count_target": 3000},
    {"chapter_number": 2, "title": "灵泉觉醒", "outline": "林逸在混沌传承指引下突破淬体境，达到灵泉境。赵家派人来报复，林逸凭借新境界和传承功法以一敌三，震惊全场。苏瑶路过目睹战斗。", "word_count_target": 3000},
    {"chapter_number": 3, "title": "天灵宗试炼", "outline": "天灵宗年度试炼开启，林逸参加选拔。试炼中遭遇重重困难，与苏瑶组队合作。赵天霸暗中使绊子，被林逸识破反将一军。", "word_count_target": 3000},
    {"chapter_number": 4, "title": "秘境危机", "outline": "试炼秘境中出现上古凶兽，众人陷入危机。林逸混沌体质再次觉醒，击退凶兽救下众人。赵天霸心生嫉妒，暗中联络家族长老。", "word_count_target": 3000},
    {"chapter_number": 5, "title": "破晓之战", "outline": "赵家长老出手镇压林逸，苏瑶挺身而出维护。林逸在绝境中突破通脉境，以天罡剑法击败长老。天灵宗宗主现身，揭示混沌传承的惊天秘密。", "word_count_target": 3000},
]


def api_call(method, endpoint, data=None, timeout=120):
    url = f"{BASE_URL}{endpoint}"
    try:
        if method == "GET":
            resp = requests.get(url, headers=HEADERS, timeout=timeout)
        elif method == "POST":
            resp = requests.post(url, headers=HEADERS, json=data, timeout=timeout)
        elif method == "PUT":
            resp = requests.put(url, headers=HEADERS, json=data, timeout=timeout)
        return resp.json(), resp.status_code
    except requests.exceptions.Timeout:
        return {"success": False, "error": "请求超时"}, 408
    except Exception as e:
        return {"success": False, "error": str(e)}, 500


def test_step(name, func):
    print(f"\n{'='*60}")
    print(f"📌 {name}")
    print(f"{'='*60}")
    try:
        result = func()
        if result:
            print(f"✅ {name} — 通过")
        else:
            print(f"❌ {name} — 失败")
        return result
    except Exception as e:
        print(f"❌ {name} — 异常: {e}")
        return False


def step1_create_novel():
    data, status = api_call("POST", "/novels/", TEST_NOVEL)
    if status == 200 and data.get("success"):
        novel_data = data["data"]
        novel_id = novel_data.get("novel_id") or novel_data.get("id")
        print(f"  小说ID: {novel_id}")
        print(f"  标题: {novel_data.get('title', TEST_NOVEL['title'])}")
        return novel_id
    print(f"  创建失败: {data}")
    return None


def step2_create_characters(novel_id):
    created = 0
    for char in TEST_CHARACTERS:
        char_data = {**char, "novel_id": novel_id}
        data, status = api_call("POST", "/characters/", char_data)
        if status in (200, 201) and data.get("success"):
            created += 1
            print(f"  ✅ 角色 {char['name']} 创建成功")
        else:
            print(f"  ❌ 角色 {char['name']} 创建失败: {data}")
    print(f"  创建角色: {created}/{len(TEST_CHARACTERS)}")
    return created == len(TEST_CHARACTERS)


def step3_save_outlines(novel_id):
    saved = 0
    for outline in CHAPTER_OUTLINES:
        data, status = api_call("PUT", f"/chapters/outlines/{novel_id}/{outline['chapter_number']}", {
            "title": outline["title"],
            "outline": outline["outline"],
        })
        if status == 200:
            saved += 1
            print(f"  ✅ 第{outline['chapter_number']}章大纲: {outline['title']}")
        else:
            print(f"  ❌ 第{outline['chapter_number']}章大纲保存失败: {data}")
    print(f"  保存大纲: {saved}/{len(CHAPTER_OUTLINES)}")
    return saved == len(CHAPTER_OUTLINES)


def step4_generate_chapters(novel_id):
    generated = 0
    total_words = 0
    chapter_contents = []

    for i, outline in enumerate(CHAPTER_OUTLINES):
        ch_num = outline["chapter_number"]
        ch_title = outline["title"]
        print(f"\n  🔄 生成第{ch_num}章: {ch_title}...")

        payload = {
            "novel_id": novel_id,
            "chapter_title": ch_title,
            "chapter_number": ch_num,
            "genre": "玄幻",
            "world_setting": TEST_NOVEL["world_setting"],
            "auto_save": True
        }

        data, status = api_call("POST", "/ai/generate-chapter", payload, timeout=300)

        if status == 200 and data.get("success"):
            content = data.get("content", "")
            word_count = data.get("word_count", len(content))
            total_words += word_count
            generated += 1
            chapter_contents.append({"chapter": ch_num, "title": ch_title, "word_count": word_count, "content": content})
            print(f"  ✅ 第{ch_num}章生成完成 — {word_count}字")
        else:
            print(f"  ❌ 第{ch_num}章生成失败: {data.get('error', data.get('message', '未知错误'))}")

    print(f"\n  📊 生成统计: {generated}/{len(CHAPTER_OUTLINES)}章, 共{total_words}字")
    return generated, total_words, chapter_contents


def step5_quality_check(novel_id):
    print("\n  🔍 质量检测开始...")
    results = {}

    data, status = api_call("GET", f"/novels/health/{novel_id}")
    if status == 200 and data.get("success"):
        health = data["data"]
        results["health"] = health
        print(f"  📊 健康度: {health.get('overall_score', 'N/A')}")
        if health.get("issues"):
            for issue in health["issues"][:5]:
                print(f"    ⚠️ {issue}")

    for ch_num in range(1, 6):
        data, status = api_call("POST", f"/novels/{novel_id}/anti-slop/{ch_num}", timeout=60)
        if status == 200 and data.get("success"):
            slop = data["data"]
            score = slop.get("slop_score", 0)
            issues = slop.get("issues", [])
            print(f"  🧹 第{ch_num}章 AI痕迹: 扣分{score}, {len(issues)}个问题")
            for issue in issues[:3]:
                print(f"    - [{issue.get('severity', '?')}] {issue.get('description', '')[:60]}")
        else:
            print(f"  ❌ 第{ch_num}章 AI痕迹检测失败")

    for ch_num in range(1, 6):
        data, status = api_call("GET", f"/detection/chapter/{novel_id}/{ch_num}", timeout=60)
        if status == 200 and data.get("success"):
            prob = data.get("ai_probability", 0)
            is_ai = data.get("is_ai", False)
            provider = data.get("provider", "?")
            print(f"  🎯 第{ch_num}章 AI概率: {prob*100:.1f}% (检测器: {provider}, 判定: {'AI' if is_ai else '人类'})")
        else:
            print(f"  ❌ 第{ch_num}章 AI检测失败 (可能未配置检测API)")

    data, status = api_call("POST", f"/novels/{novel_id}/rule-audit/1", timeout=60)
    if status == 200 and data.get("success"):
        audit = data["data"]
        issues = audit.get("issues", [])
        critical = [i for i in issues if i.get("severity") == "critical"]
        print(f"  📏 第1章 规则审查: {len(issues)}个问题, {len(critical)}个严重")
        for issue in critical[:3]:
            print(f"    🔴 {issue.get('description', '')[:60]}")

    return results


def step6_consistency_check(novel_id):
    print("\n  🔍 一致性检查...")
    from web.database import fetch_one
    chapter = fetch_one(
        "SELECT content FROM chapters WHERE novel_id = ? AND chapter_number = ?",
        (novel_id, 3)
    )
    if not chapter or not chapter.get('content'):
        print("  ⚠️ 第3章内容为空，跳过一致性检查")
        return True

    content = chapter['content']
    data, status = api_call("POST", "/ai/check-consistency", {
        "chapter_content": content[:6000],
        "character_info": "林逸(主角)、苏瑶(配角)、赵天霸(反派)"
    }, timeout=60)
    if status == 200 and data.get("success"):
        result = data
        verdict = result.get("verdict", "UNKNOWN")
        issues = result.get("issues", "")
        print(f"  一致性判定: {verdict}")
        if verdict != "PASS" and issues:
            for line in issues.split('\n')[:5]:
                if line.strip():
                    print(f"    {line.strip()[:80]}")
        return True
    else:
        print(f"  一致性检查失败: {data.get('error', data.get('detail', '未知'))}")
        return False


def step7_check_chapters_saved(novel_id):
    print("\n  📋 验证章节保存...")
    data, status = api_call("GET", f"/chapters/?novel_id={novel_id}")
    if status == 200:
        chapters = data.get("data", data) if isinstance(data, dict) else data
        if isinstance(chapters, list):
            print(f"  已保存章节: {len(chapters)}章")
            for ch in chapters:
                title = ch.get("title", "?")
                wc = ch.get("word_count", 0)
                print(f"    第{ch.get('chapter_number', '?')}章: {title} ({wc}字)")
            return len(chapters) >= 3
    print(f"  章节查询失败: {data}")
    return False


def step8_check_references_and_vectors():
    print("\n  📚 参考库状态...")
    data, status = api_call("GET", "/references/stats")
    if status == 200 and data.get("success"):
        stats = data["data"]
        print(f"  总计: {stats.get('total', 0)}部, 已分析: {stats.get('analyzed', 0)}部")
        print(f"  总字数: {stats.get('total_words', 0)}")

    data, status = api_call("GET", "/references/vector-index-stats")
    if status == 200 and data.get("success"):
        vstats = data["data"]
        print(f"  向量索引: {vstats.get('total_vectors', 0)}条, 模型: {vstats.get('model', 'N/A')}")
    else:
        print(f"  向量索引状态: 未构建或获取失败")

    return True


def analyze_quality(chapter_contents):
    print(f"\n{'='*60}")
    print("📊 小说质量分析报告")
    print(f"{'='*60}")

    if not chapter_contents:
        print("  ⚠️ 无章节内容可供分析")
        return

    total_words = sum(c["word_count"] for c in chapter_contents)
    avg_words = total_words / len(chapter_contents) if chapter_contents else 0

    print(f"\n  📏 字数统计:")
    print(f"    总字数: {total_words}")
    print(f"    平均每章: {avg_words:.0f}字")
    for c in chapter_contents:
        status = "✅" if c["word_count"] >= 2000 else "⚠️" if c["word_count"] >= 1000 else "❌"
        print(f"    {status} 第{c['chapter']}章 {c['title']}: {c['word_count']}字")

    print(f"\n  📖 内容质量:")
    for c in chapter_contents:
        content = c["content"]
        paragraphs = [p for p in content.split('\n') if p.strip()]
        cn_quotes = content.count('\u300c') + content.count('\u300d')
        en_quotes = content.count('\u201c') + content.count('\u201d')
        dialogue_count = (cn_quotes + en_quotes) // 2
        avg_para_len = sum(len(p) for p in paragraphs) / len(paragraphs) if paragraphs else 0

        print(f"    第{c['chapter']}章: {len(paragraphs)}段, 对话{dialogue_count}处, 平均段长{avg_para_len:.0f}字")

    print(f"\n  🎯 起点标准对照:")
    checks = {
        "每章字数≥2000": all(c["word_count"] >= 2000 for c in chapter_contents),
        "每章字数≥3000(优质)": all(c["word_count"] >= 3000 for c in chapter_contents),
        "有对话交互": any(
            (c["content"].count('\u300c') + c["content"].count('\u300d') +
             c["content"].count('\u201c') + c["content"].count('\u201d')) // 2 > 3
            for c in chapter_contents
        ),
        "段落节奏合理": all(
            15 < sum(len(p) for p in c["content"].split('\n') if p.strip()) / max(len([p for p in c["content"].split('\n') if p.strip()]), 1) < 200
            for c in chapter_contents
        ),
    }
    for check, passed in checks.items():
        print(f"    {'✅' if passed else '❌'} {check}")

    pass_count = sum(1 for v in checks.values() if v)
    print(f"\n  📊 综合评分: {pass_count}/{len(checks)} 项通过")
    if pass_count == len(checks):
        print("  🏆 质量等级: 优秀 — 达到起点签约标准")
    elif pass_count >= len(checks) - 1:
        print("  🥈 质量等级: 良好 — 接近起点签约标准")
    elif pass_count >= len(checks) - 2:
        print("  🥉 质量等级: 合格 — 需要打磨提升")
    else:
        print("  ⚠️ 质量等级: 待提升 — 建议优化生成参数")


def main():
    print("🚀 天章云锦 — 5章小说端到端测试")
    print(f"{'='*60}")
    print(f"测试时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"服务地址: {BASE_URL}")

    data, status = api_call("GET", "/novels/stats/summary")
    if status != 200:
        print("❌ 后端服务未启动或无法连接！")
        sys.exit(1)
    print(f"服务状态: ✅ 正常运行")

    novel_id = test_step("Step 1: 创建小说", step1_create_novel)
    if not novel_id:
        print("❌ 无法创建小说，测试终止")
        sys.exit(1)

    test_step("Step 2: 创建角色", lambda: step2_create_characters(novel_id))
    test_step("Step 3: 保存大纲", lambda: step3_save_outlines(novel_id))

    generated, total_words, chapter_contents = test_step(
        "Step 4: 生成5章内容",
        lambda: step4_generate_chapters(novel_id)
    )

    test_step("Step 5: 质量检测", lambda: step5_quality_check(novel_id))
    test_step("Step 6: 一致性检查", lambda: step6_consistency_check(novel_id))
    test_step("Step 7: 验证章节保存", lambda: step7_check_chapters_saved(novel_id))
    test_step("Step 8: 参考库与向量索引", step8_check_references_and_vectors)

    analyze_quality(chapter_contents)

    print(f"\n{'='*60}")
    print("🏁 测试完成")
    print(f"{'='*60}")
    print(f"小说ID: {novel_id}")
    print(f"生成章节: {generated}/5")
    print(f"总字数: {total_words}")
    print(f"小说标题: {TEST_NOVEL['title']}")


if __name__ == "__main__":
    main()
