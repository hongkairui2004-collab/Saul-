"""
商品图片分析模块 v1.0
使用 Qwen VL 分析商品图片，提取卖点信息
"""

import os
import base64
from openai import OpenAI

# Qwen VL 配置
QWEN_API_KEY = os.getenv("QWEN_API_KEY", "sk-3125f27225014935b4b5f2b546a66614")
QWEN_BASE_URL = os.getenv("QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
QWEN_VISION_MODEL = os.getenv("QWEN_VISION_MODEL", "qwen-vl-plus")

client = OpenAI(api_key=QWEN_API_KEY, base_url=QWEN_BASE_URL)


def encode_image_to_base64(image_path):
    """将图片转为 base64 编码"""
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def analyze_product_image(image_path):
    """
    分析商品图片，提取卖点信息

    Args:
        image_path: 图片本地路径或URL

    Returns:
        dict: 提取的商品信息
    """
    # 判断是URL还是本地文件
    if image_path.startswith("http"):
        image_url = image_path
    else:
        # 本地文件，转 base64
        b64_img = encode_image_to_base64(image_path)
        image_url = f"data:image/jpeg;base64,{b64_img}"

    prompt = """你是一个专业的电商商品分析师。请仔细分析这张商品图片，提取以下信息：

1. **商品类型**：这是什么商品（T恤、裤子、裙子、包等）
2. **颜色**：具体有哪些颜色
3. **款式/设计**：领口样式、袖型、版型特点、设计元素（印花、刺绣、拼接等）
4. **面料质感**：从图片看面料的特点（光泽度、厚度、纹理等）
5. **适用场景**：适合什么场合穿（通勤、休闲、运动、约会等）
6. **适配人群**：适合什么身材/风格的人
7. **卖点亮点**：这件商品的独特卖点是什么
8. **图片质量**：是否适合做主图、详情图（分析构图、光线、背景）

请用结构化的方式输出，内容要丰富具体，便于生成文案。"""

    try:
        response = client.chat.completions.create(
            model=QWEN_VISION_MODEL,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": image_url}},
                        {"type": "text", "text": prompt}
                    ]
                }
            ],
            max_tokens=2000,
        )

        result = response.choices[0].message.content.strip()
        return {
            "success": True,
            "analysis": result
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


def analyze_multiple_images(image_paths):
    """
    分析多张商品图片

    Args:
        image_paths: 图片路径列表

    Returns:
        dict: 每张图片的分析结果
    """
    results = {}
    for i, path in enumerate(image_paths, 1):
        results[f"图片{i}"] = analyze_product_image(path)
    return results


if __name__ == "__main__":
    # 测试用
    import sys
    if len(sys.argv) > 1:
        result = analyze_product_image(sys.argv[1])
        print(result)
    else:
        print("用法: python image_analyzer.py <图片路径>")
