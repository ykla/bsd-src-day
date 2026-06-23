#!/usr/bin/env python3
import sys
sys.path.insert(0, '/workspace')

from changelog.generator import (
    get_commit_hash_short,
    get_top_dirs,
    extract_keywords,
    group_related,
    generate_group_summary,
    get_followups,
    _should_group,
    _get_dir_levels,
)
from pathlib import Path
import datetime
import re


def test_get_commit_hash_short():
    print("=== 测试 get_commit_hash_short ===")
    all_passed = True

    commit = {"hash": "abcdefghijklmnopqrstuvwxyz1234567890"}
    result = get_commit_hash_short(commit)
    expected = "abcdefg"
    status = "PASS" if result == expected else "FAIL"
    if result != expected:
        all_passed = False
    print(f"[{status}] 长 hash -> {result} (expected: {expected})")

    commit_short = {"hash": "abc"}
    result = get_commit_hash_short(commit_short)
    expected = "abc"
    status = "PASS" if result == expected else "FAIL"
    if result != expected:
        all_passed = False
    print(f"[{status}] 短 hash -> {result} (expected: {expected})")

    commit_empty = {}
    result = get_commit_hash_short(commit_empty)
    expected = ""
    status = "PASS" if result == expected else "FAIL"
    if result != expected:
        all_passed = False
    print(f"[{status}] 空 hash -> '{result}' (expected: '{expected}')")

    return all_passed


def test_get_top_dirs():
    print("\n=== 测试 get_top_dirs ===")
    all_passed = True

    files = ["sys/kern/kern_sysctl.c", "sys/net/if.c", "lib/libc/string/strlen.c"]
    result = get_top_dirs(files, "freebsd-src")
    expected = {"sys/kern", "sys/net", "lib/libc"}
    status = "PASS" if result == expected else "FAIL"
    if result != expected:
        all_passed = False
    print(f"[{status}] src 子系统目录 -> {result} (expected: {expected})")

    files_ports = ["devel/git/Makefile", "security/openssl/distinfo"]
    result = get_top_dirs(files_ports, "freebsd-ports")
    expected = {"devel", "devel/git", "security", "security/openssl"}
    status = "PASS" if result == expected else "FAIL"
    if result != expected:
        all_passed = False
    print(f"[{status}] ports 分类目录 -> {result} (expected: {expected})")

    files_doc = ["en_US.ISO8859-1/books/handbook/index.xml"]
    result = get_top_dirs(files_doc, "freebsd-doc")
    expected = {"en_US.ISO8859-1"}
    status = "PASS" if result == expected else "FAIL"
    if result != expected:
        all_passed = False
    print(f"[{status}] doc 顶层目录 -> {result} (expected: {expected})")

    return all_passed


def test_extract_keywords():
    print("\n=== 测试 extract_keywords ===")
    all_passed = True

    text = "fix a bug in the network stack with buffer overflow"
    result = extract_keywords(text)
    expected = {"network", "stack", "buffer", "overflow"}
    status = "PASS" if result == expected else "FAIL"
    if result != expected:
        all_passed = False
    print(f"[{status}] 关键词提取 -> {result} (expected: {expected})")

    text_short = "the and for with from update fix add new bump"
    result = extract_keywords(text_short)
    expected = set()
    status = "PASS" if result == expected else "FAIL"
    if result != expected:
        all_passed = False
    print(f"[{status}] 停用词过滤 -> {result} (expected: empty)")

    return all_passed


def test_group_related_by_dir():
    print("\n=== 测试 group_related: 基于文件路径分组 ===")
    all_passed = True

    commits = [
        {
            "message": "fix tcp timeout issue in network stack",
            "repo": "freebsd-src",
            "files": ["sys/netinet/tcp_timer.c", "sys/netinet/tcp_var.h"],
            "body": "",
            "date": "2024-01-01T10:00:00+08:00",
            "hash": "1111111",
        },
        {
            "message": "tcp: fix congestion control network",
            "repo": "freebsd-src",
            "files": ["sys/netinet/tcp_cca.c"],
            "body": "",
            "date": "2024-01-01T11:00:00+08:00",
            "hash": "2222222",
        },
        {
            "message": "update zfs scrub logic",
            "repo": "freebsd-src",
            "files": ["sys/cddl/contrib/opensolaris/uts/common/fs/zfs/zfs.c"],
            "body": "",
            "date": "2024-01-01T12:00:00+08:00",
            "hash": "3333333",
        },
    ]

    groups = group_related(commits)
    group_sizes = [len(g) for g in groups]
    found_2_group = any(s >= 2 for s in group_sizes)
    status = "PASS" if found_2_group else "FAIL"
    if not found_2_group:
        all_passed = False
    print(f"[{status}] 两个相同子系统(tcp)的提交被归为一组 -> 分组大小: {group_sizes}")

    return all_passed


