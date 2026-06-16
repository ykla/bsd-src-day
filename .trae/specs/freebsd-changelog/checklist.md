# FreeBSD 三仓库每日变更日志工具 - 验证清单

- [ ] Checkpoint 1: 三个仓库目录 `/workspace/repos/freebsd-src`、`/workspace/repos/freebsd-doc`、`/workspace/repos/freebsd-ports` 均存在且可读取。
- [ ] Checkpoint 2: 脚本 `python3 generate_changelog.py` 执行成功，退出码为 0，最后一行打印「=== 完成 ===」。
- [ ] Checkpoint 3: 输出目录 `/workspace/output/` 中存在以当日东八区日期命名的 `YYYY-MM-DD.md` 文件（例如 2026-06-16.md）。
- [ ] Checkpoint 4: 输出文件包含「覆盖时间范围：YYYY-MM-DD HH:MM 至 YYYY-MM-DD HH:MM (东八区)」字样（或在无重大变更时为固定语句）。
- [ ] Checkpoint 5: 输出文件被组织为至少一个主题章节（重要合并 / 稳定性与可靠性 / 安全与依赖），并且关键条目带有 `[repo]` 仓库前缀与作者信息。
- [ ] Checkpoint 6: 输出文件包含「需要关注」段落（或在无重大变更时不出现），条目数量 1–3。
- [ ] Checkpoint 7: 输出文件未包含明显的拼写/缩进/风格类琐碎变更。
- [ ] Checkpoint 8: 24 小时内无重大变更时，输出内容为「过去 24 小时内无重大变更记录。」。
- [ ] Checkpoint 9: 输出文件编码为 UTF-8，整体总长度合理（建议 < 300 行），易于扫读。
