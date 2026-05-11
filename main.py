"""
群接龙自动发布 Skill - 入口

用法:
  python main.py --draft-id <ID>    # 发布指定草稿
  python main.py --copy "<文案>"   # 直接发布文案
"""

import argparse
import sys
import os
import codecs
import subprocess

sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')

SKILL_DIR = os.path.dirname(os.path.abspath(__file__))
AUTO_PUBLISH_PY = os.path.join(SKILL_DIR, "auto_publish.py")


def run(draft_id):
    """运行 auto_publish.py 发布指定草稿"""
    if not os.path.exists(AUTO_PUBLISH_PY):
        print(f"错误: auto_publish.py 不存在")
        return False

    result = subprocess.run(
        [sys.executable, AUTO_PUBLISH_PY, str(draft_id)],
        cwd=SKILL_DIR
    )
    return result.returncode == 0


def main():
    parser = argparse.ArgumentParser(description="群接龙自动发布")
    parser.add_argument("--draft-id", type=int, required=True, help="草稿ID")
    args = parser.parse_args()

    print(f"开始发布草稿 {args.draft_id}...")
    success = run(args.draft_id)
    if success:
        print("发布完成!")
    else:
        print("发布失败!")
        sys.exit(1)


if __name__ == "__main__":
    main()
