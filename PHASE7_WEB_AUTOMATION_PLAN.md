# Phase 7 Web Automation Plan

## 目标

把当前 Web 主产品从“全流程可跑通”推进到“更接近个人无人值守成书”的状态。下一阶段按 6 个可交付项推进，每项完成后都更新 `DEV_PROGRESS.md`、执行相关验证并提交 git。

## 1. Web 终态后续动作入口

目标：生成任务结束后，用户不用离开弹窗就能执行发布检查、导出、断点检查等下一步动作。

执行步骤：
- 保留生成完成后的进度面板，不立即回到配置页。
- 将后端 `next_actions` 和普通生成任务终态映射为前端可点击按钮。
- 支持发布就绪检查、TXT 导出、失败章节复查提示、断点检查。
- 为操作状态、成功/失败日志和按钮禁用状态补齐前端测试。
- 用浏览器打开 Web 页面，截图确认动作面板可见且布局不遮挡。

验证：
- `npm test -- src/tests/generator.test.js --run`
- `npm test -- --run`
- `npm run build`
- 浏览器手动截图验证。

## 2. 自动导出收口

目标：发布检查通过后，把“导出”从独立手动动作推进为可自动触发的收口动作。

执行步骤：
- [x] 后端提供一个确定性 API：运行发布检查，满足门槛后返回可导出的 TXT/Markdown/JSON 内容和元数据。
- [x] 前端后续动作里的导出改走发布收口 API。
- [x] 导出失败时保留阻断原因，不下载半成品。
- [x] 补 API 与前端单测。

验证：
- `pytest -q tests/test_publish_readiness.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_phase7_export -p no:cacheprovider`
- `npm test -- src/tests/generator.test.js --run`
- `npm test -- --run`
- `npm run build`
- `npm run e2e:browser`

## 3. 真实样本校准记录

目标：让完整成书样本的人工验收可沉淀，反向校准发布就绪阈值。

执行步骤：
- [x] 新增样本校准记录结构，记录 novel_id、检查得分、人工结论、问题标签和备注。
- [x] 提供脚本导出校准报告，不记录正文或密钥。
- [x] Web 发布就绪面板增加校准记录入口。
- [x] 更新 `MANUAL_ACTIONS.md` 中真实完本样本校准流程。

验证：
- `pytest -q tests/test_publish_readiness.py tests/test_api_smoke.py --basetemp=.tmp\\pytest_phase7_calibration -p no:cacheprovider`
- `npm test -- src/tests/publish-readiness-panel.test.js --run`
- `npm test -- --run`
- `npm run build`
- `npm run e2e:browser`

## 4. 长样本真实 MiniMax 演练

目标：在已有 5 章演练基础上，固化更接近真实生产的长样本验收流程。

执行步骤：
- [x] 扩展 live 演练脚本，支持可配置章节数、断点次数、导出格式和报告输出。
- [x] 报告只记录统计信息、状态和文件位置，不记录 API Key。
- [x] dry run 验证不连接后端、不调用 LLM。
- [x] 运行小成本 live 检查时使用本地 `.env.local`，不提交密钥。
- [x] 把结果写入进度记录。

验证：
- `py_compile scripts/live_minimax_e2e_check.py`
- `pytest -q tests/test_live_minimax_e2e_check.py --basetemp=.tmp\\pytest_phase7_live_dry -p no:cacheprovider`
- `scripts/live_minimax_e2e_check.py --dry-run --chapters 8 --chapter-length 1000 --breakpoint-count 2 --export-formats json,txt,markdown --report-output .tmp\\live_minimax_dry_report.json`
- `scripts/live_minimax_e2e_check.py --root-url http://127.0.0.1:8794 --chapters 6 --chapter-length 1000 --breakpoint-count 2 --export-formats json,txt,markdown --report-output .tmp\\live_minimax_phase7_report.json --keep-data`

## 5. 生产配置与安全收口

目标：减少远程部署前的人工遗漏。

执行步骤：
- [x] 强化 `production_config_check.py` 输出，分清 blocker/warning/info。
- [x] Web/API 对认证、CORS、DB_DIR 的风险给出可读提示。
- [x] 文档记录需要用户手动设置的变量和验证命令。
- [x] 确保本地开发不受影响。

验证：
- `pytest -q tests/test_production_config_check.py --basetemp=.tmp\\pytest_phase7_prod_config -p no:cacheprovider`
- `scripts/production_config_check.py --format json`
- secret scan。

## 6. 发布验证清单与回归基线

目标：形成每轮发布前可重复执行的验证流程。

执行步骤：
- [x] 汇总后端、前端、构建、烟雾、浏览器和 live 演练命令。
- [x] 标注哪些检查会调用真实 LLM，哪些不会。
- [x] 把截图验证路径和失败排查写入文档。
- [x] 将最终状态同步到 `AUTOMATION_READINESS_REVIEW.md`。

验证：
- `pytest`
- `npm test`
- `npm run build`
- `python scripts/smoke_check.py --port 8794 --wait-seconds 90 --host 127.0.0.1 --log-level info --forwarded-allow-ips "*"`
- `npm run e2e:browser`
- 浏览器截图复核：`.tmp\\browser-e2e-next-actions.png`
