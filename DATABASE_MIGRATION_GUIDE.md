# 📦 数据库迁移和备份指南

## 📅 版本: v2.1.0 | 更新时间: 2026-04-28

---

## 🎯 核心功能

✅ **直接复制文件夹** - 整个`data/`目录可以直接复制迁移  
✅ **自动备份** - 关键操作前自动备份  
✅ **手动备份** - 随时创建备份  
✅ **一键恢复** - 从备份快速恢复  
✅ **导入导出** - 支持外部数据库文件  

---

## 📁 文件夹结构

```
writ/
├── data/                      # 数据目录（可整体复制）
│   ├── novel_writer.db        # 主数据库文件
│   └── backups/               # 备份目录
│       ├── novel_writer_backup_20260428_120000.db
│       ├── novel_writer_backup_20260428_150000.db
│       └── auto_backup_before_restore.db
├── web/
├── config.py
└── ...
```

**迁移方法**: 
1. 直接复制整个`data/`文件夹到目标位置
2. 确保目标位置的`.env.local`中`DB_DIR`指向正确路径
3. 启动系统即可使用

---

## 🔧 配置说明

### 环境变量配置

在`.env.local`中可以自定义数据库路径：

```env
# 数据库目录（默认为 data/）
DB_DIR=data

# 或者使用绝对路径
# DB_DIR=D:/my_projects/writ_data
```

### 默认路径

如果不配置，系统使用：
- **数据库文件**: `data/novel_writer.db`
- **备份目录**: `data/backups/`

---

## 📋 使用方法

### 方法1: 直接复制文件夹（推荐）

#### 场景A: 备份到U盘/移动硬盘

```bash
# Windows PowerShell
Copy-Item -Path "data" -Destination "D:\backup\data_20260428" -Recurse

# 或使用文件资源管理器
# 1. 右键点击 data 文件夹
# 2. 选择"复制"
# 3. 粘贴到目标位置
```

#### 场景B: 迁移到新电脑

```bash
# 1. 在旧电脑上打包data文件夹
Compress-Archive -Path data -DestinationPath data_backup.zip

# 2. 传输到新电脑（U盘、网盘等）

# 3. 在新电脑上解压
Expand-Archive -Path data_backup.zip -DestinationPath .

# 4. 启动系统
python -m web.main
```

#### 场景C: 团队协作共享

```bash
# 将data文件夹放入Git（注意：SQLite不适合频繁提交）
# 或使用云同步服务（OneDrive、Dropbox等）

# 确保团队成员的.env.local配置相同的路径
DB_DIR=data
```

---

### 方法2: 使用API接口

#### ① 查看数据库信息

```bash
GET /api/database/info

Response:
{
  "success": true,
  "data": {
    "db_path": "data/novel_writer.db",
    "db_exists": true,
    "db_size": 102400,
    "backup_dir": "data/backups",
    "backup_count": 5,
    "tables": ["novels", "chapters", "characters", ...],
    "table_count": 6
  }
}
```

---

#### ② 创建备份

```bash
POST /api/database/backup
Body: {
  "backup_name": "my_backup_20260428.db"  # 可选，默认使用时间戳
}

Response:
{
  "success": true,
  "message": "备份成功",
  "backup_path": "data/backups/my_backup_20260428.db",
  "backup_name": "my_backup_20260428.db"
}
```

---

#### ③ 列出所有备份

```bash
GET /api/database/backups

Response:
{
  "success": true,
  "data": [
    {
      "filename": "my_backup_20260428.db",
      "path": "data/backups/my_backup_20260428.db",
      "size": 102400,
      "created_at": "2026-04-28T12:00:00"
    },
    {
      "filename": "novel_writer_backup_20260427_150000.db",
      "path": "data/backups/novel_writer_backup_20260427_150000.db",
      "size": 98304,
      "created_at": "2026-04-27T15:00:00"
    }
  ],
  "count": 2
}
```

---

#### ④ 从备份恢复

