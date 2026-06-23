import datetime
import re
from collections import defaultdict
from .config import REPOS, REPOS_DIR, OUTPUT_DIR, BASE_DIR
from .git_utils import (
    init_repos,
    get_commits_since,
    get_commit_body,
    get_commit_files,
)
from .classifier import classify_commit, is_trivial, is_significant

STOP_WORDS = {
    "the", "and", "for", "with", "from", "update", "fix", "add", "new", "bump",
    "this", "that", "have", "has", "been", "were", "was", "are", "not", "but",
    "all", "can", "will", "would", "could", "should", "may", "might", "must",
    "when", "where", "what", "which", "who", "whom", "how", "why", "also",
    "more", "most", "less", "least", "many", "much", "some", "any", "each",
    "every", "both", "few", "several", "than", "then", "just", "only", "very",
    "into", "about", "after", "before", "between", "through", "during",
    "without", "within", "along", "across", "behind", "below", "above",
    "under", "over", "again", "further", "once", "here", "there", "other",
    "each", "because", "while", "although", "though", "since", "until",
    "unless", "however", "therefore", "thus", "hence", "still", "even",
    "make", "made", "make", "take", "took", "get", "got", "give", "gave",
    "find", "found", "come", "came", "see", "saw", "know", "knew", "think",
    "thought", "want", "wanted", "use", "used", "try", "tried", "work",
    "worked", "call", "called", "keep", "kept", "let", "lets", "begin",
    "began", "seem", "seemed", "help", "helped", "show", "showed", "turn",
    "turned", "move", "moved", "live", "lived", "believe", "believed",
    "bring", "brought", "happen", "happened", "write", "wrote", "provide",
    "provided", "sit", "sat", "stand", "stood", "lose", "lost", "pay",
    "paid", "meet", "met", "include", "included", "continue", "continued",
    "set", "sets", "learn", "learned", "change", "changed", "lead", "led",
    "understand", "understood", "watch", "watched", "follow", "followed",
    "stop", "stopped", "create", "created", "speak", "spoke", "read",
    "allow", "allowed", "spend", "spent", "grow", "grew", "open", "opened",
    "walk", "walked", "win", "won", "offer", "offered", "remember",
    "remembered", "love", "loved", "consider", "considered", "appear",
    "appeared", "buy", "bought", "wait", "waited", "serve", "served", "die",
    "died", "send", "sent", "build", "built", "stay", "stayed", "fall",
    "fell", "cut", "cuts", "reach", "reached", "kill", "killed", "remain",
    "remained", "suggest", "suggested", "raise", "raised", "pass", "passed",
    "sell", "sold", "require", "required", "report", "reported", "decide",
    "decided", "pull", "pulled", "develop", "developed", "improve",
    "improved", "introduce", "introduced", "update", "updated", "fix",
    "fixed", "add", "added", "remove", "removed", "replace", "replaced",
    "modify", "modified", "change", "changed", "clean", "cleaned", "move",
    "moved", "rename", "renamed", "delete", "deleted", "restore", "restored",
    "backport", "backported", "merge", "merged", "revert", "reverted",
    "import", "imported", "export", "exported", "upgrade", "upgraded",
    "downgrade", "downgraded", "install", "installed", "uninstall",
    "uninstalled", "configure", "configured", "enable", "enabled", "disable",
    "disabled", "support", "supported", "implement", "implemented", "fix",
    "bug", "bugfix", "patch", "release", "version", "port", "ports", "src",
    "doc", "docs", "documentation", "test", "tests", "testing", "tested",
}

FRAGILE_DIRS_SRC = [
    "sys/kern/",
    "sys/net/",
    "sys/vm/",
    "sys/fs/",
    "lib/libc/",
]

FRAGILE_DIRS_PORTS = [
    "security/",
    "lang/",
    "devel/llvm",
    "www/chromium",
]

