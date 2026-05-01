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

BASE_URL = "http://localhost:8000/api"

all_results = {}


def test_api_connection():
    print("=" * 60)
    print("Test 0: API Connection & Config Check")
    print("=" * 60)
    try:
        resp = requests.get(f"{BASE_URL}/presets/all", timeout=10)
        data = resp.json()
        if data.get("success"):
            genres = data.get("data", {}).get("genres", {})
            print(f"  [OK] Backend connected")
            print(f"  Available genres: {list(genres.keys()) if genres else 'None'}")
            return True
        else:
            print(f"  [FAIL] {data}")
            return False
    except Exception as e:
        print(f"  [FAIL] {e}")
        return False


def test_create_novel():
    print("\n" + "=" * 60)
    print("Test 1: Create Novel")
    print("=" * 60)
    body = {
        "title": "天元剑尊",
        "author": "测试作者",
        "genre": "玄幻"
    }
    start = time.time()
    resp = requests.post(f"{BASE_URL}/novels/", json=body)
    elapsed = time.time() - start
    data = resp.json()
    if data.get("success"):
        novel_id = data["data"]["novel_id"]
        print(f"  [OK] Novel created ({elapsed:.1f}s)")
        print(f"  Novel ID: {novel_id}")
        all_results["create_novel"] = {"status": "ok", "time": elapsed, "novel_id": novel_id}
        return novel_id
    else:
        print(f"  [FAIL] {data}")
        all_results["create_novel"] = {"status": "fail", "time": elapsed}
        return None


def test_ai_continue(novel_id):
    print("\n" + "=" * 60)
    print("Test 2: AI Continue Writing (AI续写)")
    print("=" * 60)
    current = (
        "天元山脉深处，一座古老的剑冢静静矗立。"
        "无数断剑嵌在石壁之中，散发着幽冷的光芒。"
        "少年叶尘跪在剑冢中央，浑身伤痕累累，"
        "鲜血从指尖滴落在冰冷的石板上。"
        "他已经跪了三天三夜，若不能通过试炼，便会被逐出宗门。"
        "叶尘咬紧牙关，死死盯着面前那柄锈迹斑斑的古剑。"
        "从未有人能拔出此剑——据说那是上古剑修的遗物。"
    )
    body = {
        "novel_id": novel_id,
        "current_content": current,
        "outline": "主角叶尘在剑冢中意外唤醒上古剑魂，获得天元剑传承",
        "continue_length": 2000,
        "stream": False
    }
    start = time.time()
    resp = requests.post(f"{BASE_URL}/chapters/ai-continue", json=body)
    elapsed = time.time() - start
    data = resp.json()
    if data.get("success"):
        content = data["data"]["continuation"]
        length = data["data"]["length"]
        chars_per_sec = length / elapsed if elapsed > 0 else 0
        print(f"  [OK] AI continue ({elapsed:.1f}s)")
        print(f"  Generated: {length} chars")
        print(f"  Speed: {chars_per_sec:.1f} chars/sec")
        print(f"\n  --- Content Preview (first 500 chars) ---")
        print(f"  {content[:500]}")
        print(f"\n  --- Content End (last 300 chars) ---")
        print(f"  {content[-300:]}")
        all_results["ai_continue"] = {
            "status": "ok", "time": elapsed, "length": length,
            "speed": chars_per_sec, "content": content
        }
        return content, elapsed, length
    else:
        print(f"  [FAIL] {data}")
        all_results["ai_continue"] = {"status": "fail", "time": elapsed}
        return None, elapsed, 0


def test_ai_expand(novel_id):
    print("\n" + "=" * 60)
    print("Test 3: AI Expand (AI扩写)")
    print("=" * 60)
    params = {
        "novel_id": novel_id,
        "selected_text": "叶尘握住剑柄，一股灵力从剑身涌入经脉。",
        "expand_type": "detail"
    }
    start = time.time()
    resp = requests.post(f"{BASE_URL}/chapters/ai-expand", params=params)
    elapsed = time.time() - start
    data = resp.json()
    if data.get("success"):
        content = data["data"]["expanded_text"]
        original_len = data["data"]["original_length"]
        expanded_len = data["data"]["expanded_length"]
        expansion_ratio = expanded_len / original_len if original_len > 0 else 0
        chars_per_sec = expanded_len / elapsed if elapsed > 0 else 0
        print(f"  [OK] AI expand ({elapsed:.1f}s)")
        print(f"  Original: {original_len} chars -> Expanded: {expanded_len} chars")
        print(f"  Expansion ratio: {expansion_ratio:.1f}x")
        print(f"  Speed: {chars_per_sec:.1f} chars/sec")
        print(f"\n  --- Expanded Content (first 500 chars) ---")
        print(f"  {content[:500]}")
        all_results["ai_expand"] = {
            "status": "ok", "time": elapsed, "original_len": original_len,
            "expanded_len": expanded_len, "ratio": expansion_ratio,
            "speed": chars_per_sec, "content": content
        }
        return content, elapsed, expanded_len
    else:
        print(f"  [FAIL] {data}")
        all_results["ai_expand"] = {"status": "fail", "time": elapsed}
        return None, elapsed, 0