```bash
POST /api/database/restore
Body: {
  "backup_name": "my_backup_20260428.db"
}

Response:
{
  "success": true,
  "message": "数据库已从 my_backup_20260428.db 恢复"
}
```

**注意**: 恢复前会自动备份当前数据库为`auto_backup_before_restore.db`

---

#### ⑤ 删除备份

```bash
DELETE /api/database/backup/my_backup_20260428.db

Response:
{
  "success": true,
  "message": "备份 my_backup_20260428.db 已删除"
}
```

---

#### ⑥ 导出数据库

```bash
POST /api/database/export
Body: {
  "target_path": "D:/exports/my_novel.db"  # 可选，默认导出到当前目录
}

Response:
{
  "success": true,
  "message": "导出成功",
  "export_path": "D:/exports/my_novel.db"
}
```

---

#### ⑦ 导入数据库

**方式A: 从文件路径导入**

```bash
POST /api/database/import
Body: {
  "source_path": "D:/imports/other_novel.db"
}

Response:
{
  "success": true,
  "message": "数据库已从 D:/imports/other_novel.db 导入"
}
```

**方式B: 上传文件导入**

```bash
POST /api/database/import-file
Content-Type: multipart/form-data
File: [选择.db文件]

Response:
{
  "success": true,
  "message": "数据库已从上传文件导入"
}
```

**注意**: 导入前会自动备份当前数据库

---

## 💡 最佳实践

### 1. 定期备份策略

**建议频率**:
- 创作期间: 每天至少1次
- 重要修改后: 立即备份
- 每周: 清理旧备份，保留最近7天

**自动化脚本示例** (PowerShell):

```powershell
# backup_daily.ps1
$date = Get-Date -Format "yyyyMMdd"
$backupName = "daily_backup_$date.db"

Invoke-RestMethod -Uri "http://localhost:8000/api/database/backup" `
  -Method POST `
  -ContentType "application/json" `
  -Body (@{backup_name=$backupName} | ConvertTo-Json)

