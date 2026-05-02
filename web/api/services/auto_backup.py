"""
自动备份调度器
功能：定时自动备份数据库，智能清理过期备份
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


class AutoBackupScheduler:
    """自动备份调度器"""
    
    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self.settings = self._load_settings()
    
    def _load_settings(self) -> dict:
        """加载自动备份设置"""
        import json

        default_settings = {
            "enabled": True,
            "frequency": "daily",
            "time": "02:00",
            "retention_days": 7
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
        """启动调度器"""
        if not self.settings["enabled"]:
            logger.info("⚠️ 自动备份未启用")
            return
        
        frequency = self.settings["frequency"]
        time_str = self.settings["time"]
        hour, minute = map(int, time_str.split(":"))
        
        # 根据频率设置触发器
        if frequency == "daily":
            trigger = CronTrigger(hour=hour, minute=minute)
            logger.info(f"📅 已设置每日 {time_str} 自动备份")
        elif frequency == "weekly":
            trigger = CronTrigger(day_of_week="mon", hour=hour, minute=minute)
            logger.info(f"📅 已设置每周一 {time_str} 自动备份")
        elif frequency == "monthly":
            trigger = CronTrigger(day=1, hour=hour, minute=minute)
            logger.info(f"📅 已设置每月1日 {time_str} 自动备份")
        else:
            logger.warning(f"⚠️ 未知的备份频率: {frequency}")
            return
        
        # 添加定时任务
        self.scheduler.add_job(
            func=self._perform_backup,
            trigger=trigger,
            id="auto_backup",
            name="自动数据库备份",
            replace_existing=True
        )
        
        # 添加清理任务（每天凌晨3点）
        cleanup_trigger = CronTrigger(hour=3, minute=0)
        self.scheduler.add_job(
            func=self._cleanup_old_backups,
            trigger=cleanup_trigger,
            id="cleanup_backups",
            name="清理过期备份",
            replace_existing=True
        )
        
        self.scheduler.start()
        logger.info("✅ 自动备份调度器已启动")

        try:
            self._perform_backup()
        except Exception as e:
            logger.warning(f"首次备份失败（不影响调度器运行）: {e}")
    
    def stop(self):
        """停止调度器"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("⏹️ 自动备份调度器已停止")
    
    def _perform_backup(self):
        """执行自动备份"""
        try:
            logger.info("🔄 开始自动备份...")
            
            # 生成备份文件名
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"auto_backup_{timestamp}.db"
            
            # 执行备份
            backup_path = backup_database(backup_name)
            
            if backup_path:
                logger.info(f"✅ 自动备份成功: {backup_path}")
                
                # 立即清理过期备份
                self._cleanup_old_backups()
            else:
                logger.error("❌ 自动备份失败")
                
        except Exception as e:
            logger.error(f"❌ 自动备份异常: {e}", exc_info=True)
    
    def _cleanup_old_backups(self):
        """清理过期备份"""
        try:
            retention_days = self.settings["retention_days"]
            cutoff_date = datetime.now() - timedelta(days=retention_days)
            
            logger.info(f"🧹 开始清理 {retention_days} 天前的备份...")
            
            backups = list_backups()
            deleted_count = 0
            
            for backup in backups:
                # 跳过手动创建的备份（不是auto_backup_开头）
                if not backup["filename"].startswith("auto_backup_"):
                    continue
                
                # 解析备份时间
                backup_time = datetime.fromisoformat(backup["created_at"])
                
                # 如果备份早于截止日期，删除它
                if backup_time < cutoff_date:
                    if delete_backup(backup["filename"]):
                        deleted_count += 1
                        logger.info(f"🗑️ 已删除过期备份: {backup['filename']}")
            
            if deleted_count > 0:
                logger.info(f"✅ 清理完成，共删除 {deleted_count} 个过期备份")
            else:
                logger.info("ℹ️ 没有需要清理的过期备份")
                
        except Exception as e:
            logger.error(f"❌ 清理备份异常: {e}", exc_info=True)
    
    def update_settings(self, new_settings: dict):
        """更新设置并重新配置调度器"""
        old_enabled = self.settings["enabled"]
        self.settings.update(new_settings)
        
        # 保存设置
        self._save_settings()
        
        # 如果启用了自动备份，重启调度器
        if self.settings["enabled"] and not old_enabled:
            self.stop()
            self.start()
        elif not self.settings["enabled"] and old_enabled:
            self.stop()
        elif self.settings["enabled"]:
            # 设置变更，重启以应用新配置
            self.stop()
            self.start()
        
        logger.info("✅ 自动备份设置已更新")
    
    def _save_settings(self):
        """保存设置到文件"""
        import json
        
        settings_file = Path("data/auto_backup_settings.json")
        settings_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(settings_file, "w", encoding="utf-8") as f:
            json.dump(self.settings, f, ensure_ascii=False, indent=2)
        
        logger.info(f"💾 自动备份设置已保存到 {settings_file}")


# 全局调度器实例
scheduler = AutoBackupScheduler()


def init_auto_backup():
    """初始化自动备份"""
    scheduler.start()


def shutdown_auto_backup():
    """关闭自动备份"""
    scheduler.stop()
