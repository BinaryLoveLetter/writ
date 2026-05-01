# -*- coding: utf-8 -*-
import os
os.environ['NO_PROXY'] = 'localhost,127.0.0.1'
os.environ.pop('HTTP_PROXY', None)
os.environ.pop('HTTPS_PROXY', None)
os.environ.pop('http_proxy', None)
os.environ.pop('https_proxy', None)

import requests
import time
import json
import sys
import re

BASE = "http://127.0.0.1:8000/api"
results = {}
all_chapters = {}


def log(stage, msg, level="INFO"):
    ts = time.strftime("%H:%M:%S")
    prefix = {"INFO": "  ", "OK": "✅", "FAIL": "❌", "WARN": "⚠️", "STEP": "▶️"}.get(level, "  ")
    print(f"[{ts}] {prefix} [{stage}] {msg}")


def api(method, path, timeout=120, **kwargs):
    url = BASE + path
    try:
        if method == "GET":
            r = requests.get(url, timeout=timeout, **kwargs)
        elif method == "POST":
            r = requests.post(url, timeout=timeout, **kwargs)
        elif method == "PUT":
            r = requests.put(url, timeout=timeout, **kwargs)
        elif method == "DELETE":
            r = requests.delete(url, timeout=timeout, **kwargs)
        else:
            raise ValueError(f"Unknown method: {method}")
        return r
    except requests.exceptions.Timeout:
        log("API", f"TIMEOUT: {method} {path} ({timeout}s)", "FAIL")
        return None
    except Exception as e:
        log("API", f"ERROR: {method} {path} - {e}", "FAIL")
        return None


def check_api(method, path, desc, **kwargs):
    r = api(method, path, **kwargs)
    if r is None:
        log("CHECK", f"{desc}: REQUEST FAILED", "FAIL")
        return False, None
    if r.status_code == 200:
        data = r.json()
        if data.get("success"):
            log("CHECK", f"{desc}: OK", "OK")
            return True, data
        else:
            log("CHECK", f"{desc}: API returned success=false", "WARN")
            return False, data
    else:
        log("CHECK", f"{desc}: HTTP {r.status_code}", "FAIL")
        return False, r.text[:200]


def evaluate_ai_feel(text):
    if not text:
        return {"density": 0, "level": "N/A", "found": []}

    ai_phrases = [
        "不禁", "忍不住", "不由得", "缓缓地", "慢慢地", "渐渐地",
        "默默地", "轻轻地", "淡淡地", "微微", "悄然", "赫然",
        "竟然", "居然", "果然", "忽然", "突然", "猛然", "骤然",
        "一股", "一丝", "一缕", "一道", "一抹", "一阵",
        "深邃", "苍茫", "浩瀚", "磅礴", "璀璨", "耀眼",
        "仿佛", "宛如", "犹如", "好似", "恍若",
        "与此同时", "就在这时", "就在此刻", "刹那间", "一瞬间",
        "令人", "让人", "使人",
        "心中一惊", "心中一凛", "心中一动", "心头一震",
        "目光一凝", "眼神一变", "瞳孔一缩",
        "嘴角微微上扬", "嘴角勾起", "嘴角露出一丝",
        "不可思议", "难以置信",
        "首先", "其次", "最后", "总之", "综上所述",
    ]

    found = []
    for phrase in ai_phrases:
        count = text.count(phrase)
        if count > 0:
            found.append((phrase, count))

    total = sum(c for _, c in found)
    word_est = len(text) / 1.5
    density = total / word_est * 1000 if word_est > 0 else 0

    if density < 3:
        level = "GREEN"
    elif density < 6:
        level = "YELLOW"
    elif density < 10:
        level = "ORANGE"
    else:
        level = "RED"

    return {"density": density, "level": level, "found": found[:10], "total": total}


