#!/usr/bin/env python3
"""
FreeBSD 三仓库变更日志整理工具
分析 freebsd-src、freebsd-doc、freebsd-ports 过去 24 小时的变更
"""

import os
import subprocess
import re
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict

# 配置
REPOS = {
    "freebsd-src": "https://github.com/freebsd/freebsd-src.git",
    "freebsd-doc": "https://github.com/freebsd/freebsd-doc.git",
    "freebsd-ports": "https://github.com/freebsd/freebsd-ports.git",
}

WORK_DIR = Path("/workspace/freebsd-repos")
OUTPUT_DIR = Path("/workspace")

# 过滤模式
TRIVIAL_PATTERNS = [
    r"^Merge",
    r"^Revert",
    r"typo",
    r"fix typo",
    r"formatting",
    r"style fix",
    r"whitespace",
    r"^Update.*\.md$",
    r"^man:.*\.1$",  # trivial man page fixes
]

# 重要关键词
SECURITY_KEYWORDS = ["CVE", "security", "vulnerability", "exploit", "attack"]
STABILITY_KEYWORDS = ["bug", "fix", "crash", "panic", "race", "leak", "assertion"]
IMPORTANT_KEYWORDS = ["new", "feature", "implement", "add", "support", "enhance"]


def run_cmd(cmd, cwd=None, capture_output=True):
    """执行 shell 命令"""
    result = subprocess.run(
        cmd, shell=True, cwd=cwd, capture_output=capture_output,
        text=True
    )
    return result.stdout.strip() if capture_output else result.returncode


def get_repo_dir(repo_name):
    """获取仓库本地目录"""
    return WORK_DIR / repo_name


def clone_or_pull(repo_name, repo_url):
    """克隆或更新仓库"""
    repo_dir = get_repo_dir(repo_name)
    if repo_dir.exists():
        print(f"Updating {repo_name}...")
        run_cmd("git fetch origin", cwd=repo_dir)
    else:
        print(f"Cloning {repo_name}...")
        WORK_DIR.mkdir(parents=True, exist_ok=True)
        run_cmd(f"git clone --depth=100 {repo_url}", cwd=WORK_DIR)
    return repo_dir


def is_trivial_commit(message):
    """判断是否为低价值提交"""
    msg_lower = message.lower()
    for pattern in TRIVIAL_PATTERNS:
        if re.search(pattern, msg_lower, re.IGNORECASE):
            return True
    return False


def classify_commit(message, diff_stats=""):
    """分类提交"""
    msg_lower = message.lower()
    combined = msg_lower + " " + diff_stats.lower()

    # 安全相关
    if any(kw in combined for kw in SECURITY_KEYWORDS):
        return "security"

    # 稳定性相关
    if any(kw in combined for kw in STABILITY_KEYWORDS):
        return "stability"

    # 重要变更
    if any(kw in combined for kw in IMPORTANT_KEYWORDS):
        return "important"

    return "other"


def get_commits_since(repo_dir, since_hours=24):
    """获取过去 N 小时的提交"""
    # 使用 UTC+8 时区
    since_time = datetime.now() - timedelta(hours=since_hours)
    # Git 日期格式
    since_str = since_time.strftime("%Y-%m-%d %H:%M:%S")

    # 获取提交日志
    log_cmd = (
        f'git log --since="{since_str}" --format="%H|%s|%an|%ad|%D" '
        f'--date=format:"%Y-%m-%d %H:%M:%S"'
    )

    output = run_cmd(log_cmd, cwd=repo_dir)
    if not output:
        return []

    commits = []
    for line in output.split("\n"):
        if "|" in line:
            parts = line.split("|")
            if len(parts) >= 4:
                commits.append({
                    "hash": parts[0],
                    "subject": parts[1],
                    "author": parts[2],
                    "date": parts[3],
                    "refs": parts[4] if len(parts) > 4 else "",
                })
    return commits


def get_diff_stats(repo_dir, commit_hash):
    """获取提交的 diff 统计"""
    output = run_cmd(f"git diff-tree --no-commit-id --stat {commit_hash}", cwd=repo_dir)
    return output


def analyze_repo(repo_name, repo_dir):
    """分析单个仓库"""
    commits = get_commits_since(repo_dir)

    classified = {
        "important": [],
        "stability": [],
        "security": [],
        "other": [],
    }

    for commit in commits:
        if is_trivial_commit(commit["subject"]):
            continue

        diff_stats = get_diff_stats(repo_dir, commit["hash"])
        category = classify_commit(commit["subject"], diff_stats)

        commit["repo"] = repo_name
        commit["diff_stats"] = diff_stats
        classified[category].append(commit)

    return classified


