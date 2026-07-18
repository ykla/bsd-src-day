#!/usr/bin/env python3
import os
import subprocess
import datetime
import re
from pathlib import Path
from collections import defaultdict


REPOS = [
    {"url": "https://github.com/freebsd/freebsd-src", "name": "freebsd-src"},
    {"url": "https://github.com/freebsd/freebsd-doc", "name": "freebsd-doc"},
    {"url": "https://github.com/freebsd/freebsd-ports", "name": "freebsd-ports"},
]
BASE_DIR = Path(__file__).parent
REPOS_DIR = BASE_DIR / "repos"
OUTPUT_DIR = BASE_DIR / "output"

TRIVIAL_PATTERNS = [
    re.compile(r"^\s*(fix|correct|cleanup|style|whitespace|spelling|typo)\s+(a\s+)?(typo|spelling|comment|whitespace|style)\b", re.I),
    re.compile(r"^\s*remove\s+(trailing\s+)?whitespace", re.I),
    re.compile(r"^\s*fix\s+indent(ation)?", re.I),
    re.compile(r"^\s*minor\s+(fix|tweak|adjustment|cleanup)", re.I),
]

SECURITY_PATTERNS = [
    re.compile(r"\b(security|cve-\d{4}-\d+|vulnerability|exploit|overflow|buffer\s+overflow|use-after-free|uaf|double\s+free|out-of-bounds|privilege\s+escalation|sandbox\s+escape|remote\s+code\s+execution|rce|denial\s+of\s+service|dos)\b", re.I),
    re.compile(r"\b(sa-\d{2}:\d{2}|freebsd-sa-\d{2})", re.I),
    re.compile(r"\b(advisory|mitigation|hardening)\b", re.I),
]

STABILITY_PATTERNS = [
    re.compile(r"\b(fix|repair|correct|resolve)\b.*\b(bug|crash|panic|deadlock|race|hang|leak|corrupt|regression|assert|fault|failure|broken)\b", re.I),
    re.compile(r"\b(bug|crash|panic|deadlock|race\s*condition|memory\s*leak|corruption|regression|assertion|kernel\s*panic)\b", re.I),
    re.compile(r"\b(workaround|hotfix|revert)\b", re.I),
    re.compile(r"\bFix\b.*:", re.I),
]

FEATURE_PATTERNS = [
    re.compile(r"\b(add|introduce|implement|new|support|enable)\b.*\b(feature|support|capability|functionality|driver|sysctl|ioctl|command|option)\b", re.I),
    re.compile(r"\b(merge|import)\b.*\b(from|contrib|vendor)\b", re.I),
    re.compile(r"\b(new|add)\s+(device|driver|arch|platform|syscall|module|service|interface)\b", re.I),
    re.compile(r"\b(update|upgrade)\b.*\b(to|version)\b.*\d+\.\d+.*major", re.I),
    re.compile(r"\bmajor\s+upgrade", re.I),
]

DEPENDENCY_PATTERNS = [
    re.compile(r"\b(update|upgrade|bump)\b.*\b(to|version|release)\b", re.I),
    re.compile(r"\b(dependency|depend|requires)\b", re.I),
    re.compile(r"\b(llvm|openssl|openssh|zfs|zlib|clang|gcc)\b.*\b(update|upgrade|import)\b", re.I),
]

TODO_PATTERNS = [
    re.compile(r"\b(TODO|FIXME|XXX|HACK|WORKAROUND)\b"),
    re.compile(r"\b(incomplete|unfinished|temporary|placeholder)\b", re.I),
]

CATEGORY_ORDER = ["security", "stability", "feature", "dependency"]


def run_cmd(cmd, cwd=None):
    try:
        result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=True)
        return result.returncode, result.stdout, result.stderr
    except subprocess.CalledProcessError as e:
        return e.returncode, (e.stdout or ""), (e.stderr or "")


def init_repos():
    REPOS_DIR.mkdir(exist_ok=True)
    for repo in REPOS:
        repo_dir = REPOS_DIR / repo["name"]
        if repo_dir.exists():
            print(f"  Updating {repo['name']}...")
            run_cmd(["git", "fetch", "origin", "--depth", "200"], cwd=repo_dir)
            run_cmd(["git", "reset", "--hard", "origin/main"], cwd=repo_dir)
        else:
            print(f"  Cloning {repo['name']}...")
            run_cmd(["git", "clone", "--depth", "200", repo["url"], str(repo_dir)])


def get_commits_since(repo_dir, since_date):
    cmd = [
        "git", "log",
        "--since", since_date.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "--pretty=format:%H|%an|%ad|%s",
        "--date=iso-strict"
    ]
    _, stdout, _ = run_cmd(cmd, cwd=repo_dir)

    commits = []
    for line in stdout.strip().split("\n"):
        if not line:
            continue
        parts = line.split("|", 3)
        if len(parts) == 4:
            commit_hash, author, date, message = parts
            commits.append({
                "hash": commit_hash,
                "author": author,
                "date": date,
                "message": message.strip()
            })
    return commits


