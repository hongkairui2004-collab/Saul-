"""
多平台文案生成 - 入口文件 v1.5.0

用法:
    python main.py --input <json文件> [--output <输出文件>] [--mode <模式>]

模式:
    group_buy: 群接龙文案（默认）
    multi_platform: 生成所有平台文案（小红书/朋友圈/直播/详情页/标题）
    xiaohongshu: 小红书文案
    friends: 朋友圈文案
    live: 直播口播
    detail: 详情页
    titles: 标题优化

示例:
    python src/main.py --input sample_input.json --mode multi_platform
"""

import os
import sys
import json
import tempfile
from pathlib import Path

# 设置UTF-8编码
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.validator import validate_input, check_missing_info
from src.title_generator import generate_title
from src.generator import generate_copy, build_full_copy
from src.multi_platform import generate_all, generate_xiaohongshu, generate_friends, generate_live_script, generate_detail_page, generate_titles


def main():
    parser = argparse.ArgumentParser(description="群接龙文案生成 v1.5.0")
    parser.add_argument("--input", required=True, help="产品JSON文件路径")
    parser.add_argument("--output", default="", help="输出文件路径（默认写入临时文件）")
    parser.add_argument("--mode", default="group_buy", help="模式：group_buy/multi_platform/xiaohongshu/friends/live/detail/titles")
    args = parser.parse_args()

    # 读取并解析JSON
    req = json.loads(Path(args.input).read_text(encoding="utf-8"))

    # 输入校验
    errors, warnings = validate_input(req)

    if errors:
        print("ERROR: " + ", ".join(errors))
    if warnings:
        print("WARN: " + ", ".join(warnings))

    # 检查缺失信息
    missing_info = check_missing_info(req)
    if missing_info:
        print("\n⚠️ 缺失信息提示：")
        for m in missing_info:
            print(f"  - {m}")
        print()

    # 多平台文案模式
    if args.mode == 'multi_platform':
        print("正在生成多平台文案...")
        result = generate_all(req)
        print("\n" + "="*50)
        for platform, copy in result.items():
            print(f"\n【{platform}】\n{copy}\n")
            print("-"*50)
        if args.output:
            Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        return

    elif args.mode == 'xiaohongshu':
        print(generate_xiaohongshu(req))
        return

    elif args.mode == 'friends':
        print(generate_friends(req))
        return

    elif args.mode == 'live':
        print(generate_live_script(req))
        return

    elif args.mode == 'detail':
        print(generate_detail_page(req))
        return

    elif args.mode == 'titles':
        print(generate_titles(req))
        return

    # 默认：群接龙文案
    title = generate_title(req)
    print("TITLE: " + title)

    final_copy, risk_words = generate_copy(req)
    full_copy = build_full_copy(title, final_copy)

    result = {
        "title": title,
        "final_copy": full_copy,
        "risk_words_removed": risk_words,
        "validation_warnings": warnings,
        "missing_info": missing_info
    }

    if args.output:
        Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print("OUTPUT: " + args.output)
    else:
        tmp = tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', suffix='.json', delete=False)
        tmp.write(json.dumps(result, ensure_ascii=False, indent=2))
        tmp.close()
        print("OUTPUT: " + tmp.name)


if __name__ == "__main__":
    import argparse
    main()