def generate_report(all_commits, date_str):
    """生成 markdown 报告"""

    # 统计
    total = sum(len(v) for v in all_commits.values())
    if total == 0:
        return None  # 无重大变更

    report = f"""# FreeBSD 变更日志

**覆盖范围**: {date_str} (过去 24 小时, UTC+8)

---

## 重要合并 (Important Merges)

"""

    important = all_commits["important"]
    if important:
        for commit in important[:3]:  # 最多3条
            report += f"- **[{commit['repo']}]** {commit['subject']}\n"
            report += f"  - Author: {commit['author']}\n"
            report += f"  - Hash: `{commit['hash'][:8]}`\n\n"
    else:
        report += "_无重要合并_\n\n"

    report += """## 稳定性与可靠性 (Stability & Reliability)

"""
    stability = all_commits["stability"]
    if stability:
        for commit in stability[:3]:
            report += f"- **[{commit['repo']}]** {commit['subject']}\n"
            report += f"  - Author: {commit['author']}\n"
            report += f"  - Hash: `{commit['hash'][:8]}`\n\n"
    else:
        report += "_无稳定性相关变更_\n\n"

    report += """## 安全与依赖 (Security & Dependencies)

"""
    security = all_commits["security"]
    if security:
        for commit in security[:3]:
            report += f"- **[{commit['repo']}]** {commit['subject']}\n"
            report += f"  - Author: {commit['author']}\n"
            report += f"  - Hash: `{commit['hash'][:8]}`\n\n"
    else:
        report += "_无安全相关变更_\n\n"

    report += """## 待跟进事项 (Follow-up Items)

"""
    other = all_commits["other"]
    if other:
        for commit in other[:3]:
            report += f"- **[{commit['repo']}]** {commit['subject']}\n"
            report += f"  - Author: {commit['author']}\n"
            report += f"  - Hash: `{commit['hash'][:8]}`\n\n"
    else:
        report += "_无待跟进事项_\n\n"

    report += """---

## 需要关注 (Needs Attention)

"""
    # 高风险项：安全 + 稳定性
    attention_items = security[:1] + stability[:1] + important[:1]
    if attention_items:
        for commit in attention_items[:3]:
            report += f"- **{commit['repo']}**: {commit['subject']} (`{commit['hash'][:8]}`)\n"
    else:
        report += "_无需要立即关注的事项_\n"

    report += f"""

---
*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} UTC+8*
"""

    return report


def main():
    print("=" * 60)
    print("FreeBSD 三仓库变更日志整理工具")
    print("=" * 60)

    # 日期目录
    date_str = datetime.now().strftime("%Y-%m-%d")
    output_date_dir = OUTPUT_DIR / date_str
    output_date_dir.mkdir(exist_ok=True)

    # 同步仓库
    print("\n[1/3] 同步仓库...")
    all_commits = {
        "important": [],
        "stability": [],
        "security": [],
        "other": [],
    }

    for repo_name, repo_url in REPOS.items():
        try:
            repo_dir = clone_or_pull(repo_name, repo_url)
            classified = analyze_repo(repo_name, repo_dir)
            for cat, commits in classified.items():
                all_commits[cat].extend(commits)
            print(f"  {repo_name}: {len(classified['important'])} important, "
                  f"{len(classified['stability'])} stability, "
                  f"{len(classified['security'])} security")
        except Exception as e:
            print(f"  Error processing {repo_name}: {e}")

    # 生成报告
    print("\n[2/3] 生成报告...")
    report = generate_report(all_commits, date_str)

    output_file = output_date_dir / "summary.md"
    if report:
        output_file.write_text(report)
        print(f"  报告已生成: {output_file}")
    else:
        # 无重大变更
        no_change_msg = "过去 24 小时内无重大变更记录。"
        output_file.write_text(f"# FreeBSD 变更日志\n\n**覆盖范围**: {date_str} (过去 24 小时, UTC+8)\n\n{no_change_msg}\n")
        print(f"  {no_change_msg}")

    print("\n[3/3] 完成!")
    print(f"  输出目录: {output_date_dir}")

    return 0


if __name__ == "__main__":
    exit(main())
