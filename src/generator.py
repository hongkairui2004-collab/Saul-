"""
文案生成模块 v1.4.1

功能：
- 构建Prompt
- 调用MiniMax API生成文案
- 组装完整文案（标题+正文）
"""

import os

# MiniMax API配置
MINIMAX_API_KEY = os.getenv("MINIMAX_API_KEY", "sk-cp-dfh9ma53MlJkOr-ZStVWCSyriB_SIXNbcqbE2kCnn_8EB3sBGmu6pi7ki7hnwghTk-Ioje-0ULnhUVeUI-w04K0hVhlt1wPSkcvTQdSSy8r0Bu3ckRLqpuY")
MINIMAX_BASE_URL = os.getenv("MINIMAX_BASE_URL", "https://api.minimaxi.com/v1")
TEXT_MODEL = os.getenv("MINIMAX_TEXT_MODEL", "MiniMax-M2.7")

from openai import OpenAI
client = OpenAI(api_key=MINIMAX_API_KEY, base_url=MINIMAX_BASE_URL)


def build_prompt(req):
    """
    构建文案生成Prompt
    
    Args:
        req: 产品信息JSON对象
        
    Returns:
        str: 构造的Prompt字符串
    """
    parts = []
    parts.append(f"商品：{req.get('product_name', '')}")
    if req.get('category'):
        parts.append(f"品类：{req.get('category')}")
    if req.get('selling_points'):
        parts.append(f"卖点：{' / '.join(req['selling_points'])}")
    if req.get('material'):
        m = req['material']
        mat_str = m.get('name', '')
        if m.get('features'):
            mat_str += '，' + ' / '.join(m['features'])
        parts.append(f"材质：{mat_str}")
    if req.get('real_photo_analysis'):
        a = req['real_photo_analysis']
        photo_parts = []
        if a.get('overall_style'):
            photo_parts.append(f"风格：{a['overall_style']}")
        if a.get('colors'):
            photo_parts.append(f"颜色：{' / '.join(a['colors'])}")
        if a.get('fit'):
            photo_parts.append(f"版型：{a['fit']}")
        if a.get('details'):
            photo_parts.append(f"细节：{' / '.join(a['details'])}")
        if photo_parts:
            parts.append(f"实拍分析：{' | '.join(photo_parts)}")
    if req.get('channel_sales'):
        sales_list = []
        for c in req['channel_sales']:
            s = f"{c.get('platform','')} {c.get('sales','')} {c.get('price_range','')}"
            if c.get('keywords'):
                s += f" 关键词:{','.join(c['keywords'])}"
            sales_list.append(s)
        parts.append(f"对比渠道：{' | '.join(sales_list)}")
    if req.get('size_info'):
        s = req['size_info']
        parts.append(f"尺码：{s.get('size_range','')}，{s.get('size_advice','')}")
    if req.get('after_sales'):
        af = req['after_sales']
        af_parts = []
        for k in ['delivery_time', 'return_rule', 'freight_rule']:
            if af.get(k):
                af_parts.append(f"{k}：{af[k]}")
        if af_parts:
            parts.append(f"售后：{' | '.join(af_parts)}")

    return f"""请生成群接龙私域团购风格的商品详情文案，内容要丰富饱满、有血有肉，每个标题下写3-4段，每段不少于80字。

商品信息：
{chr(10).join(parts)}

严格按以下12个标题顺序输出，每个标题只输出一次：
【开头种草】
【对比渠道销量】
【商品背景】
【风格氛围】
【版型说明】
【设计亮点】
【材质说明】
【做工细节】
【实拍图+分析】
【穿搭推荐】
【尺码/规格说明】
【发货与售后】

重要规则：
1. 只输出有素材支撑的标题内容，没有提供信息的标题【不输出】，不要输出空标题或占位文字
2. 每个标题下的每段内容都要充实丰富，禁止写1-2句敷衍了事
3. 用场景化思维写具体感受：穿上的触感、光泽、纹路、上身体验，要让读者能"感受到"这个产品
4. 避免空洞形容词，要写具体细节和真实体验

段落内容丰富度要求（每段必须达到）：
- 【开头种草】：第1段用生活场景引出商品，第2段描述第一眼印象，第3段写核心卖点，第4段写适合谁
- 【材质说明】：写清楚面料来源、手感触感、透气/弹性/保暖等具体特性、实际穿着体验
- 【版型说明】：具体宽松/修身/落肩等数据或感受，藏肉效果、适配身材、行动自由度
- 【设计亮点】：设计灵感来源、颜色/图案/款式细节、上身效果、与普通款对比
- 【做工细节】：具体工艺描述（针距/针法/缝线等）、面料品质对比、版型稳定性
- 【穿搭推荐】：具体场景（通勤/约会/休闲/度假等）、搭配方案、风格效果

emoji使用规则（严格遵守）：
- 每个标题下的第1段开头使用1-2个emoji即可，不要每段都加emoji
- emoji放在句子中间或结尾也可以，不需要集中在段落开头
- 整篇文案emoji总量控制在10-15个以内
- 不要使用 ❗❗❗ 或 🔥🔥🔥 这种连续多个emoji

要求：群接龙团购风格，不虚构。只输出有素材支撑的标题。
注意：【实拍图+分析】段落只描述提供的商品本身（外观、面料、细节、做工）和背景环境，不要分析无关商品，不要写"图一""图二""如图所示""从实拍图可以看到"这类引导词。"""


def generate_copy(req):
    """
    调用API生成文案
    
    Args:
        req: 产品信息JSON对象
        
    Returns:
        (final_copy, risk_words): 生成的文案和被过滤的违禁词
    """
    from cleaner import clean_text, parse_and_fill
    
    prompt = build_prompt(req)
    resp = client.chat.completions.create(
        model=TEXT_MODEL,
        messages=[
            {"role": "system", "content": "你是群接龙私域团购文案专家，风格亲切自然。只输出最终文案，不要输出思考过程。"},
            {"role": "user", "content": prompt}
        ],
        temperature=0.5,
        max_tokens=12000,
    )
    raw = resp.choices[0].message.content.strip()
    cleaned, removed = clean_text(raw)
    final = parse_and_fill(cleaned, req)
    return final, removed


def build_full_copy(title, copy_body):
    """
    组装完整文案
    
    Args:
        title: 生成的标题
        copy_body: 生成的正文
        
    Returns:
        str: 完整文案
    """
    return f"{title}\n\n{copy_body}" if copy_body else title
