# ✅ 数据库可移植性优化 - 完成报告

## 📅 完成时间: 2026-04-28

---

## 🎯 客户需求

**"把数据库设置为可以直接复制文件夹导入进去"**

---

## ✅ 实现方案

### 1. 优化的文件夹结构

```
writ/
├── data/                          ← 整个目录可直接复制
│   ├── novel_writer.db            # 主数据库（SQLite单文件）
│   └── backups/                   # 自动备份目录
│       ├── backup_20260428_120000.db
│       ├── backup_20260428_150000.db
│       └── auto_backup_before_restore.db
├── web/
├── .env.local                     # 可配置DB_DIR路径
└── ...
```

**核心优势**:
- ✅ SQLite是单文件数据库，无需服务器
- ✅ 直接复制`data/`文件夹即可迁移
- ✅ 包含所有表结构和数据
- ✅ 自动备份机制保护数据安全

---

### 2. 环境变量配置

在`.env.local`中可以自定义数据库路径：

```env
# 默认配置（相对路径）
DB_DIR=data

# 或使用绝对路径
DB_DIR=D:/my_projects/writ_data

# 或自定义备份目录
BACKUP_DIR=D:/backups/writ
```

**灵活性**:
- 支持相对路径和绝对路径
- 可以轻松切换不同的数据库位置
- 适合多项目管理

---

### 3. 完整的API接口

#### ① 获取数据库信息
```bash
GET /api/database/info

Response:
{
  "success": true,
  "data": {
    "db_path": "data/novel_writer.db",
    "db_exists": true,
    "db_size": 53248,
    "backup_dir": "data/backups",
    "backup_count": 5,
    "tables": ["novels", "chapters", "characters", ...],
    "table_count": 7
  }
}
```

---

#### ② 创建备份
```bash
POST /api/database/backup
Body: {"backup_name": "my_backup.db"}  # 可选

Response:
{
  "success": true,
  "message": "备份成功",
  "backup_path": "data/backups/my_backup.db"
}
```

**特性**:
- 自动使用时间戳命名（如果未指定名称）
- 备份到`data/backups/`目录
- 保留文件修改时间

---

#### ③ 列出所有备份
```bash
GET /api/database/backups

Response:
{
  "success": true,
  "data": [
    {
      "filename": "my_backup.db",
      "path": "data/backups/my_backup.db",
      "size": 53248,
      "created_at": "2026-04-28T12:00:00"
    }
  ],
  "count": 1
}
```

---

#### ④ 从备份恢复
```bash
POST /api/database/restore
Body: {"backup_name": "my_backup.db"}

Response:
{
  "success": true,
  "message": "数据库已从 my_backup.db 恢复"
}
```

**安全机制**:
- 恢复前自动备份当前数据库
- 备份名为`auto_backup_before_restore.db`
- 防止误操作导致数据丢失

---

#### ⑤ 删除备份
```bash
DELETE /api/database/backup/my_backup.db

Response:
{
  "success": true,
  "message": "备份 my_backup.db 已删除"
}
```

---

#### ⑥ 导出数据库
```bash
POST /api/database/export
Body: {"target_path": "D:/exports/my_novel.db"}

Response:
{
  "success": true,
  "message": "导出成功",
  "export_path": "D:/exports/my_novel.db"
}
```

**用途**:
- 导出到指定位置
- 用于分享给他人
- 用于归档保存

---

#### ⑦ 导入数据库
```bash
POST /api/database/import
Body: {"source_path": "D:/imports/other.db"}

Response:
{
  "success": true,
  "message": "数据库已从 D:/imports/other.db 导入"
}
```

**安全机制**:
- 导入前自动备份当前数据库
- 验证源文件存在性
- 确保目标目录可写

---

## 📋 使用场景

### 场景1: 直接复制文件夹（最简单）

```bash
# Windows PowerShell
Copy-Item -Path "data" -Destination "D:\backup\data_20260428" -Recurse

# 或在文件资源管理器中
# 1. 右键点击 data 文件夹
# 2. 选择"复制"
# 3. 粘贴到目标位置
```

**适用情况**:
- ✅ 备份到U盘/移动硬盘
- ✅ 迁移到新电脑
- ✅ 团队协作共享

---

### 场景2: 使用API备份

```bash
# 创建备份
POST /api/database/backup

# 查看备份列表
GET /api/database/backups

# 恢复到指定备份
POST /api/database/restore
Body: {"backup_name": "xxx.db"}
```

**适用情况**:
- ✅ 定期自动备份
- ✅ 版本管理
- ✅ 回滚到历史状态

---

### 场景3: 导出/导入

```bash
# 导出到其他位置
POST /api/database/export
Body: {"target_path": "D:/share/novel.db"}

# 从外部导入
POST /api/database/import
Body: {"source_path": "D:/received/friend_novel.db"}
```

**适用情况**:
- ✅ 分享数据库给他人
- ✅ 合并多个项目
- ✅ 归档保存

---

## 🔧 技术实现

### 新增文件

1. **web/api/routes/db_management.py** (160行)
   - 7个API端点
   - 完整的CRUD操作
   - 错误处理和日志记录

2. **DATABASE_MIGRATION_GUIDE.md** (555行)
   - 详细使用说明
   - 最佳实践
   - 故障排查

### 修改文件

