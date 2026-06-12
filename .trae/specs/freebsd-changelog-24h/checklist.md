# FreeBSD 三仓库 24 小时自动化变更日志 - Verification Checklist

- [ ] Checkpoint 1: 规范目录存在且包含三份文档 —— `.trae/specs/freebsd-changelog-24h/` 下应存在 `spec.md`、`tasks.md`、`checklist.md`。
- [ ] Checkpoint 2: 仓库 URL 与短名正确 —— 脚本 `REPOS` 常量中依次为 `freebsd-src / freebsd-doc / freebsd-ports`。
- [ ] Checkpoint 3: 时间窗口使用东八区 —— 在脚本中搜索 `timedelta(hours=8)`；输出 Markdown 顶部时间范围行包含「东八区」。
- [ ] Checkpoint 4: 输出文件命名符合 `YYYY-MM-DD.md` —— 当日文件命名形如 `2026-06-12.md`；UTF-8 编码。
- [ ] Checkpoint 5: 输出文件路径在 `/workspace/output/` 下存在。
- [ ] Checkpoint 6: 输出 Markdown 结构完整 —— 包含标题、覆盖时间范围、至少一个主题板块、以及「需要关注」板块（或空输出单行文本）。
- [ ] Checkpoint 7: 空输出文本正确 —— 无有意义变更时文件仅含「过去 24 小时内无重大变更记录。」。
- [ ] Checkpoint 8: 主题板块顺序正确 —— 重要合并 → 稳定性与可靠性 → 安全与依赖（→ 其他）。
- [ ] Checkpoint 9: 条目仓库标识存在 —— 每条条目前缀含 `[freebsd-src]` / `[freebsd-doc]` / `[freebsd-ports]`。
- [ ] Checkpoint 10: 主题总条数在 4–8 范围内（非空输出时）；「需要关注」板块 1–3 条。
- [ ] Checkpoint 11: 脚本可直接运行 —— `python3 generate_changelog.py` 能成功执行完毕并产出文件；不依赖任何第三方包。
- [ ] Checkpoint 12: 脚本不中断 —— 任一仓库的失败不会导致脚本整体崩溃，应有警告并继续处理后续仓库。
- [ ] Checkpoint 13: 人工审阅可读性 —— 内容语言简洁、结构层次清晰，无 Markdown 语法错误，便于扫读。
- [ ] Checkpoint 14: 每条陈述可由 commit message/正文验证 —— 不出现无证据的推测性判断。