def get_commit_body(repo_dir, commit_hash):
    cmd = ["git", "log", "-1", "--format=%B", commit_hash]
    _, stdout, _ = run_cmd(cmd, cwd=repo_dir)
    return stdout.strip()


def get_commit_files(repo_dir, commit_hash):
    cmd = ["git", "diff-tree", "--no-commit-id", "--name-only", "-r", commit_hash]
    _, stdout, _ = run_cmd(cmd, cwd=repo_dir)
    return [f for f in stdout.strip().split("\n") if f]


def is_trivial(commit, repo_name):
    message = commit["message"]
    for pat in TRIVIAL_PATTERNS:
        if pat.search(message):
            return True

    lower_msg = message.lower()
    trivial_indicators = [
        "bump port revision",
        "update pkg-plist",
        "regen pkg-plist",
        "mark broken",
        "mark deprecated",
        "chase rename",
    ]
    for ind in trivial_indicators:
        if ind in lower_msg:
            return True

    return False


def classify_commit(commit, repo_name):
    message = commit["message"]
    body = commit.get("body", "")
    full_text = message + "\n" + body

    for cat in CATEGORY_ORDER:
        if cat == "security":
            for pat in SECURITY_PATTERNS:
                if pat.search(full_text):
                    return cat
        elif cat == "stability":
            for pat in STABILITY_PATTERNS:
                if pat.search(full_text):
                    return cat
        elif cat == "feature":
            for pat in FEATURE_PATTERNS:
                if pat.search(full_text):
                    return cat
        elif cat == "dependency":
            for pat in DEPENDENCY_PATTERNS:
                if pat.search(full_text):
                    return cat

    for pat in TODO_PATTERNS:
        if pat.search(full_text):
            return "todo"

    return "other"


def is_significant(commit, repo_name):
    if commit["category"] in ("security", "stability", "feature"):
        return True

    message = commit["message"].lower()
    files = commit.get("files", [])

    significant_file_patterns = [
        re.compile(r"\.(c|h|cpp|hpp|rs|go|py|sh|pl|asm|s)$"),
        re.compile(r"^(Makefile|CMakeLists\.txt|meson\.build|Cargo\.toml)$"),
        re.compile(r"^(configure|config\.\w+)$"),
    ]
    for f in files:
        for pat in significant_file_patterns:
            if pat.search(f):
                return True

    if len(files) > 5:
        return True

    return False


def generate_summary(commit, repo_name):
    message = commit["message"]
    files = commit.get("files", [])
    body = commit.get("body", "")

    if len(message) > 120:
        message = message[:117] + "..."

    context = ""
    scope_hint = ""
    if files:
        top_dirs = set()
        for f in files[:5]:
            parts = f.split("/")
            if parts:
                top_dirs.add(parts[0])
        if top_dirs:
            scope_hint = " (" + ", ".join(sorted(top_dirs)[:3]) + ")"

    return f"{message}{scope_hint}"


def group_related(commits):
    groups = []
    used = set()

    for i, c1 in enumerate(commits):
        if i in used:
            continue
        group = [c1]
        used.add(i)

        msg1 = c1["message"].lower()
        files1 = c1.get("files", [])
        dirs1 = set(f.split("/")[0] for f in files1 if "/" in f)

        for j, c2 in enumerate(commits):
            if j in used:
                continue
            if c2["repo"] != c1["repo"]:
                continue
            msg2 = c2["message"].lower()
            files2 = c2.get("files", [])
            dirs2 = set(f.split("/")[0] for f in files2 if "/" in f)

            words1 = set(re.findall(r"\w{3,}", msg1))
            words2 = set(re.findall(r"\w{3,}", msg2))
            common_words = words1 & words2

            common_dirs = dirs1 & dirs2

            has_common_words = len(common_words) >= 3
            has_common_dirs = len(common_dirs) >= 1
            has_similar_prefix = msg1[:25] == msg2[:25]

            if has_common_words or has_common_dirs or has_similar_prefix:
                group.append(c2)
                used.add(j)

        groups.append(group)

    sorted_groups = sorted(groups, key=lambda g: len(g), reverse=True)
    return sorted_groups


