# 自动化网文写作系统 (Auto Novel Writer)

一个基于大语言模型的完整自动化网文创作工具，能够根据用户输入的题材、设定、世界观等信息，自动生成高质量的网络小说。

## 产品方向

当前主产品入口是 **Web 前端 + FastAPI 后端**。后续新写作能力、任务控制、发布检查和自动化闭环优先在 Web/API 中实现。

- `web/`：主产品，持续维护。
- `scripts/`：自动化、测试、部署和验收工具，持续维护。
- `main.py` 旧 CLI：legacy/维护模式，保留已有能力，不再作为新功能主入口。

## ✨ 功能特性

- 🎯 **智能初始化**：根据题材和主题自动生成世界观、人物卡、关系网
- 📝 **详细大纲规划**：生成50-100章的详细分卷大纲，包含每章关键情节点
- ✍️ **高质量章节写作**：每章3000-5000字，符合中文网文阅读习惯
- 🔍 **一致性检查**：自动检查人物设定、世界观、事件连贯性
- 💾 **记忆管理**：维护长期记忆库，保证前后文连贯
- 🔄 **灵活修订**：支持单章修订、标题重新生成
- 📤 **多种导出格式**：支持TXT、Markdown格式导出
- 🌐 **多LLM提供商支持**：兼容OpenAI、Claude、DeepSeek、Qwen、Gemini等
- 🖥️ **Web 工作台**：任务中心、断点恢复、发布就绪检查和浏览器端编辑体验

## 📖 创作工作台指南

- [创作工作台使用说明](创作工作台使用说明.md)：从创建小说到质量复检、批量修订和撤销的中文操作指南。
- [创作工作台迁移说明](创作工作台迁移说明.md)：数据库 v28-v31 升级、备份、恢复、兼容和回退说明。

## 🚀 快速开始

### 推荐：Web 主产品

```bash
pip install -r requirements.txt
cd web/frontend
npm install
npm run build
cd ../..
python -m web.main
```

如需启用本地 BGE-M3 语义检索，再安装可选的大模型依赖：

```bash
pip install --require-hashes \
  --extra-index-url https://download.pytorch.org/whl/cpu \
  -r requirements-semantic-cpu.lock
```

开发和测试环境使用 `requirements-dev.txt`。Linux/Docker 生产构建与 CI
分别使用带哈希的 `requirements.lock`、`requirements-dev.lock`；可选语义检索镜像使用
`requirements-semantic-cpu.lock` 或 `requirements-semantic-cu130.lock`，避免依赖随时间漂移。

Docker 默认不安装语义依赖。需要语义检索时，CPU 构建是推荐默认值：

```bash
docker compose build --build-arg INSTALL_SEMANTIC=true --build-arg SEMANTIC_BACKEND=cpu
```

仅在宿主机具备兼容的 NVIDIA 驱动与容器运行时后，才使用 CUDA 13.0 构建：

```bash
docker compose build --build-arg INSTALL_SEMANTIC=true --build-arg SEMANTIC_BACKEND=cu130
```

`INSTALL_SEMANTIC` 只接受 `true` 或 `false`，`SEMANTIC_BACKEND` 只接受 `cpu`
或 `cu130`；非法值会在镜像构建阶段直接失败，避免静默生成错误镜像。

启动后访问：

- Web 应用：`http://localhost:8000`
- API 文档：`http://localhost:8000/docs`

生产或远程部署前，先运行：

```bash
.venv\Scripts\python.exe scripts\production_config_check.py
```

本地自用的日常收口也可一键化执行（推荐）：

```bash
scripts\self_use_verification.bat
# 或（Unix/Linux/Mac）
scripts/self_use_verification.sh
```

日常冒烟可单独先跑一条轻量收口：

```powershell
scripts\self_use_smoke_check.bat
# 或（Unix/Linux/Mac）
./scripts/self_use_smoke_check.sh
```

等价于：

```bash
python scripts\smoke_check.py --host 127.0.0.1 --port 8000 --wait-seconds 60 --log-level info --forwarded-allow-ips "*"
```

等价于：

```bash
python scripts\self_use_verification.py
```