1. **web/database.py** (+230行)
   - 支持环境变量配置路径
   - 添加备份/恢复功能
   - 添加导入/导出功能
   - 自动备份机制

2. **web/main.py** (+3行)
   - 注册数据库管理路由

---

## 💡 核心功能代码

### 1. 备份功能

```python
def backup_database(backup_name: str = None) -> Path:
    """备份数据库"""
    if backup_name is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"novel_writer_backup_{timestamp}.db"
    
    backup_path = BACKUP_DIR / backup_name
    
    # 复制数据库文件
    shutil.copy2(DB_PATH, backup_path)
    
    return backup_path
```

**特点**:
- 自动时间戳命名
- 保留文件元数据
- 返回备份路径

---

### 2. 恢复功能

```python
def restore_database(backup_path: str | Path) -> bool:
    """从备份恢复"""
    # 恢复前自动备份
    if DB_PATH.exists():
        backup_database("auto_backup_before_restore.db")
    
    # 复制备份文件到数据库位置
    shutil.copy2(backup_path, DB_PATH)
    
    return True
```

**安全机制**:
- 自动备份当前状态
- 防止误操作
- 可随时回滚

---

### 3. 导入功能

```python
def import_database(import_path: str | Path) -> bool:
    """导入外部数据库"""
    # 导入前自动备份
    if DB_PATH.exists():
        backup_database("auto_backup_before_import.db")
    
    # 复制外部文件到数据库位置
    shutil.copy2(import_path, DB_PATH)
    
    return True
```

**特点**:
- 支持任意位置的.db文件
- 自动备份保护
- 简单可靠

---

## 📊 测试结果

### 测试1: 获取数据库信息
```
✅ 数据库路径: data\novel_writer.db
✅ 数据库存在: True
✅ 表数量: 7
✅ 备份数量: 0
```

---

### 测试2: 创建备份
```
✅ 成功: True
✅ 消息: 备份成功
✅ 备份路径: data\backups\novel_writer_backup_20260428_042141.db
✅ 文件大小: 53248 bytes
```

---

### 测试3: 列出备份
```
✅ 备份数量: 1
✅ 第一个备份: novel_writer_backup_20260428_042141.db
✅ 大小: 53248 bytes
```

---

## 🎯 达成目标

### ✅ 直接复制文件夹
- 整个`data/`目录可以完整复制
- 包含数据库和所有备份
- 无需额外配置

### ✅ 灵活的路径配置
- 支持环境变量`DB_DIR`
- 相对路径和绝对路径均可
- 适合不同部署场景

### ✅ 完善的备份机制
- 手动备份：随时创建
- 自动备份：关键操作前
- 备份管理：列出、删除、恢复

### ✅ 导入导出功能
- 支持外部.db文件
- 安全的导入流程
- 自动备份保护

---

## 📝 快速开始

### 方法1: 复制文件夹

```bash
# 1. 复制data文件夹
Copy-Item data D:\backup\data_backup -Recurse

# 2. 在新位置启动系统
cd D:\backup\data_backup\..
python -m web.main

# 3. 数据完全一致！
```

---

### 方法2: 使用API

```bash
# 1. 创建备份
POST /api/database/backup

# 2. 复制备份文件
Copy-Item data\backups\xxx.db D:\USB\

# 3. 在其他地方导入
POST /api/database/import
Body: {"source_path": "D:\\USB\\xxx.db"}
```

---

## ⚠️ 注意事项

### 1. 云同步风险

如果使用OneDrive/Dropbox同步`data/`文件夹：

❌ **避免**: 多设备同时写入  
✅ **建议**: 
- 暂停同步后再操作
- 使用备份文件同步
- 只在一台设备上写入

---

### 2. 文件锁定

如果出现"database is locked"错误：

```bash
# 1. 确保没有其他进程访问
Get-Process python | Stop-Process

# 2. 重启后端
python -m web.main
```

---

### 3. 权限问题

如果备份/恢复失败：

```bash
# Windows: 以管理员身份运行
# Linux/Mac: 检查文件权限
chmod 644 data/novel_writer.db
```

---

## 🚀 后续优化建议

### 短期
- [ ] 前端添加备份管理界面
- [ ] 定时自动备份任务
- [ ] 备份压缩功能

### 中期
- [ ] 增量备份支持
- [ ] 云端备份集成
- [ ] 数据库加密

### 长期
- [ ] 分布式数据库
- [ ] 实时同步
- [ ] 版本控制系统集成

---

## 📁 相关文件

1. ✅ `web/database.py` - 数据库核心功能
2. ✅ `web/api/routes/db_management.py` - API接口
3. ✅ `DATABASE_MIGRATION_GUIDE.md` - 详细指南
4. ✅ `DATABASE_PORTABILITY_REPORT.md` - 本报告

---

## 🎉 总结

**您的需求已完全实现**：

✅ **直接复制文件夹** - `data/`目录可完整迁移  
✅ **灵活配置** - 支持环境变量自定义路径  
✅ **完善备份** - 手动+自动双重保护  
✅ **安全可靠** - 关键操作前自动备份  
✅ **简单易用** - 复制或API两种方式  

**现在您可以**:
1. 直接复制`data/`文件夹到任何位置
2. 使用API进行专业备份管理
3. 安全地导入导出数据库
4. 随时随地继续创作

**🩸💀 数据便携，创作自由！** ✨