def test_ai_expand_emotion(novel_id):
    print("\n" + "=" * 60)
    print("Test 3b: AI Expand - Emotion Mode (AI情感扩写)")
    print("=" * 60)
    params = {
        "novel_id": novel_id,
        "selected_text": "叶尘看着师父倒下的身影，瞳孔骤然收缩。",
        "expand_type": "emotion"
    }
    start = time.time()
    resp = requests.post(f"{BASE_URL}/chapters/ai-expand", params=params)
    elapsed = time.time() - start
    data = resp.json()
    if data.get("success"):
        content = data["data"]["expanded_text"]
        original_len = data["data"]["original_length"]
        expanded_len = data["data"]["expanded_length"]
        expansion_ratio = expanded_len / original_len if original_len > 0 else 0
        chars_per_sec = expanded_len / elapsed if elapsed > 0 else 0
        print(f"  [OK] AI emotion expand ({elapsed:.1f}s)")
        print(f"  Original: {original_len} chars -> Expanded: {expanded_len} chars")
        print(f"  Expansion ratio: {expansion_ratio:.1f}x")
        print(f"  Speed: {chars_per_sec:.1f} chars/sec")
        print(f"\n  --- Expanded Content (first 500 chars) ---")
        print(f"  {content[:500]}")
        all_results["ai_expand_emotion"] = {
            "status": "ok", "time": elapsed, "original_len": original_len,
            "expanded_len": expanded_len, "ratio": expansion_ratio,
            "speed": chars_per_sec, "content": content
        }
        return content, elapsed, expanded_len
    else:
        print(f"  [FAIL] {data}")
        all_results["ai_expand_emotion"] = {"status": "fail", "time": elapsed}
        return None, elapsed, 0


def test_self_check(novel_id):
    print("\n" + "=" * 60)
    print("Test 4: Chapter Self-Check (GET endpoint)")
    print("=" * 60)
    start = time.time()
    resp = requests.get(f"{BASE_URL}/chapters/self-check/{novel_id}/1")
    elapsed = time.time() - start
    data = resp.json()
    if data.get("success"):
        has_check = data.get("has_check", False)
        if has_check:
            print(f"  [OK] Self-check result found ({elapsed:.1f}s)")
            print(f"  Data: {json.dumps(data.get('data', {}), ensure_ascii=False)[:300]}")
        else:
            print(f"  [OK] No self-check result yet ({elapsed:.1f}s)")
            print(f"  Message: {data.get('message', '')}")
        all_results["self_check"] = {"status": "ok", "time": elapsed, "has_check": has_check}
        return data, elapsed
    else:
        print(f"  [FAIL] {data}")
        all_results["self_check"] = {"status": "fail", "time": elapsed}
        return None, elapsed


def test_generate_outline(novel_id):
    print("\n" + "=" * 60)
    print("Test 5: AI Outline Generation (AI大纲生成)")
    print("=" * 60)
    body = {
        "novel_id": novel_id,
        "total_chapters": 10,
        "chapter_length": 3000,
        "plot_structure": "three_act",
        "thrill_density": "standard"
    }
    start = time.time()
    resp = requests.post(f"{BASE_URL}/generator/generate-outline", json=body)
    elapsed = time.time() - start
    data = resp.json()
    if data.get("success"):
        outline = data["data"].get("outline_text", "")
        print(f"  [OK] Outline generated ({elapsed:.1f}s)")
        print(f"  Outline length: {len(outline)} chars")
        print(f"\n  --- Outline Preview (first 800 chars) ---")
        print(f"  {outline[:800]}")
        all_results["outline"] = {
            "status": "ok", "time": elapsed, "length": len(outline), "content": outline
        }
        return outline, elapsed
    else:
        print(f"  [FAIL] {data}")
        all_results["outline"] = {"status": "fail", "time": elapsed}
        return None, elapsed