MISSING_TEST_PATTERNS = [
    re.compile(r"needs?\s+test", re.I),
    re.compile(r"needs?\s+testing", re.I),
    re.compile(r"no\s+test", re.I),
    re.compile(r"untested", re.I),
]

REGRESSION_RISK_PATTERNS = [
    re.compile(r"\bregression\b", re.I),
    re.compile(r"\brisk\b", re.I),
    re.compile(r"\bmay\s+break\b", re.I),
    re.compile(r"\bbreak(s|ing)?\b", re.I),
]

TODO_FOLLOWUP_PATTERNS = [
    re.compile(r"\b(TODO|FIXME|XXX|HACK|WORKAROUND)\b"),
]

SECURITY_PATTERNS = [
    re.compile(r"\b(security|cve-\d{4}-\d+|vulnerability|exploit)\b", re.I),
]


def get_commit_hash_short(commit):
    commit_hash = commit.get("hash", "")
    return commit_hash[:7] if commit_hash else ""


def get_top_dirs(files, repo_name=None):
    if not files:
        return set()
    
    top_dirs = set()
    for f in files:
        parts = f.split("/")
        if not parts:
            continue
        if repo_name == "freebsd-src":
            if parts[0] in ("sys", "usr.bin", "usr.sbin", "lib", "usr.lib"):
                if len(parts) >= 2:
                    top_dirs.add(f"{parts[0]}/{parts[1]}")
                else:
                    top_dirs.add(parts[0])
            else:
                top_dirs.add(parts[0])
        elif repo_name == "freebsd-ports":
            if len(parts) >= 1:
                top_dirs.add(parts[0])
            if len(parts) >= 2:
                top_dirs.add(f"{parts[0]}/{parts[1]}")
        else:
            top_dirs.add(parts[0])
    
    return top_dirs


def _get_dir_levels(files, repo_name=None):
    if not files:
        return set(), set()
    
    level1 = set()
    level2 = set()
    
    for f in files:
        parts = f.split("/")
        if not parts:
            continue
        
        if repo_name == "freebsd-src":
            if parts[0] in ("sys", "usr.bin", "usr.sbin", "lib", "usr.lib"):
                level1.add(parts[0])
                if len(parts) >= 2:
                    level2.add(f"{parts[0]}/{parts[1]}")
            else:
                level1.add(parts[0])
        elif repo_name == "freebsd-ports":
            if len(parts) >= 1:
                level1.add(parts[0])
            if len(parts) >= 2:
                level2.add(f"{parts[0]}/{parts[1]}")
        else:
            level1.add(parts[0])
    
    return level1, level2


def extract_keywords(text):
    words = re.findall(r"\b[a-zA-Z]{4,}\b", text.lower())
    keywords = set()
    for w in words:
        if w not in STOP_WORDS:
            keywords.add(w)
    return keywords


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


def _commits_share_top_dir(c1, c2):
    repo = c1.get("repo", "")
    files1 = c1.get("files", [])
    files2 = c2.get("files", [])
    if not files1 or not files2:
        return False
    dirs1 = get_top_dirs(files1, repo)
    dirs2 = get_top_dirs(files2, repo)
    return len(dirs1 & dirs2) > 0


def _commits_keyword_overlap(c1, c2, min_overlap=2):
    msg1 = c1.get("message", "")
    msg2 = c2.get("message", "")
    body1 = c1.get("body", "")
    body2 = c2.get("body", "")
    kw1 = extract_keywords(msg1 + " " + body1)
    kw2 = extract_keywords(msg2 + " " + body2)
    return len(kw1 & kw2) >= min_overlap


def _should_group(c1, c2):
    if c1.get("repo") != c2.get("repo"):
        return False
    
    repo = c1.get("repo", "")
    files1 = c1.get("files", [])
    files2 = c2.get("files", [])
    
    if files1 and files2:
        l1_1, l2_1 = _get_dir_levels(files1, repo)
        l1_2, l2_2 = _get_dir_levels(files2, repo)
        
        shared_l2 = l2_1 & l2_2
        if shared_l2:
            return True
        
        shared_l1 = l1_1 & l1_2
        if shared_l1:
            kw1 = extract_keywords(c1.get("message", "") + " " + c1.get("body", ""))
            kw2 = extract_keywords(c2.get("message", "") + " " + c2.get("body", ""))
            if len(kw1 & kw2) >= 1:
                return True
            return False
    
    if _commits_keyword_overlap(c1, c2, min_overlap=2):
        return True
    
    return False


