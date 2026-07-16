# Tasks

- [ ] Task 1: 完善提交分类与过滤逻辑
  - [ ] SubTask 1.1: 审查并完善 SECURITY_PATTERNS / STABILITY_PATTERNS / FEATURE_PATTERNS / DEPENDENCY_PATTERNS，确保覆盖 FreeBSD 常见提交风格（如 MFC 合并、vendor import 等）
  - [ ] SubTask 1.2: 增加 MFC (Merge From Current) 提交的识别，将 MFC 合并归类为 feature 或 stability
  - [ ] SubTask 1.3: 完善 TRIVIAL_PATTERNS，增加对 freebsd-ports 中常规版本 bump、pkg-plist 再生成等琐碎变更的过滤
- [ ] Task 2: 完善相关提交归纳与摘要生成
  - [ ] SubTask 2.1: 改进 group_related 函数，支持跨分类的语义归纳（如同一子系统既有 fix 又有 feature）
  - [ ] SubTask 2.2: 摘要生成增加变更文件范围提示（如涉及的子系统/目录），提升可扫读性
- [ ] Task 3: 完善"需要关注"部分
  - [ ] SubTask 3.1: 除了 TODO/FIXME 提交外，增加对大型 diff（文件变更数 > 10）和 revert 提交的风险标注
  - [ ] SubTask 3.2: 限制"需要关注"部分输出 1-3 条最需关注的事项
- [ ] Task 4: 完善输出格式
  - [ ] SubTask 4.1: 确保输出按"重要合并 → 稳定性与可靠性 → 安全与依赖 → 需要关注"的固定顺序组织
  - [ ] SubTask 4.2: 确保各主题下条目总数控制在 4-8 条，超出时合并或省略低优先级项
  - [ ] SubTask 4.3: 确保无有意义变更时输出"过去 24 小时内无重大变更记录。"
- [ ] Task 5: 端到端验证
  - [ ] SubTask 5.1: 运行脚本，确认能成功拉取仓库并生成当日变更日志文件
  - [ ] SubTask 5.2: 验证输出文件名格式为 YYYY-MM-DD.md，位于 output/ 目录下
  - [ ] SubTask 5.3: 验证时间范围标注使用 UTC+8 时区

# Task Dependencies
- [Task 4] depends on [Task 1, Task 2, Task 3]
- [Task 5] depends on [Task 4]
