"""M147: 真实 MiniMax 10+ 章压力复验脚本。

只保存 metadata，不保存正文/prompt/payload。
报告输出到 .tmp/m147_report.json
"""

import json
import os
import sys
import time
from datetime import datetime, timezone

import requests

BASE = "http://localhost:8000/api"
NO_PROXY = {"http": None, "https": None}
REPORT_DIR = os.path.join(os.path.dirname(__file__), ".tmp")
os.makedirs(REPORT_DIR, exist_ok=True)


def api_get(path, **kwargs):
    return requests.get(f"{BASE}{path}", timeout=60, proxies=NO_PROXY, **kwargs)


def api_post(path, **kwargs):
    return requests.post(f"{BASE}{path}", timeout=120, proxies=NO_PROXY, **kwargs)


def create_novel(title, genre="玄幻"):
    r = api_post("/novels/", json={"title": title, "genre": genre})
    if r.status_code == 200:
        return r.json().get("data", {})
    print(f"  创建小说失败: {r.status_code} {r.text[:100]}")
    return None


def set_characters(novel_id, chars):
    for c in chars:
        r = api_post("/characters/", json={**c, "novel_id": novel_id})
        if r.status_code != 200:
            print(f"  设置人物失败: {r.text[:80]}")


def start_generation(novel_id, total_chapters=10, chapter_length=3000):
    r = api_post("/generator/start", json={
        "novel_id": novel_id,
        "total_chapters": total_chapters,
        "chapter_length": chapter_length,
        "max_concurrent": 1,
        "sequential_generation": True,
        "chapter_timeout_seconds": 600,
    })
    if r.status_code == 200:
        return r.json().get("data", {})
    print(f"  启动生成失败: {r.status_code} {r.text[:100]}")
    return None


def poll_task(task_id, max_wait=1800):
    start = time.time()
    last_progress = -1
    while time.time() - start < max_wait:
        r = api_get(f"/generator/status/{task_id}")
        if r.status_code != 200:
            time.sleep(5)
            continue
        d = r.json().get("data", {})
        status = d.get("status", "unknown")
        progress = d.get("progress_percent", 0)
        completed = d.get("completed_chapters", 0)
        failed = d.get("failed_chapters", 0)

        if int(progress) != last_progress:
            print(f"    进度: {progress:.0f}% | 完成: {completed} | 失败: {failed} | 状态: {status}")
            last_progress = int(progress)

        if status in ("completed", "completed_with_issues", "failed", "cancelled"):
            return d
        time.sleep(5)
    return {"status": "timeout", "progress_percent": last_progress}


def pause_task(task_id):
    r = api_post(f"/generator/pause/{task_id}")
    return r.status_code == 200


def resume_task(task_id):
    r = api_post(f"/generator/continue/{task_id}")
    return r.status_code == 200


def check_readiness(novel_id):
    r = api_get(f"/novels/{novel_id}/publish-readiness")
    if r.status_code == 200:
        return r.json().get("data", {})
    return None


def export_novel(novel_id, fmt="txt"):
    r = api_get(f"/novels/{novel_id}/publish-export", params={"format": fmt})
    if r.status_code == 200:
        return r.json().get("data", {})
    return None


def create_batch(name, items):
    r = api_post("/generator/batches", json={
        "name": name,
        "concurrency": 1,
        "items": items,
    })
    if r.status_code == 200:
        return r.json().get("data", {})
    print(f"  创建批次失败: {r.status_code} {r.text[:100]}")
    return None


def start_batch(batch_id):
    r = api_post(f"/generator/batches/{batch_id}/start")
    return r.status_code == 200


def poll_batch(batch_id, max_wait=3600):
    start = time.time()
    while time.time() - start < max_wait:
        r = api_get(f"/generator/batches/{batch_id}")
        if r.status_code != 200:
            time.sleep(5)
            continue
        d = r.json().get("data", {})
        status = d.get("status", "unknown")
        completed = d.get("completed_items", 0)
        failed = d.get("failed_items", 0)
        total = d.get("total_items", 0)
        print(f"    批次: {completed}/{total} 完成 | {failed} 失败 | 状态: {status}")

        if status in ("completed", "completed_with_issues", "failed", "cancelled"):
            return d
        time.sleep(8)
    return {"status": "timeout"}


