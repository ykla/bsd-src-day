#!/usr/bin/env python3
import sys
sys.path.insert(0, '/workspace')

from changelog.classifier import is_trivial, classify_commit

test_cases = [
    ("fix typo in README", "freebsd-src", True),
    ("bump PORTREVISION for foo", "freebsd-ports", True),
    ("Update pkg-plist for bar", "freebsd-ports", True),
    ("Fix CVE-2024-1234 in openssl", "freebsd-ports", False),
    ("translation update: zh-cn", "freebsd-doc", True),
    ("Add new chapter on security", "freebsd-doc", False),
    ("Fix kernel panic in tcp", "freebsd-src", False),
]

print("=== 测试 is_trivial 函数 ===")
all_passed = True
for msg, repo, expected in test_cases:
    commit = {"message": msg, "body": ""}
    result = is_trivial(commit, repo)
    status = "PASS" if result == expected else "FAIL"
    if result != expected:
        all_passed = False
    print(f"[{status}] '{msg}' ({repo}) -> trivial: {result} (expected: {expected})")

print()
print("=== 额外测试用例 ===")

extra_tests = [
    ("format fix whitespace", "freebsd-src", True),
    ("reformat code", "freebsd-src", True),
    ("update comment in header", "freebsd-src", True),
    ("doc update for API", "freebsd-src", True),
    ("remove trailing newline", "freebsd-src", True),
    ("style fix: coding style", "freebsd-src", True),
    ("lint fix for warnings", "freebsd-src", True),
    ("po update: update zh_cn.utf-8", "freebsd-doc", True),
    ("pot update for templates", "freebsd-doc", True),
    ("punctuation fix in docs", "freebsd-doc", True),
    ("grammar fix in article", "freebsd-doc", True),
    ("mark broken: foo bar", "freebsd-ports", True),
    ("mark deprecated: old lib", "freebsd-ports", True),
    ("chase rename of libfoo", "freebsd-ports", True),
    ("bump after libfoo update", "freebsd-ports", True),
    ("remove empty directory", "freebsd-ports", True),
    ("delete unused files", "freebsd-ports", True),
    ("translate ja documentation", "freebsd-doc", True),
    ("reorder sections in chapter", "freebsd-doc", True),
    ("Add new document on ZFS", "freebsd-doc", False),
    ("security fix for CVE-2024-9999", "freebsd-ports", False),
    ("Fix buffer overflow in parser", "freebsd-src", False),
    ("PORTREVISION bump for net/foo", "freebsd-ports", True),
]

for msg, repo, expected in extra_tests:
    commit = {"message": msg, "body": ""}
    result = is_trivial(commit, repo)
    status = "PASS" if result == expected else "FAIL"
    if result != expected:
        all_passed = False
    print(f"[{status}] '{msg}' ({repo}) -> trivial: {result} (expected: {expected})")

print()
if all_passed:
    print("所有测试通过!")
else:
    print("部分测试失败!")
    sys.exit(1)
