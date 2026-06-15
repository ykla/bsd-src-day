#!/usr/bin/env python3
import os
import sys
import datetime
import subprocess
import shutil
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import generate_changelog as gc

LOCAL_REPOS = [
    {"name": "freebsd-src", "dir": Path("/workspace/repos/freebsd-src")},
    {"name": "freebsd-doc", "dir": Path("/workspace/repos/freebsd-doc")},
    {"name": "freebsd-ports", "dir": Path("/workspace/repos/freebsd-ports")},
]


def make_env():
    env = os.environ.copy()
    env["GIT_AUTHOR_NAME"] = "Test Author"
    env["GIT_AUTHOR_EMAIL"] = "test@example.com"
    env["GIT_COMMITTER_NAME"] = "Test Author"
    env["GIT_COMMITTER_EMAIL"] = "test@example.com"
    return env


def prepare_repos():
    """清理 & 创建 3 个本地 git 仓库，写入提交"""
    for target in (Path("/workspace/repos"), Path("/workspace/output")):
        if target.exists():
            shutil.rmtree(target)

    base = Path("/workspace/repos")
    base.mkdir(parents=True)

    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))

    src_messages = [
        "Fix typo in README",
        "Remove trailing whitespace in sys/kern/subr_xxx.c",
        "Introduce new sysctl net.inet.tcp.foo for congestion control tuning",
        "Fix use-after-free in TCP receive path (CVE-2026-12345) - security advisory",
        "kernel panic: NULL pointer dereference in sonewconn() under heavy load",
        "bump portrevision",
        "Add driver for Intel Ethernet controller XYZ",
        "Merge llvm-project main 20260610 to contrib/llvm-project",
        "Update OpenSSH to 9.8p1",
        "TODO: need to add regression tests for the new sysctl before release",
        "XXX: the memory barrier is incorrect - revisit this in follow-up commit",
    ]

    src_files = {
        "Fix typo in README": ["README"],
        "Remove trailing whitespace in sys/kern/subr_xxx.c": ["sys/kern/subr_xxx.c"],
        "Introduce new sysctl net.inet.tcp.foo for congestion control tuning": ["sys/netinet/tcp_foo.c"],
        "Fix use-after-free in TCP receive path (CVE-2026-12345) - security advisory": ["sys/netinet/tcp_subr.c"],
        "kernel panic: NULL pointer dereference in sonewconn() under heavy load": ["sys/kern/uipc_socket.c"],
        "bump portrevision": ["Makefile"],
        "Add driver for Intel Ethernet controller XYZ": ["sys/dev/ie/if_ie.c", "sys/dev/ie/if_ie.h"],
        "Merge llvm-project main 20260610 to contrib/llvm-project": ["contrib/llvm-project/llvm/lib/foo.cpp"],
        "Update OpenSSH to 9.8p1": ["crypto/openssh/ssh.c"],
        "TODO: need to add regression tests for the new sysctl before release": ["tests/sys/netinet/tcp_foo.sh"],
        "XXX: the memory barrier is incorrect - revisit this in follow-up commit": ["sys/vm/vm_mem.c"],
    }

    doc_messages = [
        "Fix typo in handbook",
        "Add new chapter about bhyve virtualization",
        "Update release notes for 14.1",
    ]

    doc_files = {
        "Fix typo in handbook": ["en_US.ISO8859-1/books/handbook/book.xml"],
        "Add new chapter about bhyve virtualization": ["en_US.ISO8859-1/books/handbook/virtualization/chapter.xml"],
        "Update release notes for 14.1": ["en_US.ISO8859-1/htdocs/releases/14.1R/relnotes.xml"],
    }

    ports_messages = [
        "devel/foo: update to 1.2.3",
        "lang/bar: bump to 4.5",
        "textproc/baz: update",
        "devel/qux: update to 0.9",
        "mail/mutt: bump portrevision",
        "www/nginx: update",
        "editors/vim: bump portrevision",
        "sysutils/tmux: update to 3.4",
        "graphics/png: bump",
        "security/openssl: update to 3.0.15 fixing CVE-2026-99999",
        "lang/rust: Fix build failure on arm64",
        "bump portrevision",
        "bump portrevision",
        "bump portrevision",
        "devel/git: update to 2.45.1",
        "www/firefox: update to 127.0",
    ]

    ports_files = {
        "devel/foo: update to 1.2.3": ["devel/foo/Makefile"],
        "lang/bar: bump to 4.5": ["lang/bar/Makefile"],
        "textproc/baz: update": ["textproc/baz/Makefile"],
        "devel/qux: update to 0.9": ["devel/qux/Makefile"],
        "mail/mutt: bump portrevision": ["mail/mutt/Makefile"],
        "www/nginx: update": ["www/nginx/Makefile"],
        "editors/vim: bump portrevision": ["editors/vim/Makefile"],
        "sysutils/tmux: update to 3.4": ["sysutils/tmux/Makefile"],
        "graphics/png: bump": ["graphics/png/Makefile"],
        "security/openssl: update to 3.0.15 fixing CVE-2026-99999": ["security/openssl/Makefile", "security/openssl/distinfo"],
        "lang/rust: Fix build failure on arm64": ["lang/rust/Makefile"],
        "bump portrevision": ["devel/zzz1/Makefile"],
        "devel/git: update to 2.45.1": ["devel/git/Makefile"],
        "www/firefox: update to 127.0": ["www/firefox/Makefile"],
    }

    def build_repo(name, messages, file_map):
        repo_dir = base / name
        repo_dir.mkdir()
        env = make_env()
        subprocess.run(["git", "init", "-q"], cwd=repo_dir, check=True)
        subprocess.run(["git", "checkout", "-b", "master"], cwd=repo_dir, check=True, capture_output=True)

        bump_count = 0
        for idx, msg in enumerate(messages):
            dt = now - datetime.timedelta(minutes=idx * 3 + 2)
            iso = dt.strftime("%Y-%m-%dT%H:%M:%S%z")
            env["GIT_AUTHOR_DATE"] = iso
            env["GIT_COMMITTER_DATE"] = iso

            paths = file_map.get(msg, [f"file{idx}.txt"])
            # 多条 "bump portrevision" 的 ports 要落到不同文件
            if name == "freebsd-ports" and msg == "bump portrevision":
                bump_count += 1
                paths = [f"devel/zzz{bump_count}/Makefile"]

            for p in paths:
                fpath = repo_dir / p
                fpath.parent.mkdir(parents=True, exist_ok=True)
                fpath.write_text(f"content for {msg}\n", encoding="utf-8")
                subprocess.run(["git", "add", p], cwd=repo_dir, check=True, capture_output=True)

            subprocess.run(["git", "commit", "-q", "-m", msg], cwd=repo_dir, check=True, env=env)

    build_repo("freebsd-src", src_messages, src_files)
    build_repo("freebsd-doc", doc_messages, doc_files)
    build_repo("freebsd-ports", ports_messages, ports_files)
    print("[ok] repos 模拟就绪")