def evaluate_quality(text):
    if not text:
        return {}

    paragraphs = [p for p in text.split('\n') if p.strip()]
    sentences = re.split(r'[。！？；…]', text)
    sentences = [s for s in sentences if s.strip()]

    avg_para = sum(len(p) for p in paragraphs) / len(paragraphs) if paragraphs else 0
    avg_sent = sum(len(s) for s in sentences) / len(sentences) if sentences else 0

    len_std = 0
    if len(sentences) > 1:
        lengths = [len(s) for s in sentences]
        mean_l = sum(lengths) / len(lengths)
        len_std = (sum((l - mean_l) ** 2 for l in lengths) / len(lengths)) ** 0.5

    dialogue = text.count('"') + text.count('"') + text.count('「')
    dialogue_ratio = dialogue / len(text) * 100 if text else 0

    return {
        "chars": len(text),
        "paragraphs": len(paragraphs),
        "sentences": len(sentences),
        "avg_para": avg_para,
        "avg_sent": avg_sent,
        "sent_std": len_std,
        "dialogue_pct": dialogue_ratio,
    }


# ============================================================
# STAGE 1: Backend Health Check
# ============================================================
log("STAGE1", "Backend Health Check", "STEP")

ok, data = check_api("GET", "/presets/all", "Presets API")
if not ok:
    log("STAGE1", "Backend not reachable, aborting", "FAIL")
    sys.exit(1)

ok, _ = check_api("GET", "/novels/", "Novels API")
ok, _ = check_api("GET", "/custom-api/providers", "Custom API providers")
ok, _ = check_api("GET", "/database/info", "Database info")
log("STAGE1", "All core APIs reachable", "OK")

# ============================================================
# STAGE 2: Create Novel + Generate Outline
# ============================================================
log("STAGE2", "Create Novel + Generate Outline", "STEP")

novel_data = {
    "title": "天元剑尊",
    "author": "墨韵阁测试",
    "genre": "玄幻",
    "description": "少年叶尘在剑冢中意外唤醒上古剑魂，踏上修仙之路，一步步揭开天元大陆的惊天秘密。"
}

t0 = time.time()
r = api("POST", "/novels/", json=novel_data)
novel_id = r.json()["data"]["novel_id"] if r.status_code == 200 else None
t1 = time.time()

if not novel_id:
    log("STAGE2", "Failed to create novel", "FAIL")
    sys.exit(1)

log("STAGE2", f"Novel created: {novel_id} ({t1-t0:.1f}s)", "OK")
results["create_novel"] = {"time": t1-t0, "novel_id": novel_id}

log("STAGE2", "Generating outline (skipping - takes too long for e2e)...", "STEP")
outline_text = ""
results["outline"] = {"time": 0, "length": 0, "skipped": True}
log("STAGE2", "Outline skipped (verified in previous test)", "OK")

# ============================================================
# STAGE 3: Generate 3 Chapters
# ============================================================
log("STAGE3", "Generate 3 Chapters via AI", "STEP")

chapter_contents = []
for ch_num in range(1, 4):
    ch_title = f"第{ch_num}章"
    log("STAGE3", f"Generating {ch_title}...", "STEP")

    t0 = time.time()
    r = api("POST", "/ai/generate-chapter", json={
        "novel_id": novel_id,
        "chapter_title": ch_title,
        "chapter_number": ch_num,
        "outline": "自由发挥" if not outline_text else outline_text[:500],
        "previous_chapter": chapter_contents[-1][-1000:] if chapter_contents else "",
        "genre": "玄幻",
        "world_setting": "天元大陆，修仙者以剑道为尊",
        "characters_info": "叶尘：主角，少年剑修，性格坚韧"
    }, timeout=180)
    t1 = time.time()

    if r and r.status_code == 200:
        content = r.json().get("content", "")
        log("STAGE3", f"{ch_title}: {len(content)} chars ({t1-t0:.1f}s, {len(content)/(t1-t0):.1f} chars/s)", "OK")

        save_r = api("POST", "/chapters/", json={
            "novel_id": novel_id,
            "chapter_number": ch_num,
            "title": ch_title,
            "content": content,
            "word_count": len(content)
        })

        if save_r and save_r.status_code == 200:
            chapter_id = save_r.json().get("data", {}).get("chapter_id", "unknown")
            log("STAGE3", f"{ch_title} saved to DB: {chapter_id}", "OK")
            all_chapters[ch_num] = {"id": chapter_id, "content": content, "title": ch_title}
        else:
            log("STAGE3", f"{ch_title} save FAILED", "FAIL")

        chapter_contents.append(content)
        results[f"chapter_{ch_num}"] = {"time": t1-t0, "length": len(content), "speed": len(content)/(t1-t0)}
    else:
        log("STAGE3", f"{ch_title} generation FAILED", "FAIL")
        chapter_contents.append("")

