# FreeBSD 三仓库变更日志工具 - Verification Checklist

- [ ] Checkpoint 1: `python3 generate_changelog.py` 可完整运行并在 stdout 打印 `=== 完成 ===`，退出码为 0；网络异常时不得抛出未捕获异常。
- [ ] Checkpoint 2: 运行后本地生成 `output/YYYY-MM-DD.md`，文件名基于东八区日期（可对照本地 `TZ=Asia/Shanghai date` 验证）。
- [ ] Checkpoint 3: 输出文件顶部包含 `**覆盖时间范围**` 行，且明确标注「东八区」，起止时间相差 24 小时。
- [ ] Checkpoint 4: 文件为 UTF-8 编码；可被任意常见 markdown 阅读器正常渲染。
- [ ] Checkpoint 5: 当过去 24 小时内无有意义提交时，输出文件内容精确为一行 `过去 24 小时内无重大变更记录。`（含或不含末尾换行均可）。
- [ ] Checkpoint 6: 当存在安全类（`security` / CVE / advisory / use-after-free / overflow 等）提交时，文件中存在 `## 安全与依赖` 小节，且该提交以 `**[freebsd-xxx]** subject — author` 格式出现在该小节内。
- [ ] Checkpoint 7: 当存在稳定性类（`panic / crash / race / leak / regression / revert` 等）提交时，文件中存在 `## 稳定性与可靠性` 小节，且该提交出现于该小节内。
- [ ] Checkpoint 8: 当存在功能 / 合并类（`Add / Implement / New driver / Import vendor / Update to version X.Y` 等）提交时，文件中存在 `## 重要合并` 小节，且该提交出现于该小节内。
- [ ] Checkpoint 9: 当某提交的 message / body 含 `TODO / FIXME / XXX / HACK` 且未被其他更高优先级分类覆盖时，该条目出现在 `## 需要关注` 小节，并带有「包含 TODO/FIXME，建议后续跟进」提示；该小节最多 3 条。
- [ ] Checkpoint 10: 典型琐碎提交（`Fix typo / Remove trailing whitespace / Bump port revision / Regen pkg-plist / Mark broken / Mark deprecated / Chase rename / Minor tweak` 等）在最终 markdown 中不出现。
- [ ] Checkpoint 11: 关键变更条目总数落在 4–8 条区间内；当候选条目过多时通过 `max_items_per_section` 截断控制。
- [ ] Checkpoint 12: 条目单行长度合理（subject 截断 ≤ 120 字符），并在 `subject` 后附带形如 ` (sys, kern, lib)` 的顶层目录范围提示。
- [ ] Checkpoint 13: 同仓库、同分类、关键词高度重叠的多条提交通过 `...及其他 N 项相关变更` 的方式合并展示，而非逐条罗列。
- [ ] Checkpoint 14: 脚本不依赖 Python 3 标准库以外的任何第三方包；`import` 语句仅使用：`os / subprocess / datetime / re / pathlib / collections`。
- [ ] Checkpoint 15: 代码结构清晰，存在以下顶层函数：`init_repos / get_commits_since / get_commit_body / get_commit_files / is_trivial / classify_commit / is_significant / group_related / generate_summary / generate_changelog / main`，便于模块级阅读与维护。
- [ ] Checkpoint 16: 人工阅读输出 markdown 文件，确认语言为中文、主题结构清晰、无大量噪音条目，扫读体验良好（human-judgment 评审项）。
