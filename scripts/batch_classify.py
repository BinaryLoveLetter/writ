import sys
import os
import time
import logging
from pathlib import Path

_project_root = Path(__file__).resolve().parent.parent
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

from web.database import get_connection
from web.api.services.reference_search import infer_genre, GENRE_TAXONOMY


def batch_classify(batch_size=500, dry_run=False):
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute(
            'SELECT COUNT(*) FROM "references" WHERE plot_types IS NULL OR plot_types = "" OR plot_types = "其他"'
        )
        total = cursor.fetchone()[0]
        logger.info(f"待分类参考小说: {total} 部")

        if total == 0:
            logger.info("无需分类")
            return

        processed = 0
        updated = 0
        start_time = time.time()

        cursor.execute(
            'SELECT id, title, preview FROM "references" WHERE plot_types IS NULL OR plot_types = "" OR plot_types = "其他" LIMIT ?',
            (batch_size,)
        )
        rows = cursor.fetchall()

        for row in rows:
            ref_id = row['id']
            title = row['title'] or ''
            preview = row['preview'] or ''

            if not preview and not title:
                continue

            primary, plot_types = infer_genre(preview, title)

            if plot_types and plot_types != "其他":
                if not dry_run:
                    cursor.execute(
                        'UPDATE "references" SET plot_types = ? WHERE id = ?',
                        (plot_types, ref_id)
                    )
                updated += 1

            processed += 1
            if processed % 100 == 0:
                elapsed = time.time() - start_time
                speed = processed / elapsed if elapsed > 0 else 0
                logger.info(f"进度: {processed}/{len(rows)} (更新: {updated}, 速度: {speed:.0f}条/秒)")

    elapsed = time.time() - start_time
    logger.info(f"分类完成: 处理 {processed} 条, 更新 {updated} 条, 耗时 {elapsed:.1f}s")

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            'SELECT plot_types, COUNT(*) as cnt FROM "references" GROUP BY plot_types ORDER BY cnt DESC LIMIT 20'
        )
        logger.info("题材分布 (Top 20):")
        for row in cursor.fetchall():
            logger.info(f"  {row['plot_types'] or '(空)'}: {row['cnt']}")

        cursor.execute(
            'SELECT COUNT(*) FROM "references" WHERE plot_types IS NULL OR plot_types = "" OR plot_types = "其他"'
        )
        remaining = cursor.fetchone()[0]
        logger.info(f"剩余未分类: {remaining} 部")


if __name__ == "__main__":
    dry_run = "--dry-run" in sys.argv
    batch_classify(batch_size=10000, dry_run=dry_run)