def get_readiness_summary(batch_id):
    r = api_get(f"/generator/batches/{batch_id}/readiness-summary")
    if r.status_code == 200:
        return r.json().get("data", {})
    return None


def main():
    report = {
        "started_at": datetime.now(timezone.utc).isoformat(),
        "steps": {},
    }

    # ====== Step 1: Dry-run 估算 ======
    print("\n📊 Step 1: Dry-run 估算")
    dry_run = {
        "single_novel_chapters": 10,
        "single_novel_chapter_length": 3000,
        "estimated_llm_calls_single": 10,
        "batch_novels": 2,
        "batch_chapters_per_novel": 3,
        "estimated_llm_calls_batch": 6,
        "total_estimated_llm_calls": 16,
        "estimated_tokens_per_chapter": "~3000-5000",
        "estimated_total_tokens": "~48000-80000",
        "resume_planned_count": 2,
    }
    report["steps"]["dry_run"] = dry_run
    for k, v in dry_run.items():
        print(f"  {k}: {v}")

    # ====== Step 2: 单本 10 章真实生成 ======
    print("\n🚀 Step 2: 单本 10 章真实生成")
    novel = create_novel("M147压测-星辰变", "玄幻")
    if not novel:
        print("  ❌ 创建小说失败，终止")
        report["steps"]["single_novel"] = {"error": "create_failed"}
        _save_report(report)
        return

    novel_id = novel.get("novel_id") or novel.get("id", "")
    print(f"  小说ID: {novel_id}")

    set_characters(novel_id, [
        {"name": "秦羽", "role": "主角", "personality": "坚毅果敢", "abilities": "星辰诀"},
        {"name": "姜立", "role": "女主", "personality": "温柔聪慧", "abilities": "冰雪之力"},
        {"name": "侯费", "role": "兄弟", "personality": "豪爽直率", "abilities": "大力牛魔拳"},
    ])

    task_data = start_generation(novel_id, total_chapters=10, chapter_length=3000)
    if not task_data:
        print("  ❌ 启动生成失败")
        report["steps"]["single_novel"] = {"error": "start_failed"}
        _save_report(report)
        return

    task_id = task_data.get("task_id", "")
    print(f"  任务ID: {task_id}")

    # 等待 2 章后做第一次断点
    print("  ⏳ 等待 2 章后暂停...")
    time.sleep(30)
    for _ in range(60):
        r = api_get(f"/generator/status/{task_id}")
        if r.status_code == 200:
            d = r.json().get("data", {})
            if d.get("completed_chapters", 0) >= 2:
                break
        time.sleep(5)

    resume_count = 0

    # 第一次断点：暂停 + 恢复
    print("  🔴 断点1: 暂停...")
    if pause_task(task_id):
        resume_count += 1
        print("  ✅ 已暂停，等待 3 秒后恢复...")
        time.sleep(3)
        resume_task(task_id)
        print("  ✅ 已恢复")
    else:
        print("  ⚠️ 暂停失败（可能已完成或状态不匹配），继续等待")

    # 等待 5 章后做第二次断点
    print("  ⏳ 等待 5 章后第二次暂停...")
    for _ in range(120):
        r = api_get(f"/generator/status/{task_id}")
        if r.status_code == 200:
            d = r.json().get("data", {})
            if d.get("completed_chapters", 0) >= 5:
                break
            if d.get("status") in ("completed", "completed_with_issues", "failed"):
                break
        time.sleep(5)

    # 第二次断点
    print("  🔴 断点2: 暂停...")
    if pause_task(task_id):
        resume_count += 1
        print("  ✅ 已暂停，等待 3 秒后恢复...")
        time.sleep(3)
        resume_task(task_id)
        print("  ✅ 已恢复")
    else:
        print("  ⚠️ 暂停失败，继续等待完成")

    # 等待完成
    print("  ⏳ 等待生成完成...")
    final = poll_task(task_id, max_wait=1800)

    single_result = {
        "novel_id": novel_id,
        "task_id": task_id,
        "status": final.get("status", "unknown"),
        "completed_chapters": final.get("completed_chapters", 0),
        "failed_chapters": final.get("failed_chapters", 0),
        "resume_count": resume_count,
        "progress_percent": final.get("progress_percent", 0),
    }
    report["steps"]["single_novel"] = single_result
    print(f"  结果: {json.dumps(single_result, ensure_ascii=False)}")

    # ====== Step 3: 导出 + 发布就绪 ======
    print("\n📤 Step 3: 导出 + 发布就绪检查")
    readiness = check_readiness(novel_id)
    readiness_meta = {}
    if readiness:
        readiness_meta = {
            "passed": readiness.get("passed"),
            "score": readiness.get("score"),
            "blockers": readiness.get("summary", {}).get("blockers", 0),
            "warnings": readiness.get("summary", {}).get("warnings", 0),
        }
        print(f"  发布就绪: passed={readiness_meta['passed']}, score={readiness_meta['score']}, blockers={readiness_meta['blockers']}, warnings={readiness_meta['warnings']}")
    else:
        print("  ⚠️ 发布就绪检查失败")

    export_stats = {}
    for fmt in ["json", "txt", "markdown"]:
        exp = export_novel(novel_id, fmt)
        if exp and exp.get("ready"):
            export_stats[fmt] = "exported"
            print(f"  {fmt} 导出: ✅")
        else:
            export_stats[fmt] = "failed_or_blocked"
            print(f"  {fmt} 导出: ❌")

    report["steps"]["export_readiness"] = {
        "readiness": readiness_meta,
        "export_stats": export_stats,
    }

    # ====== Step 4: 最小批次 2 本 × 3 章 ======
    print("\n📦 Step 4: 最小批次 2 本 × 3 章")
    novel2 = create_novel("M147批次-凡人修仙", "仙侠")
    novel3 = create_novel("M147批次-斗破苍穹", "玄幻")

    if novel2 and novel3:
        nid2 = novel2.get("novel_id") or novel2.get("id", "")
        nid3 = novel3.get("novel_id") or novel3.get("id", "")
        set_characters(nid2, [
            {"name": "韩立", "role": "主角", "personality": "谨慎低调", "abilities": "长春功"},
        ])
        set_characters(nid3, [
            {"name": "萧炎", "role": "主角", "personality": "热血不屈", "abilities": "焚诀"},
        ])

        batch = create_batch("M147最小批次", [
            {"novel_id": nid2, "total_chapters": 3, "chapter_length": 3000, "scale": "short_story"},
            {"novel_id": nid3, "total_chapters": 3, "chapter_length": 3000, "scale": "short_story"},
        ])

        if batch:
            batch_id = batch["batch_id"]
            print(f"  批次ID: {batch_id}")

            if start_batch(batch_id):
                print("  ✅ 批次已启动")
                batch_final = poll_batch(batch_id, max_wait=3600)

                batch_summary = get_readiness_summary(batch_id)

                batch_result = {
                    "batch_id": batch_id,
                    "status": batch_final.get("status", "unknown"),
                    "completed_items": batch_final.get("completed_items", 0),
                    "failed_items": batch_final.get("failed_items", 0),
                    "total_items": batch_final.get("total_items", 0),
                    "readiness_summary": batch_summary,
                }
                report["steps"]["batch"] = batch_result
                print(f"  结果: {json.dumps(batch_result, ensure_ascii=False, default=str)}")
            else:
                print("  ❌ 启动批次失败")
                report["steps"]["batch"] = {"error": "start_failed"}
        else:
            print("  ❌ 创建批次失败")
            report["steps"]["batch"] = {"error": "create_failed"}
    else:
        print("  ❌ 创建批次小说失败")
        report["steps"]["batch"] = {"error": "novel_create_failed"}

    # ====== 完成 ======
    report["completed_at"] = datetime.now(timezone.utc).isoformat()
    _save_report(report)
    print(f"\n✅ 压测完成，报告已保存到 .tmp/m147_report.json")


def _save_report(report):
    path = os.path.join(REPORT_DIR, "m147_report.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2, default=str)
    print(f"  报告已保存: {path}")


if __name__ == "__main__":
    main()