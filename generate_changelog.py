#!/usr/bin/env python3
import os
import sys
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
BASE_DIR = Path(__file__).resolve().parent
REPOS_DIR = Path(os.environ.get("FREEBSD_CHANGELOG_REPOS_DIR", str(BASE_DIR / "repos")))
OUTPUT_DIR = Path(os.environ.get("FREEBSD_CHANGELOG_OUTPUT_DIR", str(BASE_DIR / "output")))

TZ = datetime.timezone(datetime.timedelta(hours=8))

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
    re.compile(r"\b(bug|crash|panic|deadlock|race\s*condition|memory\s+leak|corruption|regression|assertion|kernel\s*panic)\b", re.I),
    re.compile(r"\b(workaround|hotfix|revert)\b", re.I),
]

FEATURE_PATTERNS = [
    re.compile(r"\b(add|introduce|implement|new|support|enable)\b.*\b(feature|support|capability|functionality|driver|sysctl|ioctl|command|option)\b", re.I),
    re.compile(r"\b(merge|import)\b.*\b(from|contrib|vendor)\b", re.I),
    re.compile(r"\b(update|upgrade)\b.*\b(to|version)\b.*\d+\.\d+", re.I),
    re.compile(r"\b(new|add)\s+(device|driver|arch|platform|syscall)\b", re.I),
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

SOURCE_SUFFIX_PATTERN = re.compile(r"\.(c|h|cpp|hpp|rs|go|py|sh|pl|asm|s)$", re.I)
TOPLEVEL_BUILD_PATTERN = re.compile(r"^(Makefile|CMakeLists\.txt|meson\.build|Cargo\.toml|configure)$")
PORTS_ONLY_PATTERN = re.compile(r"^.*Makefile$|^.*distinfo$|^.*pkg-plist$|^.*pkg-descr$")


def compute_window(now=None):
    if now is None:
        now = datetime.datetime.now(TZ)
    since = now - datetime.timedelta(hours=24)
    return now, since


def format_since_iso(since):
    return since.strftime("%Y-%m-%dT%H:%M:%S+0800")


def run_cmd(cmd, cwd=None):
    try:
        result = subprocess.run(
            cmd, cwd=cwd, capture_output=True, text=True, check=True
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.CalledProcessError as e:
        stderr_out = (e.stderr or "").strip()
        cmd_str = " ".join(str(c) for c in cmd)
        sys.stderr.write(f"[ERROR] 命令失败 (exit {e.returncode}): {cmd_str}\n")
        if stderr_out:
            sys.stderr.write(f"        stderr: {stderr_out}\n")
        return e.returncode, (e.stdout or ""), (e.stderr or "")
    except FileNotFoundError as e:
        sys.stderr.write(f"[ERROR] 找不到可执行文件: {cmd[0]} ({e})\n")
        return 127, "", str(e)
    except Exception as e:
        sys.stderr.write(f"[ERROR] 运行命令时发生未知错误: {e}\n")
        return 1, "", str(e)


def detect_default_branch(repo_dir):
    rc, stdout, _ = run_cmd(
        ["git", "symbolic-ref", "--short", "refs/remotes/origin/HEAD"],
        cwd=repo_dir,
    )
    if rc == 0 and stdout:
        ref = stdout.strip()
        if ref.startswith("origin/"):
            return ref
        if ref:
            return f"origin/{ref}"
    sys.stderr.write(f"[WARN] 无法探测默认分支，回退到 origin/main\n")
    return "origin/main"


def init_repos():
    try:
        REPOS_DIR.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        sys.stderr.write(f"[ERROR] 无法创建仓库目录 {REPOS_DIR}: {e}\n")
        sys.exit(1)

    for repo in REPOS:
        repo_dir = REPOS_DIR / repo["name"]
        if repo_dir.exists():
            print(f"  Updating {repo['name']}...")
            rc, _, _ = run_cmd(["git", "fetch", "origin", "--depth", "200"], cwd=repo_dir)
            if rc != 0:
                sys.stderr.write(f"[ERROR] 仓库 {repo['name']} fetch 失败\n")
                sys.exit(1)
            default = detect_default_branch(repo_dir)
            rc, _, _ = run_cmd(["git", "reset", "--hard", default], cwd=repo_dir)
            if rc != 0:
                sys.stderr.write(f"[ERROR] 仓库 {repo['name']} reset 失败\n")
                sys.exit(1)
        else:
            print(f"  Cloning {repo['name']}...")
            rc, _, _ = run_cmd(["git", "clone", "--depth", "200", repo["url"], str(repo_dir)])
            if rc != 0:
                sys.stderr.write(f"[ERROR] 仓库 {repo['name']} clone 失败\n")
                sys.exit(1)


def get_commits_since(repo_dir, since_date):
    cmd = [
        "git", "log",
        "--since", format_since_iso(since_date),
        "--pretty=format:%H|%an|%ad|%s",
        "--date=iso-strict",
    ]
    rc, stdout, _ = run_cmd(cmd, cwd=repo_dir)
    if rc != 0:
        sys.stderr.write(f"[ERROR] git log 失败于 {repo_dir}\n")
        return []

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
                "message": message.strip(),
            })
    return commits


