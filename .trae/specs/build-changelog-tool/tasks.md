# Tasks

- [ ] Task 1: 修复 generate_changelog.py 核心逻辑缺陷
  - [ ] SubTask 1.1: 修复 `write_section` 返回值拼接问题——当前 `write_section` 返回 content_block 但调用处用 `or ""` 处理，导致返回值可能被丢弃；改为直接在函数内追加到 content 或正确返回拼接
  - [ ] SubTask 1.2: 修复 `group_related` 过度聚合问题——当前仅靠 2 个共同词即归组，易将不相关提交合并；提高阈值或增加上下文约束
  - [ ] SubTask 1.3: 修复输出路径——当前输出到 `output/年-月-日.md`，改为项目根目录下 `年-月-日.md`
- [ ] Task 2: 完善分类与"待跟进事项"逻辑
  - [ ] SubTask 2.1: 增强待跟进识别——不仅匹配提交信息中的 TODO/FIXME，还需检测提交正文中缺少测试、已知限制、回归风险等关键词
  - [ ] SubTask 2.2: 将"待跟进事项"作为独立主题纳入 4–8 条关键变更的限额内，同时保留末尾的"需要关注"部分
- [ ] Task 3: 优化输出格式与内容质量
  - [ ] SubTask 3.1: 限制每个主题条目数为 2–3 条（总计 4–8 条），避免信息过载
  - [ ] SubTask 3.2: 确保每条陈述基于具体提交证据（hash 前缀 + 仓库 + 摘要 + 作者），不推测
  - [ ] SubTask 3.3: 确认空变更时输出"过去 24 小时内无重大变更记录。"
- [ ] Task 4: 验证工具可运行
  - [ ] SubTask 4.1: 运行 `python3 generate_changelog.py` 确认脚本执行无报错并生成正确的 md 文件

# Task Dependencies
- Task 2 depends on Task 1
- Task 3 depends on Task 1
- Task 4 depends on Task 1, Task 2, Task 3