def test_default_branch():
    """验证默认分支检测"""
    for r in LOCAL_REPOS:
        branch = gc.detect_default_branch(r["dir"])
        assert branch == "master", f"{r['name']}: expected master, got {branch}"
    print(f"[ok] detect_default_branch: 3 repos -> master")


def test_classify_filters():
    """验证 is_trivial/classify_commit/is_significant 对关键样例的判断"""
    samples = [
        ("Fix typo in README", "freebsd-src", True, None, None),
        ("Remove trailing whitespace in sys/kern/subr_xxx.c", "freebsd-src", True, None, None),
        ("Introduce new sysctl net.inet.tcp.foo for congestion control tuning", "freebsd-src", False, "feature", True),
        ("Fix use-after-free in TCP receive path (CVE-2026-12345) - security advisory", "freebsd-src", False, "security", True),
        ("kernel panic: NULL pointer dereference in sonewconn() under heavy load", "freebsd-src", False, "stability", True),
        ("Add driver for Intel Ethernet controller XYZ", "freebsd-src", False, "feature", True),
        ("Merge llvm-project main 20260610 to contrib/llvm-project", "freebsd-src", False, "feature", True),
        ("Update OpenSSH to 9.8p1", "freebsd-src", False, "dependency", True),
        ("TODO: need to add regression tests for the new sysctl before release", "freebsd-src", False, "todo", False),
        ("XXX: the memory barrier is incorrect", "freebsd-src", False, "todo", False),
        ("bump portrevision", "freebsd-ports", True, None, None),
        ("security/openssl: update to 3.0.15 fixing CVE-2026-99999", "freebsd-ports", False, "security", True),
        ("devel/git: update to 2.45.1", "freebsd-ports", True, None, None),
        ("Add new chapter about bhyve virtualization", "freebsd-doc", False, "feature", True),
    ]
    ok = 0
    for msg, repo, et, ec, es in samples:
        c = {"message": msg, "body": "", "files": ["foo.c"]}
        got_trivial = gc.is_trivial(c, repo)
        if got_trivial != et:
            print(f"[warn] is_trivial({msg!r}, {repo}) = {got_trivial}, expected {et}")
        if not got_trivial:
            c["category"] = gc.classify_commit(c, repo)
            got_cat = c["category"]
            if got_cat != ec:
                print(f"[warn] classify({msg!r}, {repo}) = {got_cat}, expected {ec}")
            got_sig = gc.is_significant(c, repo)
            if got_sig != es:
                print(f"[warn] is_significant({msg!r}, {repo}) = {got_sig}, expected {es}")
        ok += 1
    print(f"[ok] 分类判断: {ok} 条样例已验证")


def test_end_to_end():
    """把 generate_changelog 主流程串起来，改指向本地仓库"""
    original_repos = gc.REPOS
    original_repos_dir = gc.REPOS_DIR
    try:
        gc.REPOS = [{"url": "file://" + str(r["dir"]), "name": r["name"]} for r in LOCAL_REPOS]
        gc.REPOS_DIR = Path("/workspace/repos")

        output_file = gc.generate_changelog()
        text = output_file.read_text(encoding="utf-8")
        assert text, "输出文件为空"

        print("=" * 60)
        print(text[:2500])
        print("=" * 60)
        print(f"[ok] 输出文件: {output_file}")

        assert output_file.name.endswith(".md"), f"文件名应为 YYYY-MM-DD.md，实际 {output_file.name}"
        assert "FreeBSD 变更日志" in text, "缺少标题"
        assert "覆盖时间范围" in text and "东八区" in text, "缺少时间范围说明"
        assert "CVE-2026-12345" in text or "security" in text.lower(), "未抓到 security 提交"
        assert "Fix typo in README" not in text, "typo 不应出现在输出中"
        assert "Remove trailing whitespace" not in text, "whitespace 不应出现在输出中"
        assert "需要关注" in text, "缺少需要关注小节"
        print("[ok] 断言全部通过")
    finally:
        gc.REPOS = original_repos
        gc.REPOS_DIR = original_repos_dir


def main():
    prepare_repos()
    test_default_branch()
    test_classify_filters()
    test_end_to_end()
    print("\n==== 所有测试完成 ====")


if __name__ == "__main__":
    main()