### 本地入口命令矩阵

- `start_web.bat` / `start_web.bat --help` / `start_web.bat -h` / `start_web.bat /?`
- `start_gui.bat` / `start_gui.bat --help` / `start_gui.bat -h` / `start_gui.bat /?`
- `install.bat` / `./install.sh`（均支持 `--help`、`-h`、`/?`）
- `build_exe.bat`（支持 `--help`、`-h`、`/?`）
- `import_novels.bat`（可选传入目录：`import_novels.bat "D:\novel_folder"`；支持 `--help`、`-h`、`/?`）
- `tmp_mini3.bat` / `tmp_mini3.bat --help` / `tmp_mini3.bat -h` / `tmp_mini3.bat /?`
- `scripts\self_use_smoke_check.bat` / `./scripts/self_use_smoke_check.sh`（均支持 `--help`、`-h`、`/?`）
- `scripts\self_use_verification.bat` / `./scripts/self_use_verification.sh`（均支持 `--help`、`-h`、`/?`）

命令序列为：离线准备检查、回放复核、命令口径审计；默认包含 strict 门禁与 trial 报告模板检查。

口径同步检查可执行：

```bash
python scripts/self_use_entry_matrix_check.py
```

也可以纳入一键验收链路：

```bash
python scripts/self_use_verification.py --include-entry-matrix-check
```

如果只做本次快速核验，可跳过较重步骤：

```bash
python scripts\self_use_verification.py --skip-strict --skip-audit-strict --skip-trial-report-check
```

统一收口建议（推荐执行模板）：

```powershell
# 默认：完整一键收口（建议作为常规闭环起点）
python scripts\self_use_verification.py

# 快速核验：仅保留轻量门禁
python scripts\self_use_verification.py --skip-strict --skip-audit-strict --skip-trial-report-check

# 复盘优先：含入口矩阵扫描且失败后继续执行，便于一次性补齐日志
python scripts\self_use_verification.py --include-entry-matrix-check --skip-strict --skip-audit-strict --skip-trial-report-check --continue-on-failure
```

### Legacy：旧命令行版本（维护模式）

旧 CLI 保留给本地开发、兼容和少量脚本化操作。新写作功能不再优先补齐 CLI；例如 `python main.py revise title` 仍是低优先级 legacy 缺口。

#### 1. 安装依赖

```bash
# 创建虚拟环境（推荐）
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

本地 BGE-M3 语义检索属于可选能力。`requirements-semantic.txt` 是依赖声明源，
实际安装应优先使用对应平台的带哈希锁文件；该能力会额外安装 FAISS、PyTorch 等大型包，
不要混用 CPU 与 CUDA 锁。

### 2. 配置API密钥

复制示例配置文件并填入您的API密钥：

```bash
cp .env.example .env.local
```

编辑 `.env.local` 文件：

```ini
# 选择LLM提供商 (openai/anthropic/deepseek/qwen/google等)
LLM_PROVIDER=openai

# API密钥
LLM_API_KEY=<your-provider-api-key>

# 模型名称
LLM_MODEL=gpt-4

# 可选：自定义API基础URL
# LLM_BASE_URL=https://api.example.com/v1
```

### 3. 创建新小说

```bash
python main.py init --genre "玄幻" --theme "重生复仇" --settings "主角前世被兄弟背叛，重生回到十年前"
```

### 4. 生成章节

```bash
# 生成下一章
python main.py generate next

# 批量生成10章
python main.py generate batch --count 10

# 生成指定章节
python main.py generate chapter --number 5
```

### 5. 查看和导出

```bash
# 查看小说状态
python main.py show status

# 查看人物列表
python main.py show characters

# 阅读第3章
python main.py read chapter --number 3

# 导出为TXT
python main.py export txt

# 导出为Markdown
python main.py export markdown
```

## 📖 使用指南

### 初始化小说

```bash
python main.py init \
    --genre "仙侠" \
    --theme "凡人修仙" \
    --chapters 80 \
    --settings "主角是一个普通山村少年，偶然得到上古传承"