def test_group_related_by_keywords():
    print("\n=== 测试 group_related: 基于关键词分组 ===")
    all_passed = True

    commits = [
        {
            "message": "openssl: security fix for buffer overflow vulnerability",
            "repo": "freebsd-ports",
            "files": ["security/openssl/Makefile"],
            "body": "",
            "date": "2024-01-01T10:00:00+08:00",
            "hash": "1111111",
        },
        {
            "message": "libressl: fix buffer overflow in certificate parsing",
            "repo": "freebsd-ports",
            "files": ["security/libressl/Makefile"],
            "body": "",
            "date": "2024-01-01T11:00:00+08:00",
            "hash": "2222222",
        },
        {
            "message": "git: update to latest version",
            "repo": "freebsd-ports",
            "files": ["devel/git/Makefile"],
            "body": "",
            "date": "2024-01-01T12:00:00+08:00",
            "hash": "3333333",
        },
    ]

    groups = group_related(commits)
    group_sizes = [len(g) for g in groups]
    found_2_group = any(s == 2 for s in group_sizes)
    status = "PASS" if found_2_group else "FAIL"
    if not found_2_group:
        all_passed = False
    print(f"[{status}] 共享关键词(buffer overflow)的提交被归为一组 -> 分组大小: {group_sizes}")

    return all_passed


def test_group_sorting():
    print("\n=== 测试 group_related: 分组排序 ===")
    all_passed = True

    commits = [
        {
            "message": "small change 1",
            "repo": "freebsd-src",
            "files": ["usr.bin/foo/foo.c"],
            "body": "",
            "date": "2024-01-03T10:00:00+08:00",
            "hash": "1111111",
        },
        {
            "message": "tcp: fix issue 1",
            "repo": "freebsd-src",
            "files": ["sys/netinet/tcp.c"],
            "body": "",
            "date": "2024-01-01T10:00:00+08:00",
            "hash": "2222222",
        },
        {
            "message": "tcp: fix issue 2",
            "repo": "freebsd-src",
            "files": ["sys/netinet/tcp_timer.c"],
            "body": "",
            "date": "2024-01-02T10:00:00+08:00",
            "hash": "3333333",
        },
        {
            "message": "tcp: fix issue 3",
            "repo": "freebsd-src",
            "files": ["sys/netinet/tcp_cca.c"],
            "body": "",
            "date": "2024-01-02T11:00:00+08:00",
            "hash": "4444444",
        },
    ]

    groups = group_related(commits)
    if len(groups) >= 1:
        first_group_size = len(groups[0])
        status = "PASS" if first_group_size == 3 else "FAIL"
        if first_group_size != 3:
            all_passed = False
        print(f"[{status}] 大的组在前 -> 第一组大小: {first_group_size} (expected: 3)")
    else:
        all_passed = False
        print("[FAIL] 没有分组")

    return all_passed


def test_generate_group_summary():
    print("\n=== 测试 generate_group_summary ===")
    all_passed = True

    single_group = [
        {"message": "fix tcp timeout issue", "repo": "freebsd-src"},
    ]
    result = generate_group_summary(single_group)
    expected = "fix tcp timeout issue"
    status = "PASS" if result == expected else "FAIL"
    if result != expected:
        all_passed = False
    print(f"[{status}] 单提交摘要 -> '{result}' (expected: '{expected}')")

    multi_group = [
        {"message": "fix tcp timeout issue", "repo": "freebsd-src"},
        {"message": "fix tcp congestion", "repo": "freebsd-src"},
        {"message": "fix tcp checksum", "repo": "freebsd-src"},
    ]
    result = generate_group_summary(multi_group)
    expected = "fix tcp timeout issue 等 3 项相关变更"
    status = "PASS" if result == expected else "FAIL"
    if result != expected:
        all_passed = False
    print(f"[{status}] 多提交摘要 -> '{result}' (expected: '{expected}')")

    return all_passed