def group_related(commits):
    groups = []
    used = set()

    for i, c1 in enumerate(commits):
        if i in used:
            continue
        group = [c1]
        used.add(i)

        changed = True
        while changed:
            changed = False
            for j, c2 in enumerate(commits):
                if j in used:
                    continue
                for c_in_group in group:
                    if _should_group(c_in_group, c2):
                        group.append(c2)
                        used.add(j)
                        changed = True
                        break

        groups.append(group)

    def group_sort_key(group):
        group_size = len(group)
        latest_date = ""
        for c in group:
            d = c.get("date", "")
            if d > latest_date:
                latest_date = d
        return (-group_size, latest_date)

    groups.sort(key=group_sort_key, reverse=False)
    return groups


def generate_group_summary(group):
    if not group:
        return ""
    
    main_commit = group[0]
    message = main_commit.get("message", "")
    repo = main_commit.get("repo", "")
    
    if len(message) > 120:
        message = message[:117] + "..."
    
    all_files = []
    for commit in group:
        all_files.extend(commit.get("files", []))
    
    scope_hint = ""
    if all_files:
        top_dirs = get_top_dirs(all_files, repo)
        if top_dirs:
            sorted_dirs = sorted(top_dirs)[:3]
            scope_hint = " (" + ", ".join(sorted_dirs) + ")"
    
    if len(group) == 1:
        return f"{message}{scope_hint}"
    else:
        return f"{message}{scope_hint} 等 {len(group)} 项相关变更"


def _is_fragile_area(commit):
    repo = commit.get("repo", "")
    files = commit.get("files", [])
    if not files:
        return False
    
    if repo == "freebsd-src":
        for f in files:
            for fragile in FRAGILE_DIRS_SRC:
                if f.startswith(fragile):
                    return True
    elif repo == "freebsd-ports":
        for f in files:
            for fragile in FRAGILE_DIRS_PORTS:
                if f.startswith(fragile):
                    return True
    return False


def _has_missing_test(commit):
    full_text = commit.get("message", "") + "\n" + commit.get("body", "")
    for pat in MISSING_TEST_PATTERNS:
        if pat.search(full_text):
            return True
    return False


def _has_todo(commit):
    full_text = commit.get("message", "") + "\n" + commit.get("body", "")
    for pat in TODO_FOLLOWUP_PATTERNS:
        if pat.search(full_text):
            return True
    return False


def _has_security_related(commit):
    full_text = commit.get("message", "") + "\n" + commit.get("body", "")
    for pat in SECURITY_PATTERNS:
        if pat.search(full_text):
            return True
    return False


def _has_regression_risk(commit):
    full_text = commit.get("message", "") + "\n" + commit.get("body", "")
    for pat in REGRESSION_RISK_PATTERNS:
        if pat.search(full_text):
            return True
    return False


def _is_major_version_bump(commit):
    if commit.get("repo") != "freebsd-ports":
        return False
    message = commit.get("message", "")
    pattern = re.compile(
        r"bump.*(?:to|version)?\s*(\d+)\.(\d+)",
        re.I
    )
    match = pattern.search(message)
    if match:
        return True
    simple_pattern = re.compile(r"\bupdate\s+(?:to|version)\s+(\d+)\.\d+\b", re.I)
    if simple_pattern.search(message):
        return True
    return False