def get_commit_body(repo_dir, commit_hash):
    _, stdout, _ = run_cmd(["git", "log", "-1", "--format=%B", commit_hash], cwd=repo_dir)
    return stdout.strip()


def get_commit_files(repo_dir, commit_hash):
    _, stdout, _ = run_cmd(
        ["git", "diff-tree", "--no-commit-id", "--name-only", "-r", commit_hash],
        cwd=repo_dir,
    )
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

    pattern_map = {
        "security": SECURITY_PATTERNS,
        "stability": STABILITY_PATTERNS,
        "feature": FEATURE_PATTERNS,
        "dependency": DEPENDENCY_PATTERNS,
    }

    for cat in CATEGORY_ORDER:
        for pat in pattern_map[cat]:
            if pat.search(full_text):
                return cat

    for pat in TODO_PATTERNS:
        if pat.search(full_text):
            return "todo"

    return "other"


def _all_files_ports_only(files):
    if not files:
        return False
    for f in files:
        if not PORTS_ONLY_PATTERN.match(f):
            return False
    return True


def _has_source_or_build_file(files):
    for f in files:
        if SOURCE_SUFFIX_PATTERN.search(f):
            return True
        if TOPLEVEL_BUILD_PATTERN.match(f):
            return True
    return False


def is_significant(commit, repo_name):
    if commit["category"] in ("security", "stability", "feature"):
        return True

    files = commit.get("files", [])

    if repo_name == "freebsd-ports":
        if _all_files_ports_only(files):
            return False

    if _has_source_or_build_file(files):
        return True

    if len(files) >= 6:
        return True

    return False


def compute_relevance(commit):
    category_rank = {
        "security": 0,
        "stability": 1,
        "feature": 2,
        "dependency": 3,
        "todo": 4,
        "other": 5,
    }
    files_len = len(commit.get("files", []))
    return (category_rank.get(commit["category"], 9), -files_len)


def generate_summary(commit, repo_name):
    message = commit["message"]
    files = commit.get("files", [])

    if len(message) > 120:
        message = message[:117] + "..."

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


def format_bullet(commit):
    summary = generate_summary(commit, commit["repo"])
    short_hash = commit["hash"][:8] if commit.get("hash") else "????????"
    author = commit.get("author", "unknown")
    line = f"- **[{commit['repo']}]** {summary} (commit: {short_hash}) — *{author}*"
    return soft_wrap_line(line)


def soft_wrap_line(line, limit=160):
    if len(line) <= limit:
        return line
    idx = 0
    out = []
    while idx < len(line):
        remaining = line[idx:]
        if len(remaining) <= limit:
            out.append(remaining)
            break
        cut_at = -1
        space_count = 0
        for i, ch in enumerate(remaining[: limit + 1]):
            if ch == " ":
                space_count += 1
                if space_count == 2:
                    cut_at = i
                    break
        if cut_at <= 0:
            cut_at = remaining.rfind(" ", 0, limit)
            if cut_at <= 0:
                cut_at = limit
        out.append(remaining[:cut_at])
        idx += cut_at + 1
    return "\n".join(out)