def evaluate_ai_feel(text, label="Content"):
    print("\n" + "=" * 60)
    print(f"AI-Feel Evaluation: {label}")
    print("=" * 60)
    if not text:
        print("  No content to evaluate")
        return {}

    ai_phrases_zh = [
        "不禁", "忍不住", "不由得", "缓缓地", "慢慢地", "渐渐地",
        "默默地", "轻轻地", "淡淡地", "微微", "悄然", "赫然",
        "竟然", "居然", "果然", "忽然", "突然", "猛然", "骤然",
        "一股", "一丝", "一缕", "一道", "一抹", "一阵",
        "深邃", "苍茫", "浩瀚", "磅礴", "璀璨", "耀眼",
        "仿佛", "宛如", "犹如", "好似", "恍若",
        "与此同时", "就在这时", "就在此刻", "刹那间", "一瞬间",
        "令人", "让人", "使人", "不禁让人",
        "心中一惊", "心中一凛", "心中一动", "心头一震",
        "目光一凝", "眼神一变", "瞳孔一缩",
        "嘴角微微上扬", "嘴角勾起", "嘴角露出一丝",
        "不可思议", "难以置信", "匪夷所思",
        "首先", "其次", "最后", "总之", "综上所述",
        "值得注意的是", "不可否认", "众所周知",
        "毫无疑问", "毋庸置疑",
    ]

    found = []
    for phrase in ai_phrases_zh:
        count = text.count(phrase)
        if count > 0:
            found.append((phrase, count))

    total_ai_phrases = sum(c for _, c in found)
    char_count = len(text)
    word_estimate = char_count / 1.5
    density = total_ai_phrases / word_estimate * 1000 if word_estimate > 0 else 0

    print(f"  Total chars: {char_count}")
    print(f"  AI-typical phrases: {total_ai_phrases}")
    print(f"  AI phrase density: {density:.2f} per 1000 words")
    print(f"\n  Top AI phrases found:")
    for phrase, count in sorted(found, key=lambda x: -x[1])[:15]:
        print(f"    '{phrase}': {count}x")

    if density < 3:
        level = "GREEN"
        desc = "Low AI feel, natural writing style"
    elif density < 6:
        level = "YELLOW"
        desc = "Medium AI feel, some templated phrases"
    elif density < 10:
        level = "ORANGE"
        desc = "High AI feel, obviously templated"
    else:
        level = "RED"
        desc = "Very high AI feel, heavily templated"

    print(f"\n  Result: {level} - {desc}")

    result = {
        "char_count": char_count,
        "total_ai_phrases": total_ai_phrases,
        "density": density,
        "level": level,
        "top_phrases": found[:10]
    }
    all_results[f"ai_feel_{label}"] = result
    return result


def evaluate_content_quality(text, label="Content"):
    print("\n" + "=" * 60)
    print(f"Content Quality Evaluation: {label}")
    print("=" * 60)
    if not text:
        print("  No content to evaluate")
        return {}

    paragraphs = [p for p in text.split('\n') if p.strip()]
    sentences = re.split(r'[。！？；…]', text)
    sentences = [s for s in sentences if s.strip()]

    avg_para_len = sum(len(p) for p in paragraphs) / len(paragraphs) if paragraphs else 0
    avg_sent_len = sum(len(s) for s in sentences) / len(sentences) if sentences else 0

    len_variance = 0
    if len(sentences) > 1:
        lengths = [len(s) for s in sentences]
        mean_len = sum(lengths) / len(lengths)
        len_variance = sum((l - mean_len) ** 2 for l in lengths) / len(lengths)
        len_std = len_variance ** 0.5
    else:
        len_std = 0

    dialogue_count = text.count('"') + text.count('"') + text.count('「')
    dialogue_ratio = dialogue_count / len(text) * 100 if text else 0

    repeated_patterns = 0
    for i in range(len(sentences) - 1):
        if sentences[i].strip() and sentences[i+1].strip():
            s1 = sentences[i].strip()[-4:]
            s2 = sentences[i+1].strip()[-4:]
            if s1 == s2 and len(s1) > 1:
                repeated_patterns += 1

    print(f"  Paragraphs: {len(paragraphs)}")
    print(f"  Sentences: {len(sentences)}")
    print(f"  Avg paragraph length: {avg_para_len:.1f} chars")
    print(f"  Avg sentence length: {avg_sent_len:.1f} chars")
    print(f"  Sentence length std: {len_std:.1f}")
    print(f"  Dialogue ratio: {dialogue_ratio:.1f}%")
    print(f"  Repeated endings: {repeated_patterns}")

    rhythm_score = "Good" if len_std > 5 else "Monotonous" if len_std < 2 else "Fair"
    dialogue_score = "Rich" if dialogue_ratio > 15 else "Sparse" if dialogue_ratio < 3 else "Moderate"

    print(f"\n  Rhythm: {rhythm_score} (sentence length variation)")
    print(f"  Dialogue: {dialogue_score} (dialogue proportion)")

    result = {
        "paragraphs": len(paragraphs),
        "sentences": len(sentences),
        "avg_para_len": avg_para_len,
        "avg_sent_len": avg_sent_len,
        "sent_len_std": len_std,
        "dialogue_ratio": dialogue_ratio,
        "repeated_endings": repeated_patterns,
        "rhythm": rhythm_score,
        "dialogue_level": dialogue_score
    }
    all_results[f"quality_{label}"] = result
    return result