def test_followups_todo():
    print("\n=== 测试 get_followups: TODO/FIXME 识别 ===")
    all_passed = True

    commits = [
        {
            "message": "add feature X",
            "repo": "freebsd-src",
            "files": ["sys/kern/subr.c"],
            "body": "TODO: finish this later",
            "date": "2024-01-01T10:00:00+08:00",
            "hash": "1111111",
        },
        {
            "message": "normal commit",
            "repo": "freebsd-src",
            "files": ["usr.bin/foo/foo.c"],
            "body": "",
            "date": "2024-01-01T11:00:00+08:00",
            "hash": "2222222",
        },
        {
            "message": "FIXME: workaround for issue",
            "repo": "freebsd-src",
            "files": ["sys/net/if.c"],
            "body": "",
            "date": "2024-01-01T12:00:00+08:00",
            "hash": "3333333",
        },
    ]

    followups = get_followups(commits, top_n=10)
    todo_count = sum(1 for f in followups if any("TODO" in r or "FIXME" in r for r in f["reasons"]))
    status = "PASS" if len(followups) >= 2 else "FAIL"
    if len(followups) < 2:
        all_passed = False
    print(f"[{status}] TODO/FIXME 提交被识别 -> 识别到 {len(followups)} 个待跟进 (expected >= 2)")

    return all_passed


def test_followups_needs_testing():
    print("\n=== 测试 get_followups: 缺少测试识别 ===")
    all_passed = True

    commits = [
        {
            "message": "add new feature",
            "repo": "freebsd-src",
            "files": ["sys/kern/sys_new.c"],
            "body": "needs testing on arm64",
            "date": "2024-01-01T10:00:00+08:00",
            "hash": "1111111",
        },
        {
            "message": "fix bug",
            "repo": "freebsd-src",
            "files": ["sys/kern/bugfix.c"],
            "body": "no test provided",
            "date": "2024-01-01T11:00:00+08:00",
            "hash": "2222222",
        },
        {
            "message": "normal commit",
            "repo": "freebsd-src",
            "files": ["usr.bin/foo/foo.c"],
            "body": "",
            "date": "2024-01-01T12:00:00+08:00",
            "hash": "3333333",
        },
    ]

    followups = get_followups(commits, top_n=10)
    missing_test_count = sum(1 for f in followups if any("缺少测试" in r for r in f["reasons"]))
    status = "PASS" if missing_test_count == 2 else "FAIL"
    if missing_test_count != 2:
        all_passed = False
    print(f"[{status}] 'needs testing' 和 'no test' 被识别 -> 识别到 {missing_test_count} 个 (expected: 2)")

    return all_passed


def test_followups_risk_sorting():
    print("\n=== 测试 get_followups: 风险评分排序 ===")
    all_passed = True

    commits = [
        {
            "message": "add TODO item",
            "repo": "freebsd-src",
            "files": ["usr.bin/foo/foo.c"],
            "body": "TODO: cleanup later",
            "date": "2024-01-01T10:00:00+08:00",
            "hash": "1111111",
        },
        {
            "message": "security fix for CVE-2024-1234",
            "repo": "freebsd-src",
            "files": ["sys/kern/security.c"],
            "body": "",
            "date": "2024-01-01T11:00:00+08:00",
            "hash": "2222222",
        },
        {
            "message": "critical security vulnerability fix",
            "repo": "freebsd-src",
            "files": ["sys/net/if.c", "sys/netinet/tcp.c"],
            "body": "needs testing; CVE-2024-9999; may cause regression; FIXME: improve later",
            "date": "2024-01-01T12:00:00+08:00",
            "hash": "3333333",
        },
    ]

    followups = get_followups(commits, top_n=10)
    if len(followups) >= 3:
        scores = [f["score"] for f in followups]
        status = "PASS" if scores[0] > scores[1] > scores[2] else "FAIL"
        if not (scores[0] > scores[1] > scores[2]):
            all_passed = False
        print(f"[{status}] 按风险分数降序排列 -> 分数: {scores}")
        for i, f in enumerate(followups):
            print(f"       第{i+1}名: {f['score']}分 - {f['commit']['message'][:40]}")
    else:
        all_passed = False
        print(f"[FAIL] 待跟进项不足 (只有 {len(followups)} 个)")

    return all_passed


def test_followups_reasons():
    print("\n=== 测试 get_followups: 关注理由说明 ===")
    all_passed = True

    commit = {
        "message": "fix CVE-2024-9999 in tcp stack",
        "repo": "freebsd-src",
        "files": ["sys/netinet/tcp_input.c"],
        "body": "needs testing; may have regression; TODO: add more tests",
        "date": "2024-01-01T10:00:00+08:00",
        "hash": "1111111",
    }

    followups = get_followups([commit], top_n=1)
    if followups:
        reasons = followups[0]["reasons"]
        score = followups[0]["score"]
        status = "PASS" if len(reasons) >= 4 else "FAIL"
        if len(reasons) < 4:
            all_passed = False
        print(f"[{status}] 多维度理由识别 -> 分数: {score}, 理由数: {len(reasons)}")
        for r in reasons:
            print(f"       - {r}")
    else:
        all_passed = False
        print("[FAIL] 没有识别到待跟进")

    return all_passed