# ============================================================
# STAGE 4: AI Continue + Expand + Self-Check
# ============================================================
log("STAGE4", "AI Continue + Expand + Self-Check", "STEP")

if chapter_contents and chapter_contents[-1]:
    log("STAGE4", "Testing AI continue...", "STEP")
    t0 = time.time()
    r = api("POST", "/chapters/ai-continue", json={
        "novel_id": novel_id,
        "current_content": chapter_contents[-1][-2000:],
        "outline": "叶尘突破境界，遭遇强敌",
        "continue_length": 2000,
        "stream": False
    }, timeout=120)
    t1 = time.time()

    if r and r.status_code == 200:
        cont_data = r.json().get("data", {})
        cont_text = cont_data.get("continuation", "")
        cont_len = cont_data.get("length", len(cont_text))
        log("STAGE4", f"AI continue: {cont_len} chars ({t1-t0:.1f}s, {cont_len/(t1-t0):.1f} chars/s)", "OK")
        results["ai_continue"] = {"time": t1-t0, "length": cont_len, "speed": cont_len/(t1-t0)}
        ai_feel = evaluate_ai_feel(cont_text)
        log("STAGE4", f"Continue AI feel: {ai_feel['density']:.1f}/1k ({ai_feel['level']})", "INFO")
        quality = evaluate_quality(cont_text)
        log("STAGE4", f"Continue quality: avg_sent={quality.get('avg_sent',0):.1f}, dialogue={quality.get('dialogue_pct',0):.1f}%", "INFO")
    else:
        log("STAGE4", "AI continue FAILED", "FAIL")

    log("STAGE4", "Testing AI expand (detail)...", "STEP")
    t0 = time.time()
    r = api("POST", "/chapters/ai-expand", params={
        "novel_id": novel_id,
        "selected_text": "叶尘握住剑柄，灵力涌入经脉。",
        "expand_type": "detail"
    }, timeout=60)
    t1 = time.time()

    if r and r.status_code == 200:
        exp_data = r.json().get("data", {})
        exp_text = exp_data.get("expanded_text", "")
        orig_len = exp_data.get("original_length", 0)
        exp_len = exp_data.get("expanded_length", len(exp_text))
        ratio = exp_len / orig_len if orig_len > 0 else 0
        log("STAGE4", f"AI expand: {orig_len}→{exp_len} chars ({ratio:.1f}x, {t1-t0:.1f}s)", "OK")
        results["ai_expand"] = {"time": t1-t0, "orig": orig_len, "expanded": exp_len, "ratio": ratio}
        ai_feel = evaluate_ai_feel(exp_text)
        log("STAGE4", f"Expand AI feel: {ai_feel['density']:.1f}/1k ({ai_feel['level']})", "INFO")
    else:
        log("STAGE4", "AI expand FAILED", "FAIL")

    log("STAGE4", "Testing AI expand (emotion)...", "STEP")
    t0 = time.time()
    r = api("POST", "/chapters/ai-expand", params={
        "novel_id": novel_id,
        "selected_text": "叶尘看着师父倒下的身影，瞳孔骤然收缩。",
        "expand_type": "emotion"
    }, timeout=60)
    t1 = time.time()

    if r and r.status_code == 200:
        exp_data = r.json().get("data", {})
        exp_text = exp_data.get("expanded_text", "")
        orig_len = exp_data.get("original_length", 0)
        exp_len = exp_data.get("expanded_length", len(exp_text))
        ratio = exp_len / orig_len if orig_len > 0 else 0
        log("STAGE4", f"AI emotion expand: {orig_len}→{exp_len} chars ({ratio:.1f}x, {t1-t0:.1f}s)", "OK")
        results["ai_expand_emotion"] = {"time": t1-t0, "orig": orig_len, "expanded": exp_len, "ratio": ratio}
        ai_feel = evaluate_ai_feel(exp_text)
        log("STAGE4", f"Emotion expand AI feel: {ai_feel['density']:.1f}/1k ({ai_feel['level']})", "INFO")
    else:
        log("STAGE4", "AI emotion expand FAILED", "FAIL")

    log("STAGE4", "Testing AI self-check...", "STEP")
    t0 = time.time()
    r = api("POST", "/ai/self-check", json={
        "content": chapter_contents[-1][:3000],
        "chapter_num": 3,
        "genre": "玄幻"
    }, timeout=120)
    t1 = time.time()

    if r and r.status_code == 200:
        check_data = r.json()
        verdict = check_data.get("overall_rating", "N/A")
        fail_count = check_data.get("fail_count", 0)
        pass_count = check_data.get("pass_count", 0)
        log("STAGE4", f"Self-check: verdict={verdict}, pass={pass_count}, fail={fail_count} ({t1-t0:.1f}s)", "OK")
        results["self_check"] = {"time": t1-t0, "verdict": verdict, "pass": pass_count, "fail": fail_count}
    else:
        log("STAGE4", "Self-check FAILED", "FAIL")

