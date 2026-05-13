# 使用示例

本文档提供详细的使用示例，帮助您快速上手自动化网文写作系统。

## 示例1：创建一部玄幻小说

### 步骤1：初始化

```bash
python main.py init \
    --genre "玄幻" \
    --theme "废柴逆袭" \
    --settings "主角是家族弃子，意外获得神秘戒指中的老爷爷指导" \
    --chapters 80
```

系统将生成：
- 玄幻世界观（修炼体系、大陆格局、势力分布）
- 主要人物（主角、女主角、反派、导师等）
- 80章详细大纲

### 步骤2：查看生成内容

```bash
# 查看小说状态
python main.py show status

# 查看人物列表
python main.py show characters

# 查看某个人物详情
python main.py show character --name "林动"

# 查看大纲
python main.py show outline
```

### 步骤3：开始生成章节

```bash
# 生成第1章
python main.py generate next

# 阅读第1章
python main.py read chapter --number 1

# 如果满意，继续生成
python main.py generate batch --count 5
```

### 步骤4：修订不满意的章节

```bash
# 修订第3章，增加战斗描写
python main.py revise chapter \
    --number 3 \
    --instruction "增加战斗场面的细节描写，让打斗更精彩刺激"

# 重新生成第2章的标题
python main.py revise title --number 2
```

### 步骤5：导出成品

```bash
# 导出为TXT
python main.py export txt --output "玄幻小说.txt"

# 只导出前10章
python main.py export txt --start 1 --end 10 --output "前10章.txt"
```

---

## 示例2：创作都市异能小说

### 初始化

```bash
python main.py init \
    --genre "都市" \
    --theme "异能觉醒" \
    --settings "主角是普通大学生，某天醒来发现自己能看见别人的情绪颜色"
```

### 批量生成

```bash
# 一次性生成10章
python main.py generate batch --count 10
```

### 检查一致性

```bash
# 检查全文一致性
python main.py check consistency
```

### 导出Markdown格式

```bash
python main.py export markdown --output "都市小说.md"
```

---

## 示例3：仙侠修仙题材

### 初始化

```bash
python main.py init \
    --genre "仙侠" \
    --theme "凡人修仙" \
    --settings "山村少年偶然得到上古传承，踏上修仙之路" \
    --chapters 100
```

### 分阶段生成

```bash
# 第一阶段：生成前20章（新手村篇）
python main.py generate batch --count 20

# 审阅后继续
# 第二阶段：生成21-40章（宗门篇）
python main.py generate batch --count 20

# 第三阶段：生成41-60章（历练篇）
python main.py generate batch --count 20
```

### 重点章节精修

```bash
# 第50章是关键转折，仔细修订
python main.py revise chapter \
    --number 50 \
    --instruction "这是主角突破金丹期的关键章节，要写出突破时的天地异象和内心感悟"
```

---

## 示例4：科幻末世题材

### 初始化

```bash
python main.py init \
    --genre "科幻" \
    --theme "末世求生" \
    --settings "丧尸病毒爆发，主角拥有免疫体质，带领幸存者建立基地"
```

### 交互式生成

```bash
# 生成一章，看看效果
python main.py generate next

# 阅读
python main.py read chapter --number 1

# 不满意？修订
python main.py revise chapter \
    --number 1 \
    --instruction "增加末世氛围的描写，突出绝望感"

# 继续生成
python main.py generate next
```

---

## 高级技巧

### 技巧1：自定义温度参数

编辑 `.env.local`：

```ini
LLM_TEMPERATURE=0.9  # 更高创造性
# 或
LLM_TEMPERATURE=0.6  # 更稳定输出
```

### 技巧2：切换LLM提供商

```ini
# 使用Claude
LLM_PROVIDER=anthropic
LLM_API_KEY=<your-anthropic-api-key>
LLM_MODEL=claude-3-opus-20240229

# 使用DeepSeek
LLM_PROVIDER=deepseek
LLM_API_KEY=<your-deepseek-api-key>
LLM_MODEL=deepseek-chat
```