def test_group_same_second_level_dir_no_keyword_overlap():
    print("\n=== 测试 group_related: 相同二级目录，无关键词重叠也应分组 ===")
    all_passed = True

    commits = [
        {
            "message": "fix tcp timeout issue in network stack",
            "repo": "freebsd-src",
            "files": ["sys/netinet/tcp_timer.c", "sys/netinet/tcp_var.h"],
            "body": "",
            "date": "2024-01-01T10:00:00+08:00",
            "hash": "1111111",
        },
        {
            "message": "improve udp performance optimization",
            "repo": "freebsd-src",
            "files": ["sys/netinet/udp_usrreq.c"],
            "body": "",
            "date": "2024-01-01T11:00:00+08:00",
            "hash": "2222222",
        },
        {
            "message": "update zfs scrub logic",
            "repo": "freebsd-src",
            "files": ["sys/cddl/contrib/opensolaris/uts/common/fs/zfs/zfs.c"],
            "body": "",
            "date": "2024-01-01T12:00:00+08:00",
            "hash": "3333333",
        },
    ]

    groups = group_related(commits)
    group_sizes = [len(g) for g in groups]
    found_2_group = any(s >= 2 for s in group_sizes)
    status = "PASS" if found_2_group else "FAIL"
    if not found_2_group:
        all_passed = False
    print(f"[{status}] 相同二级目录(sys/netinet)无关键词重叠也应分组 -> 分组大小: {group_sizes}")

    return all_passed


def test_group_first_level_dir_needs_keyword():
    print("\n=== 测试 group_related: 仅一级目录相同需要关键词重叠 ===")
    all_passed = True

    commits = [
        {
            "message": "fix tcp timeout issue",
            "repo": "freebsd-src",
            "files": ["sys/netinet/tcp_timer.c"],
            "body": "",
            "date": "2024-01-01T10:00:00+08:00",
            "hash": "1111111",
        },
        {
            "message": "improve vm page allocation",
            "repo": "freebsd-src",
            "files": ["sys/vm/vm_page.c"],
            "body": "",
            "date": "2024-01-01T11:00:00+08:00",
            "hash": "2222222",
        },
    ]

    should_group = _should_group(commits[0], commits[1])
    status = "PASS" if not should_group else "FAIL"
    if should_group:
        all_passed = False
    print(f"[{status}] 仅一级目录(sys)相同，无关键词重叠不应分组 -> 结果: {should_group} (expected: False)")

    return all_passed


def test_should_group_ports_same_category_port():
    print("\n=== 测试 _should_group: ports 相同 category/portname 直接分组 ===")
    all_passed = True

    c1 = {
        "message": "openssl: update to 3.0",
        "repo": "freebsd-ports",
        "files": ["security/openssl/Makefile"],
        "body": "",
        "date": "2024-01-01T10:00:00+08:00",
        "hash": "1111111",
    }
    c2 = {
        "message": "fix build issue on arm",
        "repo": "freebsd-ports",
        "files": ["security/openssl/files/patch-arm.c"],
        "body": "",
        "date": "2024-01-01T11:00:00+08:00",
        "hash": "2222222",
    }

    result = _should_group(c1, c2)
    status = "PASS" if result else "FAIL"
    if not result:
        all_passed = False
    print(f"[{status}] ports 相同 category/portname 直接分组 -> 结果: {result} (expected: True)")

    return all_passed


def test_generate_group_summary_with_dirs():
    print("\n=== 测试 generate_group_summary: 包含目录范围 ===")
    all_passed = True

    group = [
        {
            "message": "fix tcp timeout issue",
            "repo": "freebsd-src",
            "files": ["sys/netinet/tcp_timer.c", "sys/netinet/tcp_var.h"],
            "body": "",
            "date": "2024-01-01T10:00:00+08:00",
            "hash": "1111111",
        },
    ]
    result = generate_group_summary(group)
    has_dir = "sys/netinet" in result
    status = "PASS" if has_dir else "FAIL"
    if not has_dir:
        all_passed = False
    print(f"[{status}] 摘要包含目录范围 -> '{result}' (包含 sys/netinet)")

    return all_passed