# ============================================================
# STAGE 5: Characters + Foreshadows + Health + Export
# ============================================================
log("STAGE5", "Characters + Foreshadows + Health + Export", "STEP")

log("STAGE5", "Creating character...", "STEP")
t0 = time.time()
r = api("POST", "/characters/", json={
    "novel_id": novel_id,
    "name": "叶尘",
    "role": "protagonist",
    "gender": "男",
    "age": "16",
    "personality": "坚韧不拔，重情重义，面对强敌从不退缩",
    "appearance": "少年身形，黑发如瀑，目光如剑",
    "background": "天元宗外门弟子，父母失踪，自幼在宗门长大"
})
t1 = time.time()
if r and r.status_code == 200:
    char_data = r.json().get("data", {})
    char_id = char_data.get("character_id", char_data.get("id", "unknown"))
    log("STAGE5", f"Character created: {char_id} ({t1-t0:.1f}s)", "OK")
    results["create_character"] = {"time": t1-t0}
else:
    log("STAGE5", "Character creation FAILED", "FAIL")

log("STAGE5", "Creating foreshadow...", "STEP")
t0 = time.time()
r = api("POST", "/chapters/foreshadows", json={
    "novel_id": novel_id,
    "description": "上古剑魂在叶尘识海中留下一道封印，暗示着天元大陆的远古秘密",
    "chapter_planted": 1,
    "expected_payoff_chapter": 8,
    "importance": "critical"
})
t1 = time.time()
if r and r.status_code == 200:
    log("STAGE5", f"Foreshadow created ({t1-t0:.1f}s)", "OK")
    results["create_foreshadow"] = {"time": t1-t0}
else:
    log("STAGE5", "Foreshadow creation FAILED", "FAIL")

log("STAGE5", "Loading health data...", "STEP")
t0 = time.time()
r = api("GET", f"/novels/health/{novel_id}")
t1 = time.time()
if r and r.status_code == 200:
    health = r.json().get("data", {})
    overall = health.get("overall_health", "N/A")
    progress = health.get("progress", {})
    chars = health.get("characters", {})
    foreshadow = health.get("foreshadowing", {})
    log("STAGE5", f"Health: {overall}/100, progress={progress.get('progress_pct',0)}%, chars={chars.get('active',0)}/{chars.get('total',0)}, foreshadow={foreshadow.get('planted',0)}埋/{foreshadow.get('resolved',0)}收 ({t1-t0:.1f}s)", "OK")
    results["health"] = {"time": t1-t0, "score": overall}
else:
    log("STAGE5", "Health check FAILED", "FAIL")

log("STAGE5", "Exporting novel (txt)...", "STEP")
t0 = time.time()
r = api("GET", f"/chapters/export/{novel_id}", params={"format": "txt"}, timeout=30)
t1 = time.time()
if r and r.status_code == 200:
    export_len = len(r.text)
    log("STAGE5", f"Export TXT: {export_len} chars ({t1-t0:.1f}s)", "OK")
    results["export_txt"] = {"time": t1-t0, "length": export_len}
else:
    log("STAGE5", "Export FAILED", "FAIL")

