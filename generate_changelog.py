#!/usr/bin/env python3
import os
import subprocess
import datetime
import re
from pathlib import Path


REPOS = [
    {"url": "https://github.com/freebsd/freebsd-src", "name": "freebsd-src"},
    {"url": "https://github.com/freebsd/freebsd-doc", "name": "freebsd-doc"},
    {"url": "https://github.com/freebsd/freebsd-ports", "name": "freebsd-ports"},
]
BASE_DIR = Path(__file__).parent
REPOS_DIR = BASE_DIR / "repos"
OUTPUT_DIR = BASE_DIR / "output"


def run_cmd(cmd, cwd=None, capture_output=True):
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=capture_output,
            text=True,
            check=True
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.CalledProcessError as e:
        return e.returncode, e.stdout, e.stderr


def init_repos():
    REPOS_DIR.mkdir(exist_ok=True)
    for repo in REPOS:
        repo_dir = REPOS_DIR / repo["name"]
        if repo_dir.exists():
            print(f"Updating {repo['name']}...")
            run_cmd(["git", "fetch", "origin"], cwd=repo_dir)
            run_cmd(["git", "reset", "--hard", "origin/main"], cwd=repo_dir)
        else:
            print(f"Cloning {repo['name']}...")
            run_cmd(["git", "clone", "--depth", "100", repo["url"], str(repo_dir)])


def get_commits_since(repo_dir, since_date):
    cmd = [
        "git", "log",
        "--since", since_date.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "--pretty=format:%H|%an|%ae|%ad|%s",
        "--date=iso"
    ]
    _, stdout, _ = run_cmd(cmd, cwd=repo_dir)
    
    commits = []
    for line in stdout.strip().split("\n"):
        if line:
            parts = line.split("|", 4)
            if len(parts) == 5:
                commit_hash, author, email, date, message = parts
                commits.append({
                    "hash": commit_hash,
                    "author": author,
                    "email": email,
                    "date": date,
                    "message": message
                })
    return commits


def classify_commit(commit, repo_name):
    message = commit["message"].lower()
    
    security_keywords = ["security", "cve", "vulnerability", "exploit", "patch", "fix"]
    bug_keywords = ["bug", "fix", "issue", "crash", "error", "problem", "regression"]
    feature_keywords = ["add", "new", "feature", "implement", "support", "enhance", "improve"]
    dependency_keywords = ["update", "upgrade", "bump", "dependency", "version"]
    todo_keywords = ["todo", "fixme", "xxx", "hack", "workaround"]
    
    categories = []
    
    if any(kw in message for kw in security_keywords):
        categories.append("security")
    if any(kw in message for kw in bug_keywords):
        categories.append("stability")
    if any(kw in message for kw in feature_keywords):
        categories.append("feature")
    if any(kw in message for kw in dependency_keywords):
        categories.append("dependency")
    if any(kw in message for kw in todo_keywords):
        categories.append("todo")
    
    return categories if categories else ["other"]


def get_commit_diff(repo_dir, commit_hash):
    cmd = ["git", "show", "--stat", commit_hash]
    _, stdout, _ = run_cmd(cmd, cwd=repo_dir)
    return stdout


def generate_changelog():
    tz = datetime.timezone(datetime.timedelta(hours=8))
    now = datetime.datetime.now(tz)
    since_date = now - datetime.timedelta(hours=24)
    
    all_commits = []
    
    for repo in REPOS:
        repo_dir = REPOS_DIR / repo["name"]
        commits = get_commits_since(repo_dir, since_date)
        for commit in commits:
            commit["repo"] = repo["name"]
            commit["categories"] = classify_commit(commit, repo["name"])
            all_commits.append(commit)
    
    if not all_commits:
        content = "过去 24 小时内无重大变更记录。\n"
    else:
        features = [c for c in all_commits if "feature" in c["categories"]]
        stability = [c for c in all_commits if "stability" in c["categories"]]
        security = [c for c in all_commits if "security" in c["categories"]]
        dependencies = [c for c in all_commits if "dependency" in c["categories"]]
        todos = [c for c in all_commits if "todo" in c["categories"]]
        
        content = f"# FreeBSD 变更日志 - {now.strftime('%Y-%m-%d')}\n\n"
        content += f"**覆盖时间范围**：{since_date.strftime('%Y-%m-%d %H:%M')} 至 {now.strftime('%Y-%m-%d %H:%M')} (东八区)\n\n"
        
        sections = []
        
        if features:
            sections.append(("## 重要合并", features))
        
        if stability:
            sections.append(("## 稳定性与可靠性", stability))
        
        if security or dependencies:
            sec_dep = security + dependencies
            sections.append(("## 安全与依赖", sec_dep))
        
        for title, commits in sections[:4]:
            content += f"{title}\n\n"
            for commit in commits[:3]:
                content += f"- **[{commit['repo']}]** {commit['message']} ({commit['author']})\n"
            content += "\n"
        
        if todos:
            content += "## 需要关注\n\n"
            for commit in todos[:3]:
                content += f"- **[{commit['repo']}]** {commit['message']} - 可能需要后续跟进\n"
            content += "\n"
    
    OUTPUT_DIR.mkdir(exist_ok=True)
    output_file = OUTPUT_DIR / f"{now.strftime('%Y-%m-%d')}.md"
    output_file.write_text(content, encoding="utf-8")
    
    print(f"变更日志已生成: {output_file}")
    return output_file


def main():
    print("初始化仓库...")
    init_repos()
    
    print("生成变更日志...")
    generate_changelog()


if __name__ == "__main__":
    main()

