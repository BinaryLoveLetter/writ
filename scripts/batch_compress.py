"""批量压缩参考小说全文

对已分析完成的参考小说执行gzip压缩，节省约70%磁盘空间。
运行方式：python scripts/batch_compress.py [--policy compress|purge] [--dry-run]
"""
import sys
import os
import time
from pathlib import Path

_project_root = Path(__file__).resolve().parent.parent
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

from web.database import fetch_all
from web.api.services.ref_storage import apply_storage_policy, get_storage_stats


def main():
    import argparse
    parser = argparse.ArgumentParser(description='批量压缩参考小说全文')
    parser.add_argument('--policy', default='compress', choices=['compress', 'purge'],
                        help='存储策略：compress(压缩) 或 purge(删除全文)')
    parser.add_argument('--dry-run', action='store_true', help='仅统计，不执行')
    parser.add_argument('--batch-size', type=int, default=500, help='每批处理数量')
    args = parser.parse_args()

    stats_before = get_storage_stats()
    print(f"=== 压缩前存储统计 ===")
    print(f"  总数: {stats_before['total_count']}")
    print(f"  未压缩文件: {stats_before['file_count']}")
    print(f"  已压缩: {stats_before['compressed_count']}")
    print(f"  总大小: {stats_before['total_size_mb']} MB")
    print()

    refs = fetch_all(
        'SELECT id, title, storage_type, analysis_status, storage_path FROM "references" '
        'WHERE storage_type = "file" AND storage_path IS NOT NULL AND storage_path != ""'
    )

    already_compressed = 0
    to_process = []
    for ref in refs:
        from pathlib import Path
        path = Path(ref['storage_path'])
        gz_path = path.parent / "full_text.txt.gz"
        if gz_path.exists():
            already_compressed += 1
            continue
        if path.exists():
            to_process.append(ref)

    print(f"storage_type=file 且有存储路径: {len(refs)}")
    print(f"已压缩（跳过）: {already_compressed}")
    print(f"待处理: {len(to_process)}")
    print()

    if args.dry_run:
        print("[DRY-RUN] 仅统计，不执行压缩")
        return

    if not to_process:
        print("无需处理，所有文件已压缩")
        return

    processed = 0
    failed = 0
    start_time = time.time()

    for i, ref in enumerate(to_process):
        try:
            apply_storage_policy(ref['id'], args.policy)
            processed += 1
        except Exception as e:
            failed += 1
            if failed <= 10:
                print(f"  ❌ 失败 {ref['id']}: {e}")

        if (i + 1) % args.batch_size == 0:
            elapsed = time.time() - start_time
            rate = (i + 1) / elapsed if elapsed > 0 else 0
            print(f"  进度: {i+1}/{len(to_process)} ({rate:.0f} 条/秒)")

    elapsed = time.time() - start_time
    print()
    print(f"=== 压缩完成 ===")
    print(f"  成功: {processed}")
    print(f"  失败: {failed}")
    print(f"  耗时: {elapsed:.1f} 秒")

    stats_after = get_storage_stats()
    print()
    print(f"=== 压缩后存储统计 ===")
    print(f"  未压缩文件: {stats_after['file_count']}")
    print(f"  已压缩: {stats_after['compressed_count']}")
    print(f"  总大小: {stats_after['total_size_mb']} MB")
    saved = stats_before['total_size_mb'] - stats_after['total_size_mb']
    if saved > 0:
        print(f"  节省空间: {saved:.1f} MB ({saved/stats_before['total_size_mb']*100:.0f}%)")


if __name__ == '__main__':
    main()
