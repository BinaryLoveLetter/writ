"""
数据库恢复脚本 — 从备份恢复数据库

用法:
    python scripts/restore_db.py <备份文件名>        # 从备份恢复
    python scripts/restore_db.py <备份文件名> --force # 跳过确认
"""
import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from web.database import restore_database, DB_DIR, BACKUP_DIR, DB_PATH


def main():
    parser = argparse.ArgumentParser(description="天章云锦数据库恢复")
    parser.add_argument("backup", help="备份文件名（在backups目录下）")
    parser.add_argument("--force", action="store_true", help="跳过确认提示")
    args = parser.parse_args()

    backup_path = BACKUP_DIR / args.backup
    if not backup_path.exists():
        print(f"错误: 备份文件不存在 ({backup_path})")
        available = sorted(BACKUP_DIR.glob("*.db")) if BACKUP_DIR.exists() else []
        if available:
            print("可用备份:")
            for b in available[-10:]:
                print(f"  {b.name}")
        sys.exit(1)

    print(f"备份文件: {backup_path}")
    print(f"备份大小: {backup_path.stat().st_size / (1024*1024):.1f}MB")
    if DB_PATH.exists():
        print(f"当前数据库: {DB_PATH} ({DB_PATH.stat().st_size / (1024*1024):.1f}MB)")
    else:
        print("当前数据库不存在，将创建新数据库。")

    if not args.force:
        confirm = input("确认恢复？当前数据库将被覆盖。(y/N) ").strip().lower()
        if confirm != "y":
            print("已取消。")
            return

    result = restore_database(backup_path, return_details=True)
    if isinstance(result, dict) and result.get("success"):
        print("恢复成功！")
    else:
        print(f"恢复失败: {result}")
        sys.exit(1)


if __name__ == "__main__":
    main()