```

**参数说明：**
- `--genre`: 题材类型（玄幻/仙侠/都市/游戏/科幻/历史等）
- `--theme`: 故事主题
- `--chapters`: 总章节数（默认50，范围10-200）
- `--settings`: 自定义设定（可选）

### 生成章节

```bash
# 生成下一章（最常用）
python main.py generate next

# 批量生成（适合夜间运行）
python main.py generate batch --count 20

# 从指定章节开始生成
python main.py generate chapter --number 10
```

### 修订章节

```bash
# 根据指令修订章节
python main.py revise chapter --number 3 --instruction "增加战斗场面的描写，让打斗更精彩"

# 重新生成章节标题
python main.py revise title --number 5
```

### 查询信息

```bash
# 显示小说整体状态
python main.py show status

# 显示所有人物卡片
python main.py show characters

# 显示某个人物详情
python main.py show character --name "林动"

# 显示大纲
python main.py show outline

# 显示某章大纲
python main.py show outline --chapter 10

# 阅读章节
python main.py read chapter --number 1
python main.py read chapter --number 5 --lines 50  # 只显示前50行
```

### 导出小说

```bash
# 导出为TXT（包含所有章节）
python main.py export txt --output "我的小说.txt"

# 导出为Markdown
python main.py export markdown --output "我的小说.md"

# 只导出部分章节
python main.py export txt --start 1 --end 20
```

### 工具命令

```bash
# 全文一致性检查
python main.py check consistency

# 清空当前小说（谨慎使用）
python main.py clear --confirm
```

## 🌐 支持的LLM提供商

### OpenAI
```ini
LLM_PROVIDER=openai
LLM_API_KEY=<your-openai-api-key>
LLM_MODEL=gpt-4
```

### Anthropic (Claude)
```ini
LLM_PROVIDER=anthropic
LLM_API_KEY=<your-anthropic-api-key>
LLM_MODEL=claude-3-opus-20240229
```

### DeepSeek
```ini
LLM_PROVIDER=deepseek
LLM_API_KEY=<your-deepseek-api-key>
LLM_MODEL=deepseek-chat
```

### 通义千问 (Qwen)
```ini
LLM_PROVIDER=qwen
LLM_API_KEY=<your-qwen-api-key>
LLM_MODEL=qwen-max
```

### Google (Gemini)
```ini
LLM_PROVIDER=google
LLM_API_KEY=<your-google-api-key>
LLM_MODEL=gemini-pro
```

### 自定义API端点
```ini
LLM_PROVIDER=openai
LLM_API_KEY=your-key
LLM_MODEL=your-model-name
LLM_BASE_URL=https://your-api-endpoint.com/v1
```

## 📂 项目结构

```
.
├── main.py                  # 主入口CLI程序
├── config.py                # 配置管理
├── requirements.txt         # 依赖列表
├── .env.example             # 环境变量示例
├── .gitignore              # Git忽略文件
├── data/                    # 小说数据
│   ├── current_novel.json   # 当前小说完整状态
│   ├── outlines/            # 大纲文件
│   ├── characters/          # 人物卡
│   └── chapters/            # 已生成章节
├── prompts/                 # Prompt模板
│   ├── system/              # 系统级Prompt
│   ├── outline/             # 大纲生成模板
│   ├── character/           # 人物生成模板
│   ├── chapter/             # 章节写作模板
│   └── consistency/         # 一致性检查模板
├── scripts/                 # 辅助脚本
├── output/                  # 导出文件
├── logs/                    # 运行日志
└── README.md                # 项目说明
```

## ⚙️ 高级配置

### 调整生成参数

在 `.env.local` 中可以调整：

```ini
# 温度参数（0-1，越高越有创造性，但也可能更不稳定）
LLM_TEMPERATURE=0.8

# 最大token数（影响生成长度）
LLM_MAX_TOKENS=4000
```

### 本地化安装（不污染系统环境）

```bash
# 将依赖安装到项目目录
python -m pip install -r requirements.txt --target ./lib

