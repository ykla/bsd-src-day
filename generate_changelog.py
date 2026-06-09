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

RISKY_PATTERNS = [
    re.compile(r"\bABI\b"),
    re.compile(r"\b(break(ing)?|incompatible|regression)\b", re.I),
    re.compile(r"\b(rename|chase)\b", re.I),
    re.compile(r"\b(remove|delete|drop)\b.*\b(support|api|compat)\b", re.I),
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

    # 截断标题到合适长度,避免过长
    if len(message) > 100:
        message = message[:97] + "..."

    return message


def group_related(commits):
    """按仓库内路径前缀或关键词进行分组。策略:
    1. freebsd-src 按顶层目录 (sys/, libexec/, contrib/, crypto/, usr.bin/, tests/ 等) 聚合
    2. freebsd-ports 按二级类别 (security/, www/, net/, x11/, audio/ 等) 聚合
       同类别内若属于同一主软件包(Samba、Apache、krb5、Firefox、py-* 等)则进一步合并
    3. freebsd-doc 按语言/章节聚合
    4. 其它情况按作者聚合
    """
    if not commits:
        return []

    groups = []
    used = [False] * len(commits)

    def src_topic(c):
        files = c.get("files", [])
        for f in files[:3]:
            top = f.split("/", 1)[0]
            if top in ("sys", "lib", "libexec", "usr.bin", "usr.sbin",
                       "contrib", "crypto", "bin", "sbin", "tests",
                       "share", "tools", "etc"):
                return "src/" + top
        return "src/misc"

    def ports_topic(c):
        files = c.get("files", [])
        categories = set()
        pkg_roots = set()
        for f in files[:3]:
            parts = f.split("/")
            if len(parts) >= 2:
                categories.add(parts[0])
                pkg_roots.add("/".join(parts[:2]))
        if categories:
            return "ports/" + "/".join(sorted(categories))
        return "ports/misc"

    def doc_topic(c):
        files = c.get("files", [])
        for f in files[:3]:
            parts = f.split("/", 1)
            if parts:
                return "doc/" + parts[0]
        return "doc/misc"

    def topic_key(c):
        repo = c["repo"]
        if repo == "freebsd-src":
            return src_topic(c)
        if repo == "freebsd-ports":
            return ports_topic(c)
        if repo == "freebsd-doc":
            return doc_topic(c)
        return c["author"]

    buckets = {}
    for i, c in enumerate(commits):
        key = (c["repo"], topic_key(c))
        buckets.setdefault(key, []).append(i)

    # 对 buckets 中条目数过多的(如 security 类别),再按关键词关键词重合细分组
    for (repo, tkey), indices in buckets.items():
        if len(indices) <= 5:
            groups.append([commits[i] for i in indices])
            continue
        # 关键词重叠子分组:取标题前 4 个单词或包名做二次 key
        sub = {}
        for i in indices:
            c = commits[i]
            msg = c["message"].lower()
            # ports 下取二级路径作为子 key 已足够,但对 security 类别还要再看标题关键词
            m = re.search(r"(cve-\d{4}-\d+|samba|apache|openssl|llvm|clang|krb5|firefox|chromium|nginx|python|ruby|rust|node|php|postgresql|mysql|linux-|vuxml|wpa_|nebula|fizz|rsync|cowrie)", msg)
            if m:
                sk = m.group(1)
            else:
                words = re.findall(r"\w{4,}", msg)[:2]
                sk = "+".join(words) if words else "misc"
            sub.setdefault(sk, []).append(i)
        for sk, si in sub.items():
            groups.append([commits[i] for i in si])

    return groups


def summarize_group(group, repo_name):
    """对一组相关提交生成一个精炼的条目。
    单条提交直接展示;多条提交以主题化描述,保持每一条陈述基于提交证据。
    """
    if len(group) == 1:
        c = group[0]
        summary = generate_summary(c, c["repo"])
        author = f" — *{c['author']}*" if c.get("author") else ""
        return f"- **[{c['repo']}]** {summary}{author}"

    # 多提交聚合:组内取代表性提交清单式展示,作者在最后一行给出数量提示
    # 按标题长度排序(较长的通常更具描述性)
    sorted_group = sorted(group, key=lambda c: -len(c["message"]))
    top_n = min(3, len(group))
    top = sorted_group[:top_n]
    lines = []
    intro = f"- **[{group[0]['repo']}]** "
    for idx, c in enumerate(top):
        author = f" — *{c['author']}*" if c.get("author") else ""
        lines.append(intro + generate_summary(c, c["repo"]) + author)
        intro = "  + "

    rest = len(group) - len(top)
    if rest > 0:
        lines.append(f"  + 同主题其他 {rest} 项相关变更已归并")
    return "\n".join(lines)


def pick_top_groups(groups, max_items):
    """在每个主题内,选出最具代表性的分组(优先选择:安全 > 多提交 > 更早)。
    实际以组大小降序 + 标题关键字启发式。
    """
    scored = []
    for idx, g in enumerate(groups):
        score = len(g) * 10
        # 安全关键字优先
        if any(re.search(r"(cve-\d|security|vulnerability|overflow|uaf|use-after-free|double-free|privilege|sandbox|rce|dos)",
                         (c["message"] + " " + c.get("body", "")).lower()) for c in g):
            score += 100
        # bugfix 优先
        if any(re.search(r"(fix|crash|panic|assert|deadlock|leak|regression)",
                         (c["message"] + " " + c.get("body", "")).lower()) for c in g):
            score += 30
        scored.append((score, idx, g))
    scored.sort(key=lambda t: (-t[0], t[1]))
    return [g for _, _, g in scored[:max_items]]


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

    # 识别「需要关注」的高风险条目
    followups = []
    for c in all_commits:
        if is_trivial(c, c["repo"]):
            continue
        full_text = (c["message"] + "\n" + c.get("body", "")).lower()
        risky = False
        for pat in TODO_PATTERNS + RISKY_PATTERNS:
            if pat.search(full_text):
                risky = True
                break
        # 大改动也标记(涉及文件数 > 15 或修改路径跨越多个顶层目录)
        files = c.get("files", []) or []
        if len(files) >= 15:
            risky = True
        top_dirs = {f.split("/", 1)[0] for f in files if "/" in f}
        if len(top_dirs) >= 4:
            risky = True
        if risky:
            followups.append(c)

    if not significant:
        content = "过去 24 小时内无重大变更记录。\n"
    else:
        content = f"# FreeBSD 变更日志 - {now.strftime('%Y-%m-%d')}\n\n"
        content += f"**覆盖时间范围**: {since_date.strftime('%Y-%m-%d %H:%M')} 至 {now.strftime('%Y-%m-%d %H:%M')} (东八区)  \n"
        content += f"**原始提交**: {len(all_commits)} 条, 过滤后有效 {len(significant)} 条  \n"
        content += f"**涉及仓库**: " + ", ".join(sorted({c['repo'] for c in significant})) + "\n\n"

        security_commits = [c for c in significant if c["category"] == "security"]
        stability_commits = [c for c in significant if c["category"] == "stability"]
        feature_commits = [c for c in significant if c["category"] == "feature"]
        dependency_commits = [c for c in significant if c["category"] == "dependency"]

        # 目标总条目: 4-8 条。按主题平分,每类 1-2 组。
        MAX_TOTAL_ITEMS = 6
        SECTIONS = [
            ("重要合并", feature_commits, 2),
            ("稳定性与可靠性", stability_commits, 2),
            ("安全与依赖", security_commits + dependency_commits, 2),
        ]

        result = content
        total_items_emitted = 0

        for title, commit_list, quota in SECTIONS:
            if not commit_list:
                continue
            if total_items_emitted >= MAX_TOTAL_ITEMS:
                break
            groups = group_related(commit_list)
            top_groups = pick_top_groups(groups, quota)
            if not top_groups:
                continue
            result += f"## {title}\n\n"
            for g in top_groups:
                if total_items_emitted >= MAX_TOTAL_ITEMS:
                    break
                result += summarize_group(g, g[0]["repo"]) + "\n"
                total_items_emitted += 1
            result += "\n"

        # 若上述配额未用尽,追加「其他值得关注」
        other_commits = [c for c in significant if c["category"] == "other"]
        if other_commits and total_items_emitted < MAX_TOTAL_ITEMS:
            groups = group_related(other_commits)
            top_groups = pick_top_groups(groups, MAX_TOTAL_ITEMS - total_items_emitted)
            if top_groups:
                result += "## 其他值得关注\n\n"
                for g in top_groups:
                    result += summarize_group(g, g[0]["repo"]) + "\n"
                    total_items_emitted += 1
                result += "\n"

        # 「需要关注」区块: 从 followups 中取最多 3 条(去重,避免已在上方的 commit)
        seen_hashes = {c["hash"] for sec in (security_commits, stability_commits, feature_commits, dependency_commits) for c in sec}
        extra_followups = [c for c in followups if c["hash"] not in seen_hashes]
        combined_followup = followups[:0]  # 空列表
        # 优先展示当前还未列入主体的 followups,再补充来自主体的高风险条目
        combined_followup = extra_followups[:3] if extra_followups else followups[:3]
        if combined_followup:
            result += "## 需要关注\n\n"
            # 去重
            seen = set()
            unique = []
            for c in combined_followup:
                if c["hash"] in seen:
                    continue
                seen.add(c["hash"])
                unique.append(c)
            for c in unique[:3]:
                reason = []
                full_text = (c["message"] + "\n" + c.get("body", "")).lower()
                for pat in TODO_PATTERNS:
                    if pat.search(full_text):
                        reason.append("含 TODO/FIXME")
                        break
                for pat in RISKY_PATTERNS:
                    if pat.search(full_text):
                        reason.append("可能回归/破坏性")
                        break
                files = c.get("files", []) or []
                if len(files) >= 15:
                    reason.append(f"涉及 {len(files)} 个文件")
                if not reason:
                    reason.append("高风险改动")
                result += f"- **[{c['repo']}]** {c['message'][:90]} — *{c['author']}*  ({'; '.join(reason)})\n"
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