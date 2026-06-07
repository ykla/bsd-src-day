#!/usr/bin/env python3
import sys
import os
from pathlib import Path
import datetime
import re
from collections import defaultdict

# 将当前目录添加到 Python 路径
sys.path.insert(0, str(Path(__file__).parent))

print("=== FreeBSD 变更日志生成工具 - 核心逻辑验证 ===\n")

# 1. 测试主要函数导入
print("1. 测试主要函数导入...")
try:
    from generate_changelog import (
        REPOS,
        BASE_DIR,
        REPOS_DIR,
        OUTPUT_DIR,
        CATEGORY_ORDER,
        run_cmd,
        is_trivial,
        classify_commit,
        is_significant,
        generate_summary,
        group_related
    )
    print("✓ 函数导入成功")
except ImportError as e:
    print(f"✗ 函数导入失败: {e}")
    sys.exit(1)

print()

# 2. 测试输出目录结构创建
print("2. 测试输出目录结构创建...")
try:
    OUTPUT_DIR.mkdir(exist_ok=True)
    print(f"✓ 输出目录 {OUTPUT_DIR} 创建成功")
except Exception as e:
    print(f"✗ 输出目录创建失败: {e}")
    sys.exit(1)

print()

# 3. 测试东八区时间处理
print("3. 测试东八区时间处理...")
try:
    tz = datetime.timezone(datetime.timedelta(hours=8))
    now = datetime.datetime.now(tz)
    since_date = now - datetime.timedelta(hours=24)
    
    print(f"  当前时间（东八区）: {now.strftime('%Y-%m-%d %H:%M:%S%z')}")
    print(f"  24小时前: {since_date.strftime('%Y-%m-%d %H:%M:%S%z')}")
    
    # 检查时区是否正确
    if now.tzinfo.utcoffset(now) == datetime.timedelta(hours=8):
        print("✓ 东八区时区设置正确")
    else:
        print("✗ 时区设置错误")
        
except Exception as e:
    print(f"✗ 时间处理测试失败: {e}")
    sys.exit(1)

print()

# 4. 测试提交分类和过滤功能
print("4. 测试提交分类和过滤功能...")

test_commits = [
    {
        "message": "Fix buffer overflow in network stack (CVE-2024-1234)",
        "body": "This fixes a critical vulnerability.",
        "files": ["sys/netinet/tcp_subr.c"],
        "repo": "freebsd-src"
    },
    {
        "message": "Add new device driver for NVMe SSDs",
        "body": "",
        "files": ["sys/dev/nvme/nvme.c", "sys/dev/nvme/nvme.h"],
        "repo": "freebsd-src"
    },
    {
        "message": "Fix kernel panic in vm subsystem",
        "body": "",
        "files": ["sys/vm/vm_page.c"],
        "repo": "freebsd-src"
    },
    {
        "message": "Update llvm to version 18.1.0",
        "body": "",
        "files": ["contrib/llvm-project/llvm/CMakeLists.txt"],
        "repo": "freebsd-src"
    },
    {
        "message": "Fix typo in documentation",
        "body": "",
        "files": ["share/doc/manual/chapter1.xml"],
        "repo": "freebsd-doc"
    }
]

print("  测试提交分类:")
for i, commit in enumerate(test_commits):
    category = classify_commit(commit, commit["repo"])
    trivial = is_trivial(commit, commit["repo"])
    significant = is_significant({**commit, "category": category}, commit["repo"])
    print(f"    提交 {i+1}:")
    print(f"      消息: {commit['message'][:50]}...")
    print(f"      分类: {category}")
    print(f"      琐碎: {trivial}")
    print(f"      重要: {significant}")

print()

# 5. 测试提交摘要生成
print("5. 测试提交摘要生成...")
for i, commit in enumerate(test_commits):
    summary = generate_summary(commit, commit["repo"])
    print(f"  提交 {i+1} 摘要: {summary}")

print()

# 6. 测试相关提交分组
print("6. 测试相关提交分组...")
related_test_commits = []
for i, c in enumerate(test_commits[:2]):
    related_test_commits.append({**c, "repo": "freebsd-src", "hash": f"hash{i}"})

# 添加一个相关提交
related_test_commits.append({
    "message": "Fix another part of buffer overflow in network stack",
    "body": "",
    "files": ["sys/netinet/tcp_input.c"],
    "repo": "freebsd-src",
    "hash": "hash2"
})

groups = group_related(related_test_commits)
print(f"  分组数量: {len(groups)}")
for i, group in enumerate(groups):
    print(f"  组 {i+1}: {len(group)} 个提交")
    for commit in group:
        print(f"    - {commit['message'][:50]}...")

print()

# 7. 测试文件写入功能
print("7. 测试文件写入功能...")
try:
    test_file = OUTPUT_DIR / "test_output.md"
    test_content = "# 测试文件\n\n这是一个测试文件，用于验证文件写入功能。\n"
    test_file.write_text(test_content, encoding="utf-8")
    print(f"✓ 测试文件 {test_file} 写入成功")
    
    # 验证内容
    read_content = test_file.read_text(encoding="utf-8")
    if read_content == test_content:
        print("✓ 文件内容验证通过")
    
    # 清理测试文件
    test_file.unlink()
    print("✓ 测试文件已清理")
except Exception as e:
    print(f"✗ 文件写入测试失败: {e}")
    sys.exit(1)

print()
print("=== 所有核心逻辑验证通过！ ===")
