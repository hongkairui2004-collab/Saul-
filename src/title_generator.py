"""
标题生成模块 v1.4.1

功能：
- 根据产品信息自动生成2-3行标题
- 参考风格示例生成丰富的标题

参考标题风格：
- "穿搭精选，传说中的纯欲天花板，新款5扣纯棉Polo衫来了！"
- "穿搭精选，夏季的墨镜来了！上新GM Rococo四色墨镜，辛芷蕾Jennie同款！"
- "48小时发，穿搭精选！MAI*on少女紫，乌梅紫酱色，超特别的颜色，230G精梳挺阔棉圆领刺绣小狐狸T恤来啦"

结构：前缀 + 钩子 + 产品名 + 产品特点 + 来啦
"""

import re


def generate_title(req):
    """
    根据产品信息自动生成文案标题
    
    Args:
        req: 产品信息JSON对象，包含：
            - product_name: 产品名称
            - category: 品类
            - selling_points: 卖点列表
            - material: 材质信息
            
    Returns:
        str: 生成的标题
    """
    product_name = req.get('product_name', '')
    category = req.get('category', '')
    selling_points = req.get('selling_points', [])
    material = req.get('material', {})
    
    # 定义关键词分类
    price_keywords = ['元', 'rmb', '价', '便宜', '划算', '性价比', '促销', '特价', '清仓', '仅']
    quantity_keywords = ['件', '个', '爆', '热卖', '售出', '卖出', '抢', '卖出', '累计']
    color_keywords = ['紫', '粉', '白', '黑', '蓝', '绿', '黄', '红', '色', '少女', '乌梅', '湖蓝', '柠檬']
    celebrity_keywords = ['同款', '明星', '幂', 'Jennie', '辛芷蕾', '同款']
    hook_keywords = ['天花板', '绝了', '来了', '必备', '必入', '封神', '神仙', '纯欲', '绝了']
    fabric_keywords = ['全棉', '纯棉', '亚麻', '真丝', '丝绸', '棉', '麻', '毛', '莱赛尔', '天丝']
    
    # 提取各类信息
    colors = []
    prices = []
    quantities = []
    hooks = []
    fabrics = []
    celebrities = []
    other_points = []
    
    for sp in selling_points:
        sp_str = str(sp)
        sp_lower = sp_str.lower()
        
        if any(k in sp_lower for k in price_keywords):
            prices.append(sp_str)
        elif any(k in sp_lower for k in quantity_keywords):
            quantities.append(sp_str)
        elif any(k in sp_str for k in color_keywords):
            colors.append(sp_str)
        elif any(k in sp_lower for k in celebrity_keywords):
            celebrities.append(sp_str)
        elif any(k in sp_lower for k in hook_keywords):
            hooks.append(sp_str)
        elif any(k in sp_lower for k in fabric_keywords):
            fabrics.append(sp_str)
        else:
            other_points.append(sp_str)
    
    # 构建标题
    parts = []
    
    # 1. 前缀（穿搭精选 + 可选发货/特别说明）
    prefix = "穿搭精选"
    if '48' in str(selling_points) or '小时' in str(selling_points) or '48小时' in str(selling_points):
        prefix = "48小时发，穿搭精选"
    elif prices and any('清仓' in str(p) or '特价' in str(p) for p in prices):
        prefix = "清仓特惠，穿搭精选"
    
    parts.append(prefix)
    
    # 2. 钩子（优先使用hook关键词）
    if hooks:
        parts.append(hooks[0])
    
    # 3. 产品名 + 颜色（如果有）
    if colors:
        parts.append(f"{product_name}（{colors[0]}）")
    else:
        parts.append(product_name)
    
    # 4. 产品特点：面料/材质
    if fabrics:
        fabrics_str = fabrics[0]
        if material.get('features'):
            fabrics_str += "，" + material['features'][0] if material['features'] else ''
        parts.append(fabrics_str)
    
    # 5. 明星同款（如果有）
    if celebrities:
        parts.append(celebrities[0])
    
    # 6. 数量/爆款背书（如果有）
    if quantities:
        parts.append(quantities[0])
    
    # 7. 结尾"来啦"或类似
    if not any('来啦' in p or '来了' in p for p in parts):
        parts.append("来了")
    
    # 组合成一行
    title = "，".join(parts)
    
    # 如果太长或不太通顺，尝试简化
    if len(title) > 50 and len(parts) > 4:
        simple_parts = [prefix]
        if hooks:
            simple_parts.append(hooks[0])
        if colors:
            simple_parts.append(f"{product_name}{colors[0]}")
        elif fabrics:
            simple_parts.append(f"{product_name}")
            simple_parts.append(fabrics[0])
        else:
            simple_parts.append(product_name)
        if quantities:
            simple_parts.append(quantities[0])
        if not any('来啦' in p or '来了' in p for p in simple_parts):
            simple_parts.append("来了")
        title = "，".join(simple_parts)
    
    return title