def group_related(commits):
    groups = []
    used = set()

    for i, c1 in enumerate(commits):
        if i in used:
            continue
        group = [c1]
        used.add(i)

        msg1 = c1["message"].lower()
        for j, c2 in enumerate(commits):
            if j in used:
                continue
            if c2["repo"] != c1["repo"]:
                continue
            msg2 = c2["message"].lower()
            words1 = set(re.findall(r"\w{4,}", msg1))
            words2 = set(re.findall(r"\w{4,}", msg2))
            common = words1 & words2
            if len(common) >= 2:
                group.append(c2)
                used.add(j)

        groups.append(group)

    return groups


def build_sections(significant):
    buckets = defaultdict(list)
    for c in significant:
        buckets[c["category"]].append(c)

    return {
        "feature": buckets.get("feature", []),
        "stability": buckets.get("stability", []),
        "security": buckets.get("security", []),
        "dependency": buckets.get("dependency", []),
        "other": buckets.get("other", []),
        "todo": buckets.get("todo", []),
    }


def render_bullets_for_section(commits_list, max_items):
    sorted_commits = sorted(commits_list, key=compute_relevance)[:max_items]
    lines = []
    for commit in sorted_commits:
        lines.append(format_bullet(commit))
    return lines


def count_total_bullets(section_lists, per_section_default):
    total = 0
    for lst in section_lists:
        total += min(len(lst), per_section_default)
    return total


def compute_cap_per_section(total_commits, target_max=8, default=2):
    if total_commits <= target_max:
        return default
    cap = max(1, target_max // max(1, total_commits // default + (1 if total_commits % default else 0)))
    return cap


def render_markdown(significant, now, since_date):
    if not significant:
        return "过去 24 小时内无重大变更记录。\n"

    sections = build_sections(significant)

    section_defs = [
        ("重要合并", sections["feature"]),
        ("稳定性与可靠性", sections["stability"]),
        ("安全与依赖", sections["security"] + sections["dependency"]),
        ("其他值得关注的变更", sections["other"]),
    ]

    max_items_per_section = 2
    non_empty = [(title, lst) for title, lst in section_defs if lst]
    candidate_total = sum(min(len(lst), max_items_per_section) for _, lst in non_empty)
    todo_limit = min(len(sections["todo"]), 3)

    while candidate_total > 8 and max_items_per_section > 1:
        max_items_per_section -= 1
        candidate_total = sum(min(len(lst), max_items_per_section) for _, lst in non_empty)

    content = f"# FreeBSD 变更日志 - {now.strftime('%Y-%m-%d')}\n\n"
    content += f"**覆盖时间范围**：{since_date.strftime('%Y-%m-%d %H:%M')} 至 {now.strftime('%Y-%m-%d %H:%M')} (东八区)\n\n"

    for title, lst in non_empty:
        lines = render_bullets_for_section(lst, max_items_per_section)
        if not lines:
            continue
        content += f"## {title}\n\n"
        for line in lines:
            content += line + "\n"
        content += "\n"

    if sections["todo"]:
        sorted_todo = sorted(sections["todo"], key=compute_relevance)[:todo_limit]
        content += "## 需要关注\n\n"
        for commit in sorted_todo:
            content += format_bullet(commit) + "\n"
        content += "\n"

    return content


def generate_changelog():
    now, since_date = compute_window()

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

    content = render_markdown(significant, now, since_date)

    try:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        sys.stderr.write(f"[ERROR] 无法创建输出目录 {OUTPUT_DIR}: {e}\n")
        sys.exit(1)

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
    try:
        generate_changelog()
    except Exception as e:
        sys.stderr.write(f"[ERROR] 生成变更日志时发生异常: {e}\n")
        sys.exit(1)
    print()
    print("=== 完成 ===")


if __name__ == "__main__":
    main()