# 设置PYTHONPATH
export PYTHONPATH=$PYTHONPATH:$(pwd)/lib  # Linux/macOS
set PYTHONPATH=%PYTHONPATH%;%cd%\lib      # Windows
```

## 💡 最佳实践

### 1. 获得更好的生成质量

- **详细的初始设定**：在`--settings`中提供尽可能多的背景信息
- **选择合适的模型**：GPT-4、Claude-3等高端模型生成质量更好
- **适当调整温度**：创意类内容可用0.8-0.9，逻辑性内容用0.6-0.7

### 2. 保持一致性

- **定期一致性检查**：每生成10章运行一次`check consistency`
- **人工审核关键章节**：重要转折章节建议人工审阅
- **及时修订**：发现矛盾立即使用`revise`修正

### 3. 批量生成策略

```bash
# 夜间批量生成，早上检查
python main.py generate batch --count 30

# 第二天早上检查一致性
python main.py check consistency

# 修订有问题的章节
python main.py revise chapter --number 15 --instruction "..."
```

### 4. 备份重要数据

定期备份`data/`目录：

```bash
# 创建备份
cp -r data data_backup_20240101
```

## ❓ 常见问题

### Q: API调用失败怎么办？

A: 检查以下几点：
1. API密钥是否正确
2. 网络连接是否正常
3. 账户余额是否充足
4. 查看`logs/`目录下的日志文件

### Q: 生成的章节字数不够？

A: 系统会自动重试，如果仍然不足，可以手动修订：
```bash
python main.py revise chapter --number 5 --instruction "扩充内容，增加细节描写，达到4000字以上"
```

### Q: 如何切换LLM提供商？

A: 修改`.env.local`中的`LLM_PROVIDER`和`LLM_API_KEY`即可。

### Q: 生成的内容不符合预期？

A: 尝试：
1. 调整温度参数（降低温度使输出更稳定）
2. 提供更详细的初始设定
3. 使用`revise`命令进行针对性修订

### Q: 能否中断批量生成？

A: 可以，按`Ctrl+C`中断。下次继续生成时，系统会从上次中断的地方继续。

## 📝 开发说明

### 技术栈

- **Python 3.10+**
- **FastAPI + Vue 3**: Web 主产品
- **Typer**: legacy CLI 和少量本地命令
- **LiteLLM**: 统一LLM接口
- **Jinja2**: Prompt模板渲染
- **Pydantic**: 数据校验
- **Rich**: legacy CLI 终端输出

### 添加新功能

1. 优先在 `web/api/` 和 `web/frontend/` 中实现 Web/API 能力。
2. 自动化验收、部署预检和离线检查放在 `scripts/`。
3. 如需新 Prompt 模板，在 `prompts/` 对应目录下创建。
4. 只有明确需要兼容旧流程时，才扩展 `main.py` legacy CLI。

## 📄 许可证

本项目仅供学习和研究使用。

## 🙏 致谢

感谢所有开源项目的贡献者，特别是：
- [Typer](https://github.com/tiangolo/typer)
- [LiteLLM](https://github.com/BerriAI/litellm)
- [Jinja2](https://jinja.palletsprojects.com/)
- [Rich](https://github.com/Textualize/rich)

---

**Happy Writing! 📚✨**

---

### 方式二：桌面GUI版本（推荐新手）

如果您更喜欢图形界面，可以使用我们精心设计的**暗黑奢华复古风**桌面应用！

#### 1. 安装GUI依赖

```bash
pip install -r requirements_gui.txt
```

#### 2. 启动应用

```bash
python main_gui.py
```

#### 3. 界面特色

- 🎨 **暗黑主题** - 深黑色背景，护眼舒适
- ✨ **金色装饰** - 奢华金色边框和按钮
- 📜 **羊皮纸编辑器** - 古典质感的文本编辑区
- 🎭 **流畅动画** - 平滑的页面切换效果
- 📊 **可视化统计** - 图表展示创作数据

详细使用说明请查看：[README_GUI.md](README_GUI.md)

---

**选择建议：**
- **主产品使用** → Web 版本（推荐）
- **自动化验收/部署检查** → `scripts/` 工具
- **旧流程兼容** → `main.py` legacy CLI（维护模式）
- **桌面 GUI** → 旧演示入口，不作为当前主线
