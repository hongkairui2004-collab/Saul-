"""
图片分析后的缺失信息检测
在图片分析后调用，检查还有哪些信息缺失需要用户补充
"""

def check_missing_from_images(analysis_text):
    """
    根据图片分析结果，检查缺失的信息

    Args:
        analysis_text: Qwen图片分析返回的文本

    Returns:
        list: 缺失信息描述列表
    """
    missing = []
    text = analysis_text.lower()

    # 检查尺码 - 图片通常不会显示具体尺寸数据
    if '尺码' not in text and 'm码' not in text and 'l码' not in text and 'xl码' not in text:
        missing.append("【尺码数据】图片分析未提取到具体尺码，请提供M/L/XL等具体尺寸数据（如：胸围、衣长、肩宽、袖长）")

    # 检查颜色是否完整 - 图片可能只显示1-2个颜色
    color_indicators = ['米白', '棕色', '黑色', '白色', '蓝色', '红色', '绿色', '粉色', '灰色', '杏色', '卡其色']
    found_colors = [c for c in color_indicators if c in text]
    if len(found_colors) < 3:
        missing.append("【颜色选项】图片显示的颜色可能不完整，请确认全部可选颜色（至少列出3个以上）")

    # 售后说明 - 图片永远不会显示这个
    missing.append("【售后条款】图片分析无法提取售后信息，将使用固定模板：5-7天内发货/7天退换/质量问题包退换")

    # 检查是否有具体价格/价值信息
    if '价格' not in text and '美金' not in text and '官网' not in text:
        missing.append("【价格说明】图片未显示价格信息，如需说明原价/折扣价请补充")

    # 检查是否有具体的面料成分
    if '面料' in text and ('羊毛' in text or '棉' in text or '氨纶' in text or '聚酯' in text):
        # 面料信息有了，但检查是否有成分比例
        if '%' not in text and '支' not in text:
            missing.append("【面料成分】已有面料信息，如需具体成分比例（如：93%棉+7%氨纶）请补充")

    return missing


def format_missing_report(missing_list):
    """格式化缺失信息报告"""
    if not missing_list:
        return "✅ 图片分析完整，暂未发现明显缺失信息"

    report = "⚠️ 图片分析完成，以下信息需要补充：\n\n"
    for i, item in enumerate(missing_list, 1):
        report += f"{i}. {item}\n"
    report += "\n请补充以上信息，我将生成完整文案。"
    return report


if __name__ == "__main__":
    # 测试
    test_analysis = "这是商品类型是针织衫，颜色是米白和棕色，款式是圆领修身的"
    result = check_missing_from_images(test_analysis)
    print(format_missing_report(result))
