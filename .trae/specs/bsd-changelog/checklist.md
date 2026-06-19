# FreeBSD 三个仓库自动化变更日志整理工具 - Verification Checklist

- [ ] Checkpoint 1: 运行 `python3 generate_changelog.py --help` 能够打印命令行参数说明，无异常。
- [ ] Checkpoint 2: 在东八区主机上以默认参数运行一次全流程，`output/YYYY-MM-DD.md` 文件名与日志中的时间范围均以 `+0800` 显示。
- [ ] Checkpoint 3: 运行 `python3 generate_changelog.py --date 2026-05-15 --hours 48 --output-dir /tmp/fbsd-out --repos-dir /tmp/fbsd-repos`，产物出现在 `/tmp/fbsd-out/2026-05-15.md`，仓库出现在 `/tmp/fbsd-repos/`。
- [ ] Checkpoint 4: 单仓库失败场景：临时将某个仓库 URL 改为不存在的地址，脚本不崩溃，其它两个仓库仍完成分析，退出码为 `2`，stderr 中包含 `FAIL: <repo-name>`。
- [ ] Checkpoint 5: 琐碎过滤校验：构造（或从历史中选取）一条以 "Fix typo in README" / "Remove trailing whitespace" / "Bump port revision" 开头的提交，它们不出现在最终 Markdown 中。
- [ ] Checkpoint 6: 分类正确性校验：针对含 "CVE-2026-1234"、"kernel panic fix"、"new driver for ..."、"bump openssl to 3.2"、"TODO: verify edge case" 的提交，`classify_commit()` 分别返回 `security / stability / feature / dependency / todo`（可通过临时加 `--debug` 或单元测试片段校验）。
- [ ] Checkpoint 7: 强信号优先于琐碎：提交 "fix typo - CVE-2026-9999 advisory" 被归类为 `security` **且**出现在产物中。
- [ ] Checkpoint 8: 主题聚合：同一仓库内多条共享 2+ 个关键词的提交被合并为同一主题块，摘要中出现 "…及其他 N 项相关变更"。
- [ ] Checkpoint 9: 每条摘要行包含形如 `[freebsd-src@abc1234]` 的仓库名与短 commit hash，满足可审计要求。
- [ ] Checkpoint 10: Markdown 结构：产物包含标题、`**覆盖时间范围**`、至少一个主题小节（`## 重要合并` / `## 稳定性与可靠性` / `## 安全与依赖`）、以及 `## 需要关注`。
- [ ] Checkpoint 11: 条目数量：主题小节条目总数在 4–8 条之间；「需要关注」小节条目数在 1–3 条之间。
- [ ] Checkpoint 12: 空仓输出：当无任何有效提交时，产物仅含「过去 24 小时内无重大变更记录。」一行文本。
- [ ] Checkpoint 13: 退出码与日志：成功运行退出码为 `0`，参数错误为 `3`，单/多仓库失败为 `2`；stdout 中打印各阶段摘要。
- [ ] Checkpoint 14: 性能粗测：在非首次运行且网络正常的情况下，整脚本运行时间 ≤ 5 分钟（可简单用 `time python3 ...` 或脚本自身的开始/结束时间戳观察）。
- [ ] Checkpoint 15: 代码可读性（人工）：主要函数有 docstring，正则常量集中于模块顶部，`run_cmd()` 带有 `timeout` 保护以避免长时间 hang。