def print_summary():
    print("\n" + "=" * 60)
    print("FULL TEST SUMMARY")
    print("=" * 60)

    print("\n--- Speed Report ---")
    for key in ["ai_continue", "ai_expand", "ai_expand_emotion", "outline"]:
        r = all_results.get(key, {})
        if r.get("status") == "ok":
            speed = r.get("speed", 0)
            t = r.get("time", 0)
            length = r.get("length", r.get("expanded_len", 0))
            print(f"  {key}: {length} chars / {t:.1f}s = {speed:.1f} chars/sec")
        else:
            print(f"  {key}: FAILED")

    print("\n--- AI Feel Report ---")
    for key in all_results:
        if key.startswith("ai_feel_"):
            r = all_results[key]
            print(f"  {key}: density={r.get('density', 0):.2f}/1000words, level={r.get('level', 'N/A')}")

    print("\n--- Quality Report ---")
    for key in all_results:
        if key.startswith("quality_"):
            r = all_results[key]
            print(f"  {key}: rhythm={r.get('rhythm', 'N/A')}, dialogue={r.get('dialogue_level', 'N/A')}, "
                  f"avg_sent={r.get('avg_sent_len', 0):.1f}, std={r.get('sent_len_std', 0):.1f}")

    print("\n--- Overall Assessment ---")
    ok_count = sum(1 for k in ["ai_continue", "ai_expand", "outline"]
                   if all_results.get(k, {}).get("status") == "ok")
    total_count = 3
    print(f"  Core features working: {ok_count}/{total_count}")

    speeds = [all_results.get(k, {}).get("speed", 0)
              for k in ["ai_continue", "ai_expand", "ai_expand_emotion"]
              if all_results.get(k, {}).get("status") == "ok"]
    if speeds:
        avg_speed = sum(speeds) / len(speeds)
        print(f"  Average generation speed: {avg_speed:.1f} chars/sec")

    densities = [all_results[k].get("density", 0)
                 for k in all_results if k.startswith("ai_feel_")]
    if densities:
        avg_density = sum(densities) / len(densities)
        print(f"  Average AI feel density: {avg_density:.2f}/1000words")
        if avg_density < 3:
            print(f"  AI Feel Verdict: LOW - Writing feels natural")
        elif avg_density < 6:
            print(f"  AI Feel Verdict: MEDIUM - Some AI patterns detected")
        else:
            print(f"  AI Feel Verdict: HIGH - Obvious AI-generated feel")


if __name__ == "__main__":
    print("MiniMax-M2.7 Full Flow Test")
    print(f"Test time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Target API: https://api.minimaxi.com/v1")
    print(f"Model: MiniMax-M2.7")

    if not test_api_connection():
        print("\nBackend not reachable, exiting.")
        sys.exit(1)

    novel_id = test_create_novel()
    if not novel_id:
        print("\nFailed to create novel, exiting.")
        sys.exit(1)

    content, continue_time, continue_len = test_ai_continue(novel_id)
    expand_content, expand_time, expand_len = test_ai_expand(novel_id)
    emotion_content, emotion_time, emotion_len = test_ai_expand_emotion(novel_id)
    check_result, check_time = test_self_check(novel_id)
    outline, outline_time = test_generate_outline(novel_id)

    if content:
        evaluate_ai_feel(content, "AI_Continue")
        evaluate_content_quality(content, "AI_Continue")
    if expand_content:
        evaluate_ai_feel(expand_content, "AI_Expand_Detail")
        evaluate_content_quality(expand_content, "AI_Expand_Detail")
    if emotion_content:
        evaluate_ai_feel(emotion_content, "AI_Expand_Emotion")
        evaluate_content_quality(emotion_content, "AI_Expand_Emotion")
    if outline:
        evaluate_ai_feel(outline, "Outline")

    print_summary()
