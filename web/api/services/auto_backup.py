"""
自动备份调度器
功能：定时自动备份数据库，智能清理过期备份
修复：启动时不再自动备份、限制最大备份数量、每次备份后立即清理
"""
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime, timedelta
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from web.database import backup_database, list_backups, delete_backup, BACKUP_DIR

logger = logging.getLogger(__name__)

MAX_AUTO_BACKUPS = 5


class AutoBackupScheduler:

    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self.settings = self._load_settings()

    def _load_settings(self) -> dict:
        import json

        default_settings = {
            "enabled": True,
            "frequency": "daily",
            "time": "02:00",
            "retention_days": 7,
            "max_backups": MAX_AUTO_BACKUPS,
        }

        settings_file = Path("data/auto_backup_settings.json")
        if settings_file.exists():
            try:
                with open(settings_file, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                default_settings.update(saved)
            except Exception as e:
                logger.warning(f"加载备份设置失败，使用默认值: {e}")

        return default_settings

    def start(self):
        if not self.settings["enabled"]:
            logger.info("自动备份未启用")
            return

        frequency = self.settings["frequency"]
        time_str = self.settings["time"]
        hour, minute = map(int, time_str.split(":"))

        if frequency == "daily":
            trigger = CronTrigger(hour=hour, minute=minute)
            logger.info(f"已设置每日 {time_str} 自动备份")
        elif frequency == "weekly":
            trigger = CronTrigger(day_of_week="mon", hour=hour, minute=minute)
            logger.info(f"已设置每周一 {time_str} 自动备份")
        elif frequency == "monthly":
            trigger = CronTrigger(day=1, hour=hour, minute=minute)
            logger.info(f"已设置每月1日 {time_str} 自动备份")
        else:
            logger.warning(f"未知的备份频率: {frequency}")
            return

        self.scheduler.add_job(
            func=self._perform_backup,
            trigger=trigger,
            id="auto_backup",
            name="自动数据库备份",
            replace_existing=True,
        )

        cleanup_trigger = CronTrigger(hour=3, minute=0)
        self.scheduler.add_job(
            func=self._cleanup_old_backups,
            trigger=cleanup_trigger,
            id="cleanup_backups",
            name="清理过期备份",
            replace_existing=True,
        )

        self.scheduler.start()
        logger.info("自动备份调度器已启动（不会在启动时立即备份）")

    def stop(self):
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("自动备份调度器已停止")

    def _perform_backup(self):
        try:
            logger.info("开始自动备份...")

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"auto_backup_{timestamp}.db"

            backup_path = backup_database(backup_name)

            if backup_path:
                logger.info(f"自动备份成功: {backup_path}")
                self._cleanup_old_backups()
            else:
                logger.error("自动备份失败")

        except Exception as e:
            logger.error(f"自动备份异常: {e}", exc_info=True)

    def _cleanup_old_backups(self):
        try:
            retention_days = self.settings.get("retention_days", 7)
            max_backups = self.settings.get("max_backups", MAX_AUTO_BACKUPS)
            cutoff_date = datetime.now() - timedelta(days=retention_days)

            backups = list_backups()
            auto_backups = []
            for backup in backups:
                if not backup["filename"].startswith("auto_backup_"):
                    continue
                try:
                    backup_time = datetime.fromisoformat(backup["created_at"])
                    auto_backups.append((backup, backup_time))
                except (ValueError, TypeError):
                    auto_backups.append((backup, datetime.min))

            auto_backups.sort(key=lambda x: x[1])

            deleted_count = 0

            for backup, backup_time in auto_backups:
                if backup_time < cutoff_date:
                    if delete_backup(backup["filename"]):
                        deleted_count += 1
                        logger.info(f"已删除过期备份: {backup['filename']}")

            backups_after = list_backups()
            auto_remaining = [b for b in backups_after if b["filename"].startswith("auto_backup_")]
            auto_remaining.sort(key=lambda b: b.get("created_at", ""))

            while len(auto_remaining) > max_backups:
                oldest = auto_remaining.pop(0)
                if delete_backup(oldest["filename"]):
                    deleted_count += 1
                    logger.info(f"已删除超量备份: {oldest['filename']}")

            if deleted_count > 0:
                logger.info(f"清理完成，共删除 {deleted_count} 个备份")
            else:
                logger.info("没有需要清理的备份")

        except Exception as e:
            logger.error(f"清理备份异常: {e}", exc_info=True)

    def update_settings(self, new_settings: dict):
        old_enabled = self.settings["enabled"]
        self.settings.update(new_settings)
        self._save_settings()

        if self.settings["enabled"] and not old_enabled:
            self.stop()
            self.start()
        elif not self.settings["enabled"] and old_enabled:
            self.stop()
        elif self.settings["enabled"]:
            self.stop()
            self.start()

        logger.info("自动备份设置已更新")

    def _save_settings(self):
        import json

        settings_file = Path("data/auto_backup_settings.json")
        settings_file.parent.mkdir(parents=True, exist_ok=True)

        with open(settings_file, "w", encoding="utf-8") as f:
            json.dump(self.settings, f, ensure_ascii=False, indent=2)

        logger.info(f"自动备份设置已保存到 {settings_file}")


scheduler = AutoBackupScheduler()


def init_auto_backup():
    scheduler.start()


def shutdown_auto_backup():
    scheduler.stop()