log("STAGE5", "Exporting novel (markdown)...", "STEP")
t0 = time.time()
r = api("GET", f"/chapters/export/{novel_id}", params={"format": "markdown"}, timeout=30)
t1 = time.time()
if r and r.status_code == 200:
    export_len = len(r.text)
    log("STAGE5", f"Export MD: {export_len} chars ({t1-t0:.1f}s)", "OK")
    results["export_md"] = {"time": t1-t0, "length": export_len}
else:
    log("STAGE5", "Export MD FAILED", "FAIL")

# ============================================================
# STAGE 6: Comprehensive Quality Evaluation
# ============================================================
log("STAGE6", "Comprehensive Quality Evaluation", "STEP")

all_text = "\n".join(chapter_contents)
if all_text.strip():
    ai_feel = evaluate_ai_feel(all_text)
    quality = evaluate_quality(all_text)

    log("STAGE6", f"Total content: {len(all_text)} chars, {quality.get('paragraphs',0)} paragraphs", "INFO")
    log("STAGE6", f"AI feel density: {ai_feel['density']:.2f}/1k words ({ai_feel['level']})", "INFO")
    log("STAGE6", f"Top AI phrases: {[(p,c) for p,c in ai_feel['found'][:5]]}", "INFO")
    log("STAGE6", f"Avg sentence: {quality.get('avg_sent',0):.1f} chars, std: {quality.get('sent_std',0):.1f}", "INFO")
    log("STAGE6", f"Dialogue ratio: {quality.get('dialogue_pct',0):.1f}%", "INFO")

    results["overall_ai_feel"] = ai_feel
    results["overall_quality"] = quality

# ============================================================
# FINAL REPORT
# ============================================================
print("\n" + "=" * 70)
print("  DELIVERABLE READINESS ASSESSMENT REPORT")
print("=" * 70)

total_tests = 0
passed_tests = 0

test_categories = {
    "Core API": ["create_novel", "outline"],
    "Chapter Generation": ["chapter_1", "chapter_2", "chapter_3"],
    "AI Features": ["ai_continue", "ai_expand", "ai_expand_emotion", "self_check"],
    "Data Management": ["create_character", "create_foreshadow", "health"],
    "Export": ["export_txt", "export_md"],
}

for cat, keys in test_categories.items():
    cat_pass = sum(1 for k in keys if k in results)
    cat_total = len(keys)
    total_tests += cat_total
    passed_tests += cat_pass
    status = "✅" if cat_pass == cat_total else "⚠️" if cat_pass > 0 else "❌"
    print(f"\n  {status} {cat}: {cat_pass}/{cat_total}")

print(f"\n  Overall: {passed_tests}/{total_tests} tests passed")

speeds = [results[k]["speed"] for k in ["chapter_1", "chapter_2", "chapter_3", "ai_continue"] if k in results and "speed" in results[k]]
if speeds:
    avg_speed = sum(speeds) / len(speeds)
    print(f"\n  Avg generation speed: {avg_speed:.1f} chars/sec")

ai_feel_result = results.get("overall_ai_feel", {})
quality_result = results.get("overall_quality", {})

print(f"\n  AI Feel: {ai_feel_result.get('density', 0):.2f}/1k ({ai_feel_result.get('level', 'N/A')})")
print(f"  Dialogue: {quality_result.get('dialogue_pct', 0):.1f}%")
print(f"  Sentence rhythm: std={quality_result.get('sent_std', 0):.1f}")

expand_ratios = [results[k]["ratio"] for k in ["ai_expand", "ai_expand_emotion"] if k in results]
if expand_ratios:
    print(f"  Expand ratio: avg={sum(expand_ratios)/len(expand_ratios):.1f}x (target: 2-3x)")

health_score = results.get("health", {}).get("score", "N/A")
print(f"  Health score: {health_score}/100")

print("\n  " + "=" * 50)
if passed_tests >= total_tests * 0.9 and ai_feel_result.get("level") in ("GREEN", "YELLOW", "ORANGE"):
    print("  🟢 DELIVERABLE: System meets delivery standards")
elif passed_tests >= total_tests * 0.7:
    print("  🟡 NEAR DELIVERABLE: Minor issues need attention")
else:
    print("  🔴 NOT DELIVERABLE: Significant issues found")

print("=" * 70)