### 技巧3：批量处理多个小说

```bash
# 小说1
python main.py init --genre "玄幻" --theme "主题1"
python main.py generate batch --count 10
python main.py export txt --output "小说1.txt"

# 清空
python main.py clear --confirm

# 小说2
python main.py init --genre "都市" --theme "主题2"
python main.py generate batch --count 10
python main.py export txt --output "小说2.txt"
```

### 技巧4：备份与恢复

```bash
# 备份
cp -r data data_backup_20240101

# 恢复
rm -rf data
cp -r data_backup_20240101 data
```

### 技巧5：日志排查问题

```bash
# 查看最新日志
tail -f logs/app.log

# Windows PowerShell
Get-Content logs/app.log -Wait -Tail 50
```

---

## 常见问题示例

### Q1: 生成的章节字数不够怎么办？

```bash
# 修订时明确要求字数
python main.py revise chapter \
    --number 5 \
    --instruction "扩充内容，增加环境描写和人物心理活动，确保达到4000字以上"
```

### Q2: 人物性格不一致？

```bash
# 先查看人物设定
python main.py show character --name "主角名"

# 修订章节，强调人物性格
python main.py revise chapter \
    --number 8 \
    --instruction "主角性格冷静沉稳，不要写成冲动的样子"
```

### Q3: 剧情跳跃太大？

```bash
# 查看前后章节
python main.py read chapter --number 9
python main.py read chapter --number 10

# 修订，增加过渡
python main.py revise chapter \
    --number 10 \
    --instruction "增加从上一章节到这一章的过渡情节，让剧情更连贯"
```

### Q4: 想改变故事走向？

```bash
# 在关键章节进行大幅度修订
python main.py revise chapter \
    --number 15 \
    --instruction "改变剧情走向，不要让主角遇到这个角色，而是让他发现一个秘密基地"
```

---

## 最佳实践工作流

### 推荐的工作流程

1. **规划阶段**
   ```bash
   # 仔细构思，准备详细的settings
   python main.py init \
       --genre "..." \
       --theme "..." \
       --settings "尽可能详细的背景设定、主角特点、故事方向"
   ```

2. **初稿阶段**
   ```bash
   # 快速生成初稿，不追求完美
   python main.py generate batch --count 20
   ```

3. **审阅阶段**
   ```bash
   # 逐章阅读，记录问题
   python main.py read chapter --number 1
   python main.py read chapter --number 2
   # ...
   ```

4. **修订阶段**
   ```bash
   # 针对性修订有问题的章节
   python main.py revise chapter --number 3 --instruction "..."
   python main.py revise chapter --number 7 --instruction "..."
   ```

5. **完善阶段**
   ```bash
   # 继续生成后续章节
   python main.py generate batch --count 20
   
   # 定期检查一致性
   python main.py check consistency
   ```

6. **导出阶段**
   ```bash
   # 最终导出
   python main.py export txt --output "最终版.txt"
   ```

---

## 创意提示

### 好的settings示例

**差：**
```bash
--settings "主角很厉害"
```

**好：**
```bash
--settings "主角前世是仙帝，被挚爱背叛后重生回到少年时期，保留前世记忆但修为尽失，决心这一世要走出一条不同的路，不再重蹈覆辙"
```

### 好的修订指令示例

**差：**
```bash
--instruction "写得更好"
```

**好：**
```bash
--instruction "增加主角施展剑法时的细节描写，包括剑招名称、动作轨迹、剑气效果，以及围观者的震惊反应"
```

---

## 结语

自动化网文写作系统是一个强大的创作辅助工具，但最好的作品仍然需要：

1. **您的创意和指导** - AI是工具，您才是创作者
2. **及时的审阅和修订** - 不要完全依赖AI
3. **持续的迭代优化** - 好作品是改出来的

祝您创作出精彩的小说！📚✨
