"""
群接龙文案生成 v1.4.1

入口文件 - 兼容旧版本调用方式

用法:
    python main.py --input <json文件> [--output <输出文件>]

推荐使用 src/main.py 作为入口
"""

import sys
from pathlib import Path

# 将项目根目录添加到路径
root_dir = Path(__file__).parent
sys.path.insert(0, str(root_dir))

# 调用src/main.py
from src.main import main

if __name__ == "__main__":
    main()