Write-Host "✅ 每日备份完成: $backupName"
```

**设置定时任务**:
```powershell
# 每天凌晨2点执行备份
Register-ScheduledTask -TaskName "NovelDBBackup" `
  -Trigger (New-ScheduledTaskTrigger -Daily -At 2am) `
  -Action (New-ScheduledTaskAction -Execute "PowerShell.exe" `
    -Argument "-File C:\writ\backup_daily.ps1")
```

---

### 2. 迁移检查清单

迁移到其他电脑前，确保：

- [ ] 备份当前数据库
- [ ] 记录`.env.local`中的配置
- [ ] 确认目标电脑有相同的Python环境
- [ ] 测试备份文件的完整性

**验证备份完整性**:

```bash
# 1. 获取原数据库信息
GET /api/database/info

# 2. 恢复备份
POST /api/database/restore
Body: {"backup_name": "xxx.db"}

# 3. 再次获取信息，对比table_count和db_size
GET /api/database/info
```

---

### 3. 多项目管理

如果有多个小说项目，可以使用不同的数据库：

```env
# 项目1: .env.project1
DB_DIR=data/project1

# 项目2: .env.project2
DB_DIR=data/project2
```

**切换项目**:
```bash
# Windows
set DB_DIR=data/project1
python -m web.main

# 或创建不同的启动脚本
# start_project1.bat
set DB_DIR=data/project1
python -m web.main
```

---

### 4. 云同步注意事项

如果使用OneDrive/Dropbox等同步`data/`文件夹：

⚠️ **风险**:
- SQLite在写入时可能产生冲突
- 多设备同时访问会导致数据损坏

✅ **解决方案**:
1. **只在一台设备上写入**，其他设备只读
2. **使用备份文件同步**，而非实时数据库
3. **关闭同步后再操作数据库**

**推荐做法**:
```bash
# 1. 暂停云同步
# 2. 进行创作和修改
# 3. 创建备份
POST /api/database/backup

# 4. 恢复云同步
# 5. 让备份文件同步到云端
```

---

## 🔍 故障排查

### 问题1: 数据库文件不存在

**症状**:
```
FileNotFoundError: 数据库文件不存在: data/novel_writer.db
```

**解决**:
```bash
# 1. 检查data目录是否存在
ls data/

# 2. 如果不存在，重新初始化
python -c "from web.database import init_db; init_db()"

# 3. 如果有备份，从备份恢复
POST /api/database/restore
Body: {"backup_name": "xxx.db"}
```

---

### 问题2: 备份恢复失败

**症状**:
```
❌ 数据库恢复失败: [Errno 13] Permission denied
```

**解决**:
```bash
# 1. 确保后端服务已停止
# 2. 检查文件权限
icacls data\novel_writer.db

# 3. 以管理员身份运行恢复
# 4. 或手动复制备份文件
Copy-Item data\backups\xxx.db data\novel_writer.db -Force
```

---

### 问题3: 导入后数据丢失

**原因**: 导入了错误的数据库文件

**解决**:
```bash
# 1. 检查自动备份
GET /api/database/backups

# 2. 恢复到导入前的状态
POST /api/database/restore
Body: {"backup_name": "auto_backup_before_import.db"}

# 3. 确认正确的源文件后重新导入
```

---

### 问题4: 数据库锁定

**症状**:
```
sqlite3.OperationalError: database is locked
```

**解决**:
```bash
# 1. 确保没有其他进程访问数据库
# 2. 重启后端服务
# 3. 检查是否有未关闭的连接

# 如果是开发环境，确保没有多个终端同时运行
Get-Process python | Stop-Process
python -m web.main
```

---

## 📊 数据库表结构

### 主要表

| 表名 | 用途 | 关键字段 |
|------|------|----------|
| **novels** | 小说基本信息 | id, title, author, genre |
| **chapters** | 章节内容 | id, novel_id, chapter_number, content |
| **characters** | 角色档案 | id, novel_id, name, personality |
| **references** | 参考小说库 | id, title, plot_types, summary |
| **novel_memory** | 记忆系统 | novel_id, memory_type, memory_data |
| **api_config** | API配置 | provider, api_key, api_base |

### 外键关系

```
novels (1) ──→ (N) chapters
novels (1) ──→ (N) characters
novels (1) ──→ (N) novel_memory
```

---

## 🚀 快速开始

### 场景1: 首次使用

```bash
# 1. 启动系统（自动创建数据库）
python -m web.main

# 2. 创建第一个备份
POST /api/database/backup

# 3. 开始创作
```

---

### 场景2: 从备份恢复

```bash
# 1. 查看可用备份
GET /api/database/backups

# 2. 选择备份恢复
POST /api/database/restore
Body: {"backup_name": "chosen_backup.db"}

# 3. 验证数据
GET /api/novels/
```

---

### 场景3: 迁移到新电脑

```bash
# 旧电脑
# 1. 创建备份
POST /api/database/backup
Body: {"backup_name": "migration_backup.db"}

# 2. 复制data文件夹到U盘
Copy-Item data D:\USB\writ_data -Recurse

# 新电脑
# 3. 从U盘复制data文件夹
Copy-Item D:\USB\writ_data .\data -Recurse

# 4. 启动系统
python -m web.main

# 5. 验证数据
GET /api/database/info
```

---

## 📝 总结

### ✅ 优势

1. **简单直观** - 直接复制文件夹即可
2. **安全可靠** - 自动备份机制
3. **灵活便携** - 支持多种迁移方式
4. **易于管理** - 完整的API接口

### ⚠️ 注意事项

1. 定期备份，避免数据丢失
2. 云同步时注意冲突问题
3. 迁移前验证备份完整性
4. 保持.env配置一致

---

**🩸💀 数据安全，创作无忧！** ✨

*如有问题，请查看详细文档或联系技术支持*