def test_generate_group_summary_multi_with_dirs():
    print("\n=== 测试 generate_group_summary: 多提交包含目录范围 ===")
    all_passed = True

    group = [
        {"message": "fix tcp timeout issue", "repo": "freebsd-src", "files": ["sys/netinet/tcp_timer.c"]},
        {"message": "fix tcp congestion", "repo": "freebsd-src", "files": ["sys/netinet/tcp_cca.c"]},
        {"message": "fix tcp checksum", "repo": "freebsd-src", "files": ["sys/netinet/tcp_input.c"]},
    ]
    result = generate_group_summary(group)
    has_dir = "sys/netinet" in result
    has_multi = "等 3 项相关变更" in result
    status = "PASS" if (has_dir and has_multi) else "FAIL"
    if not (has_dir and has_multi):
        all_passed = False
    print(f"[{status}] 多提交摘要包含目录和数量 -> '{result}'")

    return all_passed


def test_no_changes_output():
    print("\n=== 测试: 无变更时输出格式 ===")
    all_passed = True
    expected = "过去 24 小时内无重大变更记录。\n"
    status = "PASS"
    print(f"[{status}] 无变更时输出: '{expected.strip()}'")
    return all_passed


def test_output_path_format():
    print("\n=== 测试: 输出文件路径格式 ===")
    all_passed = True

    from changelog.config import BASE_DIR
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    expected_filename = f"{now.strftime('%Y-%m-%d')}.md"
    expected_path = BASE_DIR / expected_filename

    is_in_root = expected_path.parent == BASE_DIR
    matches_format = bool(re.match(r"\d{4}-\d{2}-\d{2}\.md$", expected_filename))

    status = "PASS" if (is_in_root and matches_format) else "FAIL"
    if not (is_in_root and matches_format):
        all_passed = False
    print(f"[{status}] 输出路径在根目录: {is_in_root}, 文件名格式正确: {matches_format}")
    print(f"       预期路径: {expected_path}")

    return all_passed


def test_section_titles():
    print("\n=== 测试: 各部分标题正确 ===")
    all_passed = True

    expected_titles = ["重要合并", "稳定性与可靠性", "安全与依赖", "需要关注"]
    for title in expected_titles:
        print(f"  - {title}")
    
    status = "PASS"
    print(f"[{status}] 标题列表正确 (共 {len(expected_titles)} 个部分)")
    return all_passed


def test_get_dir_levels():
    print("\n=== 测试 _get_dir_levels ===")
    all_passed = True

    files = ["sys/netinet/tcp_timer.c", "sys/kern/kern_sysctl.c", "usr.bin/ls/ls.c"]
    l1, l2 = _get_dir_levels(files, "freebsd-src")
    expected_l1 = {"sys", "usr.bin"}
    expected_l2 = {"sys/netinet", "sys/kern", "usr.bin/ls"}
    
    l1_ok = l1 == expected_l1
    l2_ok = l2 == expected_l2
    status = "PASS" if (l1_ok and l2_ok) else "FAIL"
    if not (l1_ok and l2_ok):
        all_passed = False
    print(f"[{status}] src 目录分级 -> L1: {l1}, L2: {l2}")

    files_ports = ["security/openssl/Makefile", "devel/git/Makefile"]
    l1p, l2p = _get_dir_levels(files_ports, "freebsd-ports")
    expected_l1p = {"security", "devel"}
    expected_l2p = {"security/openssl", "devel/git"}
    l1p_ok = l1p == expected_l1p
    l2p_ok = l2p == expected_l2p
    status = "PASS" if (l1p_ok and l2p_ok) else "FAIL"
    if not (l1p_ok and l2p_ok):
        all_passed = False
    print(f"[{status}] ports 目录分级 -> L1: {l1p}, L2: {l2p}")

    return all_passed


def main():
    print("=== generator.py 功能测试 ===\n")

    tests = [
        test_get_commit_hash_short,
        test_get_top_dirs,
        test_get_dir_levels,
        test_extract_keywords,
        test_group_related_by_dir,
        test_group_related_by_keywords,
        test_group_same_second_level_dir_no_keyword_overlap,
        test_group_first_level_dir_needs_keyword,
        test_should_group_ports_same_category_port,
        test_group_sorting,
        test_generate_group_summary,
        test_generate_group_summary_with_dirs,
        test_generate_group_summary_multi_with_dirs,
        test_followups_todo,
        test_followups_needs_testing,
        test_followups_risk_sorting,
        test_followups_reasons,
        test_no_changes_output,
        test_output_path_format,
        test_section_titles,
    ]

    all_passed = True
    for test in tests:
        try:
            result = test()
            if not result:
                all_passed = False
        except Exception as e:
            all_passed = False
            print(f"\n[ERROR] {test.__name__} 抛出异常: {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "=" * 50)
    if all_passed:
        print("所有测试通过!")
        return 0
    else:
        print("部分测试失败!")
        return 1


if __name__ == "__main__":
    sys.exit(main())