def _get_followup_reasons(commit):
    reasons = []
    
    if _has_security_related(commit):
        reasons.append("涉及安全相关内容，需重点关注")
    
    if _is_fragile_area(commit):
        repo = commit.get("repo", "")
        if repo == "freebsd-src":
            reasons.append("修改了内核/网络栈/文件系统等核心代码，建议关注回归风险")
        elif repo == "freebsd-ports":
            reasons.append("修改了关键分类端口，建议关注构建稳定性")
        else:
            reasons.append("修改了高风险区域，建议关注")
    
    if _has_missing_test(commit):
        reasons.append("缺少测试覆盖，建议补充验证")
    
    if _has_todo(commit):
        reasons.append("包含 TODO/FIXME 标记，需后续跟进")
    
    if _has_regression_risk(commit):
        reasons.append("提及回归风险，建议关注验证结果")
    
    if _is_major_version_bump(commit):
        reasons.append("大版本升级，建议关注兼容性问题")
    
    return reasons


def _calculate_risk_score(commit):
    score = 0
    
    if _has_security_related(commit):
        score += 3
    
    if _is_fragile_area(commit):
        score += 2
    
    if _has_missing_test(commit):
        score += 2
    
    if _has_todo(commit):
        score += 1
    
    if _has_regression_risk(commit):
        score += 1
    
    if _is_major_version_bump(commit):
        score += 1
    
    return score


def get_followups(commits, top_n=3):
    followups = []
    
    for commit in commits:
        reasons = _get_followup_reasons(commit)
        if not reasons:
            continue
        
        score = _calculate_risk_score(commit)
        followups.append({
            "commit": commit,
            "score": score,
            "reasons": reasons,
        })
    
    followups.sort(key=lambda x: (-x["score"], x["commit"].get("date", "")), reverse=False)
    
    return followups[:top_n]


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

        feature_commits = [c for c in significant if c["category"] == "feature"]
        stability_commits = [c for c in significant if c["category"] == "stability"]
        security_commits = [c for c in significant if c["category"] == "security"]
        dependency_commits = [c for c in significant if c["category"] == "dependency"]

        feature_groups = group_related(feature_commits)
        stability_groups = group_related(stability_commits)
        security_dep_groups = group_related(security_commits + dependency_commits)

        total_groups = len(feature_groups) + len(stability_groups) + len(security_dep_groups)

        max_security = 3
        max_stability = 3
        max_feature = 2

        if total_groups <= 8:
            selected_security = security_dep_groups
            selected_stability = stability_groups
            selected_feature = feature_groups
        else:
            selected_security = security_dep_groups[:max_security]
            remaining = 8 - len(selected_security)
            
            selected_stability = stability_groups[:min(max_stability, remaining)]
            remaining -= len(selected_stability)
            
            selected_feature = feature_groups[:min(max_feature, max(0, remaining))]

        def format_group_item(group):
            main_commit = group[0]
            repo_name = main_commit.get("repo", "")
            author = main_commit.get("author", "")
            short_hash = get_commit_hash_short(main_commit)
            summary = generate_group_summary(group)
            return f"- **[{repo_name}]** {summary} — *{author}* ({short_hash})"

        result = content

        if selected_feature:
            result += "## 重要合并\n\n"
            for group in selected_feature:
                result += format_group_item(group) + "\n"
            result += "\n"

        if selected_stability:
            result += "## 稳定性与可靠性\n\n"
            for group in selected_stability:
                result += format_group_item(group) + "\n"
            result += "\n"

        if selected_security:
            result += "## 安全与依赖\n\n"
            for group in selected_security:
                result += format_group_item(group) + "\n"
            result += "\n"

        followups = get_followups(significant, top_n=3)
        if followups:
            result += "## 需要关注\n\n"
            for f in followups:
                commit = f["commit"]
                repo_name = commit.get("repo", "")
                message = commit.get("message", "")
                if len(message) > 120:
                    message = message[:117] + "..."
                result += f"- **[{repo_name}]** {message}\n"
                for reason in f["reasons"]:
                    result += f"  - 理由：{reason}\n"
            result += "\n"

        content = result

    output_file = BASE_DIR / f"{now.strftime('%Y-%m-%d')}.md"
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
