# 快速开始指南

## 5分钟上手自动化网文写作系统

### 步骤1：安装依赖

**Windows用户：**
```bash
install.bat
```

**Linux/macOS用户：**
```bash
chmod +x install.sh
./install.sh
```

或者手动安装：
```bash
python -m venv venv
# Windows: venv\Scripts\activate
# Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
```

### 步骤2：配置API密钥

复制配置文件：
```bash
cp .env.example .env.local
```

编辑 `.env.local`，填入您的API密钥：

**使用OpenAI：**
```ini
LLM_PROVIDER=openai
LLM_API_KEY=<your-openai-api-key>
LLM_MODEL=gpt-4
```

**使用Claude：**
```ini
LLM_PROVIDER=anthropic
LLM_API_KEY=<your-claude-api-key>
LLM_MODEL=claude-3-opus-20240229
```

**使用DeepSeek：**
```ini
LLM_PROVIDER=deepseek
LLM_API_KEY=<your-deepseek-api-key>
LLM_MODEL=deepseek-chat
```

### 步骤3：创建小说

运行初始化命令：
```bash
python main.py init \
    --genre "玄幻" \
    --theme "重生复仇" \
    --settings "主角前世被兄弟背叛，重生回到十年前获得神秘系统"
```

系统将自动生成：
- ✅ 世界观设定
- ✅ 主要人物（主角、配角、反派）
- ✅ 50章详细大纲

### 步骤4：生成章节

生成下一章：
```bash
python main.py generate next
```

批量生成10章：
```bash
python main.py generate batch --count 10
```

### 步骤5：查看和导出

查看小说状态：
```bash
python main.py show status
```

查看人物列表：
```bash
python main.py show characters
```

阅读第1章：
```bash
python main.py read chapter --number 1
```

导出为TXT：
```bash
python main.py export txt
```

## 常用命令速查

```bash
# 初始化
python main.py init --genre "仙侠" --theme "凡人修仙"

# 生成
python main.py generate next              # 下一章
python main.py generate batch --count 5   # 批量5章

# 修订
python main.py revise chapter --number 3 --instruction "增加战斗描写"

# 查看
python main.py show status                # 状态
python main.py show characters            # 人物
python main.py read chapter --number 1    # 阅读

# 导出
python main.py export txt                 # TXT格式
python main.py export markdown            # Markdown格式

# 帮助
python main.py --help                     # 总帮助
python main.py init --help                # 命令帮助
```

## 第一个小说示例

让我们创建一个完整的示例：

```bash
# 1. 初始化
python main.py init \
    --genre "都市" \
    --theme "异能觉醒" \
    --settings "主角是普通大学生，意外觉醒读取人心的异能"

# 2. 生成前3章
python main.py generate batch --count 3

# 3. 查看状态
python main.py show status

# 4. 阅读第1章
python main.py read chapter --number 1

# 5. 如果满意，继续生成
python main.py generate batch --count 7

# 6. 导出
python main.py export txt --output "我的都市小说.txt"
```

## 常见问题

### Q: API调用失败？

检查：
1. API密钥是否正确
2. 网络连接是否正常
3. 账户余额是否充足

查看日志：
```bash
cat logs/app.log
```

### Q: 生成速度慢？

这是正常现象，每章需要：
- 一致性检查：5-10秒
- 内容生成：30-60秒
- 标题生成：5-10秒

总计约1-2分钟/章

### Q: 如何获得更好的质量？

1. **详细的初始设定**：在`--settings`中提供更多背景
2. **选择高端模型**：GPT-4、Claude-3效果更好
3. **及时修订**：发现问题立即用`revise`修正

### Q: 可以中断批量生成吗？

可以，按`Ctrl+C`中断。下次继续时会从上次进度继续。

## 进阶技巧

### 1. 分卷生成

```bash
# 先生成前10章
python main.py generate batch --count 10

# 审阅后继续
python main.py generate batch --count 10
```

### 2. 重点章节精修

```bash
# 生成第5章
python main.py generate chapter --number 5

# 如果不满意，修订
python main.py revise chapter \
    --number 5 \
    --instruction "增加主角内心挣扎的描写，让情感更丰富"
```

### 3. 定期检查一致性

```bash
# 每10章检查一次
python main.py check consistency
```

### 4. 备份数据

```bash
# 定期备份data目录
cp -r data data_backup_$(date +%Y%m%d)
```

## 下一步

- 阅读完整文档：[README.md](README.md)
- 查看项目规则：[PROJECT_RULES.md](PROJECT_RULES.md)
- 探索更多命令：`python main.py --help`

---

**祝您创作愉快！📚✨**
