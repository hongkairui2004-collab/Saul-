"""
JSON输入校验模块 v1.4.1

功能：
- channel_sales: 支持字符串或数组格式
- material: 支持字符串或对象格式
- selling_points: 确保是数组格式
"""

def validate_input(req):
    """
    JSON输入校验
    
    处理各种异常输入格式:
    - channel_sales: 支持字符串（如"累计售出近10000件"）或数组
    - material: 支持对象或字符串
    - selling_points: 确保是数组
    
    Args:
        req: 输入的JSON对象
        
    Returns:
        (errors, warnings): 错误列表和警告列表
    """
    errors = []
    warnings = []
    
    # 1. channel_sales 校验：支持字符串或数组
    if 'channel_sales' in req:
        cs = req['channel_sales']
        if isinstance(cs, str):
            req['channel_sales'] = [{"platform": "其他渠道", "sales": cs, "price_range": ""}]
            warnings.append("channel_sales为字符串，已自动转为对象格式")
        elif isinstance(cs, list):
            validated_sales = []
            for item in cs:
                if isinstance(item, str):
                    validated_sales.append({"platform": "其他渠道", "sales": item, "price_range": ""})
                elif isinstance(item, dict):
                    validated_sales.append({
                        "platform": item.get('platform', ''),
                        "sales": item.get('sales', ''),
                        "price_range": item.get('price_range', ''),
                        "keywords": item.get('keywords', [])
                    })
                else:
                    warnings.append(f"channel_sales数组中存在无效元素: {item}")
            req['channel_sales'] = validated_sales
        else:
            errors.append(f"channel_sales类型错误，期望字符串或数组，实际为{type(cs).__name__}")
            del req['channel_sales']
    
    # 2. material 校验：支持对象或字符串
    if 'material' in req:
        m = req['material']
        if isinstance(m, str):
            req['material'] = {"name": m, "features": []}
            warnings.append("material为字符串，已自动转为对象格式")
        elif isinstance(m, dict):
            if 'name' not in m:
                errors.append("material对象缺少name字段")
            if 'features' not in m:
                req['material']['features'] = []
        else:
            errors.append(f"material类型错误，期望字符串或对象，实际为{type(m).__name__}")
            req['material'] = {"name": "", "features": []}
    
    # 3. selling_points 校验：确保是数组
    if 'selling_points' in req:
        sp = req['selling_points']
        if isinstance(sp, str):
            req['selling_points'] = [sp]
            warnings.append("selling_points为字符串，已自动转为数组格式")
        elif not isinstance(sp, list):
            req['selling_points'] = []
            warnings.append(f"selling_points类型错误，已设为空数组")
    
    # 4. 必填字段校验
    required_fields = ['product_name', 'category', 'selling_points']
    for field in required_fields:
        if field not in req or not req[field]:
            errors.append(f"缺少必填字段: {field}")
    
    # 5. real_photo_analysis 校验
    if 'real_photo_analysis' in req:
        rpa = req['real_photo_analysis']
        if not isinstance(rpa, dict):
            warnings.append("real_photo_analysis格式错误，已忽略")
            req['real_photo_analysis'] = None
    
    # 6. size_info 校验
    if 'size_info' in req:
        si = req['size_info']
        if not isinstance(si, dict):
            warnings.append("size_info格式错误，已忽略")
            req['size_info'] = None
    
    # 7. after_sales 校验
    if 'after_sales' in req:
        af = req['after_sales']
        if not isinstance(af, dict):
            warnings.append("after_sales格式错误，已忽略")
            req['after_sales'] = None
    
    return errors, warnings


def check_missing_info(req):
    """
    检查产品信息是否完整，返回缺失内容提示
    
    Args:
        req: 输入的JSON对象
        
    Returns:
        list: 缺失信息描述列表
    """
    missing = []
    
    # 1. 必填字段
    if not req.get('product_name'):
        missing.append("【商品名称】未提供")
    if not req.get('category'):
        missing.append("【品类/分类】未提供，如：T恤、袜子、Polo衫")
    if not req.get('selling_points'):
        missing.append("【卖点/特点】未提供，列出商品核心优势")
    
    # 2. 材质
    m = req.get('material', {})
    if not m:
        missing.append("【材质成分】未提供，如：93%棉+氨纶、100%亚麻")
    elif isinstance(m, dict):
        if not m.get('name'):
            missing.append("【材质名称】未提供，如：新疆长绒棉、珠地网眼棉")
        features = m.get('features', [])
        if not features or len(features) < 2:
            missing.append("【材质特点】信息不足，建议补充面料手感、透气性、弹性等细节")
    
    # 3. 尺码信息
    si = req.get('size_info')
    if not si:
        missing.append("【尺码数据】未提供，建议给出M/L/XL具体尺寸")
    else:
        size_range = si.get('size_range', '')
        size_advice = si.get('size_advice', '')
        if not size_range and not size_advice:
            missing.append("【尺码建议】未提供，如：适合100-120斤")
        # 检查是否只有均码
        sizes = si.get('sizes', {})
        if sizes and all(v.get('suggestion', '').lower() in ['均码', '均'] for v in sizes.values()):
            missing.append("【具体尺码】仅有均码，建议补充M/L/XL分档数据")
    
    # 4. 颜色选项
    colors = req.get('colors')
    if not colors:
        missing.append("【颜色选择】未提供，如：黑色/白色/藏青色")
    elif isinstance(colors, list) and len(colors) < 2:
        missing.append("【颜色选项】较少，建议列出全部可选颜色")
    
    # 5. 售后信息
    af = req.get('after_sales', {})
    if not af:
        missing.append("【售后说明】未提供，建议包含发货时间、退换规则")
    else:
        if not af.get('delivery_time'):
            missing.append("【发货时间】未提供")
        if not af.get('return_rule'):
            missing.append("【退换规则】未提供")
        if not af.get('freight_rule'):
            missing.append("【运费说明】未提供")
    
    # 6. 渠道对比
    cs = req.get('channel_sales')
    if not cs:
        missing.append("【渠道对比】未提供，如：专柜价、天猫/京东售价对比")
    elif isinstance(cs, list):
        if len(cs) == 0:
            missing.append("【渠道对比】数据为空")
        for item in cs:
            if isinstance(item, dict) and not item.get('sales') and not item.get('price_range'):
                missing.append("【渠道数据】不完整，缺少销量或价格信息")
                break
    
    # 7. 做工/细节
    details = req.get('details')
    if not details:
        missing.append("【做工细节】未提供，如：走线、锁边、针距等工艺描述")
    
    # 8. 洗涤护理
    care = req.get('care_instructions')
    if not care:
        missing.append("【洗涤说明】未提供，建议手洗/机洗、温度、晾晒方式")
    
    return missing