def generate_changelog():
    tz = datetime.timezone(datetime.timedelta(hours=8))
    now = datetime.datetime.now(tz)
    since_date = now - datetime.timedelta(hours=24)

    print(f"  时间范围: {since_date.strftime('%Y-%m-%d %H:%M')} ~ {now.strftime('%Y-%m-%d %H:%M')} (东八区)")

    all_commits = []

    for repo in REPOS:
        repo_dir = REPOS_DIR / repo["name"]
        commits = get_commits_since(repo_dir, since_date)
        print(f"  {repo['name']}: {len(commits)} 条提交")

        for commit in commits:
            commit["repo"] = repo["name"]
            commit["body"] = get_commit_body(repo_dir, commit["hash"])
            commit["files"] = get_commit_files(repo_dir, commit["hash"])
            commit["category"] = classify_commit(commit, repo["name"])
            all_commits.append(commit)

    total = len(all_commits)
    print(f"  总计: {total} 条提交")

    significant = []
    category_counts = defaultdict(int)
    for c in all_commits:
        if is_trivial(c, c["repo"]):
            continue
        if is_significant(c, c["repo"]):
            significant.append(c)
            category_counts[c["category"]] += 1

    print(f"  过滤后有效提交: {len(significant)} 条")
    for cat, count in sorted(category_counts.items()):
        print(f"    {cat}: {count}")

    if not significant:
        content = "过去 24 小时内无重大变更记录。\n"
    else:
        content = f"# FreeBSD 变更日志 - {now.strftime('%Y-%m-%d')}\n\n"

        content += f"**覆盖时间范围**：{since_date.strftime('%Y-%m-%d %H:%M')} 至 {now.strftime('%Y-%m-%d %H:%M')} (东八区)\n\n"

        security_commits = [c for c in significant if c["category"] == "security"]
        stability_commits = [c for c in significant if c["category"] == "stability"]
        feature_commits = [c for c in significant if c["category"] == "feature"]
        dependency_commits = [c for c in significant if c["category"] == "dependency"]
        todo_commits = [c for c in significant if c["category"] == "todo"]

        sections = []

        if feature_commits:
            groups = group_related(feature_commits)
            section_content = f"## 重要合并\n\n"
            for group in groups[:3]:
                section_content += f"- **[{group[0]['repo']}]** {generate_summary(group[0], group[0]['repo'])} — *{group[0]['author']}*\n"
                if len(group) > 1:
                    section_content += f"  - _...及其他 {len(group) - 1} 项相关变更_\n"
            sections.append(section_content)

        if stability_commits:
            groups = group_related(stability_commits)
            section_content = f"## 稳定性与可靠性\n\n"
            for group in groups[:2]:
                section_content += f"- **[{group[0]['repo']}]** {generate_summary(group[0], group[0]['repo'])} — *{group[0]['author']}*\n"
                if len(group) > 1:
                    section_content += f"  - _...及其他 {len(group) - 1} 项相关变更_\n"
            sections.append(section_content)

        if security_commits or dependency_commits:
            combined = security_commits + dependency_commits
            groups = group_related(combined)
            section_content = f"## 安全与依赖\n\n"
            for group in groups[:2]:
                section_content += f"- **[{group[0]['repo']}]** {generate_summary(group[0], group[0]['repo'])} — *{group[0]['author']}*\n"
                if len(group) > 1:
                    section_content += f"  - _...及其他 {len(group) - 1} 项相关变更_\n"
            sections.append(section_content)



        result = content
        total_items = 0
        max_total_items = 8

        for section in sections:
            lines = section.strip().split('\n')
            items_in_section = sum(1 for l in lines if l.startswith('- **['))
            if total_items + items_in_section <= max_total_items:
                result += section + "\n"
                total_items += items_in_section
            else:
                remaining = max_total_items - total_items
                if remaining > 0:
                    filtered_lines = []
                    item_count = 0
                    for l in lines:
                        if l.startswith('- **['):
                            if item_count < remaining:
                                filtered_lines.append(l)
                                item_count += 1
                            else:
                                break
                        elif l.startswith('  - _') and item_count > 0:
                            filtered_lines.append(l)
                        elif l.startswith('##'):
                            filtered_lines.append(l)
                    result += '\n'.join(filtered_lines) + "\n\n"
                break

        follow_up_items = []
        if todo_commits:
            for commit in todo_commits[:2]:
                follow_up_items.append(f"- **[{commit['repo']}]** {commit['message'][:80]} — 包含 TODO/FIXME，建议后续跟进")

        for cat in ["security", "stability"]:
            category_items = [c for c in significant if c["category"] == cat]
            for commit in category_items[:2]:
                if len(follow_up_items) >= 3:
                    break
                if "fix" in commit["message"].lower() or "repair" in commit["message"].lower():
                    follow_up_items.append(f"- **[{commit['repo']}]** {commit['message'][:80]} — 涉及关键区域修复，建议验证回归")
            if len(follow_up_items) >= 3:
                break

        if len(follow_up_items) < 3:
            for commit in significant:
                if len(follow_up_items) >= 3:
                    break
                if commit["repo"] == "freebsd-src" and len(commit.get("files", [])) > 10:
                    follow_up_items.append(f"- **[{commit['repo']}]** {commit['message'][:80]} — 大规模变更，建议关注发布风险")

        if follow_up_items:
            result += "## 需要关注\n\n"
            for item in follow_up_items[:3]:
                result += item + "\n"
            result += "\n"

        content = result

    OUTPUT_DIR.mkdir(exist_ok=True)
    output_file = OUTPUT_DIR / f"{now.strftime('%Y-%m-%d')}.md"
    output_file.write_text(content, encoding="utf-8")

    print(f"\n  变更日志已生成: {output_file}")
    return output_file


def main():
    print("=== FreeBSD 变更日志生成器 ===")
    print()
    print("[1/2] 准备仓库...")
    init_repos()
    print()
    print("[2/2] 分析提交并生成报告...")
    generate_changelog()
    print()
    print("=== 完成 ===")


if __name__ == "__main__":
    main()