"""
数据库备份脚本 — 使用 SQLite VACUUM INTO 实现安全备份

用法:
    python scripts/backup_db.py                    # 自动命名备份
    python scripts/backup_db.py -n my_backup       # 指定备份名
    python scripts/backup_db.py --list             # 列出已有备份
"""
import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from web.database import backup_database, DB_DIR, BACKUP_DIR, DB_PATH


def list_backups():
    if not BACKUP_DIR.exists():
        print("备份目录不存在，尚无备份。")
        return
    backups = sorted(BACKUP_DIR.glob("*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not backups:
        print("尚无备份文件。")
        return
    print(f"备份目录: {BACKUP_DIR}")
    print(f"{'文件名':<40} {'大小':>10} {'修改时间'}")
    print("-" * 70)
    for b in backups[:20]:
        size_mb = b.stat().st_size / (1024 * 1024)
        mtime = b.stat().st_mtime
        from datetime import datetime
        mt_str = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
        print(f"{b.name:<40} {size_mb:>8.1f}MB {mt_str}")


def main():
    parser = argparse.ArgumentParser(description="天章云锦数据库备份")
    parser.add_argument("-n", "--name", help="备份名称（不含扩展名）")
    parser.add_argument("--list", action="store_true", help="列出已有备份")
    args = parser.parse_args()

    if args.list:
        list_backups()
        return

    if not DB_PATH.exists():
        print(f"错误: 数据库不存在 ({DB_PATH})")
        sys.exit(1)

    print(f"数据库: {DB_PATH}")
    print(f"大小: {DB_PATH.stat().st_size / (1024*1024):.1f}MB")

    backup_path = backup_database(args.name)
    print(f"备份完成: {backup_path}")
    print(f"备份大小: {backup_path.stat().st_size / (1024*1024):.1f}MB")


if __name__ == "__main__":
    main()
