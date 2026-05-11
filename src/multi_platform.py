"""
多平台文案生成模块 v1.0

支持：
- 小红书种草文案
- 朋友圈文案
- 直播口播文案
- 商品详情页介绍
- 标题优化
"""

import os
from openai import OpenAI

MINIMAX_API_KEY = os.getenv("MINIMAX_API_KEY", "sk-cp-dfh9ma53MlJkOr-ZStVWCSyriB_SIXNbcqbE2kCnn_8EB3sBGmu6pi7ki7hnwghTk-Ioje-0ULnhUVeUI-w04K0hVhlt1wPSkcvTQdSSy8r0Bu3ckRLqpuY")
MINIMAX_BASE_URL = os.getenv("MINIMAX_BASE_URL", "https://api.minimaxi.com/v1")
TEXT_MODEL = os.getenv("MINIMAX_TEXT_MODEL", "MiniMax-M2.7")

client = OpenAI(api_key=MINIMAX_API_KEY, base_url=MINIMAX_BASE_URL)


def build_product_info(req):
    """构建商品信息摘要"""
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
    if req.get('size_info'):
        s = req['size_info']
        parts.append(f"尺码：{s.get('size_range','')}，{s.get('size_advice','')}")
    if req.get('colors'):
        parts.append(f"颜色：{' / '.join(req['colors']) if isinstance(req['colors'], list) else req['colors']}")
    if req.get('after_sales'):
        af = req['after_sales']
        af_parts = []
        for k in ['delivery_time', 'return_rule', 'freight_rule']:
            if af.get(k):
                af_parts.append(f"{k}：{af[k]}")
        if af_parts:
            parts.append(f"售后：{' | '.join(af_parts)}")
    return '\n'.join(parts)


def generate_xiaohongshu(req):
    """生成小红书种草文案"""
    info = build_product_info(req)
    prompt = f"""请为以下商品生成小红书种草文案。

商品信息：
{info}

要求：
1. 标题要吸引人，带emoji，有爆款潜力
2. 正文分3-4段，每段内容充实，用第一人称"我"的角度分享体验
3. 要有真实感人的生活场景描写（穿这件衣服去了哪里、做了什么、有什么感受）
4. 适当制造"心动感"和"紧迫感"
5. 结尾引导互动（评论区常见问题、种草理由）
6. 带上相关话题标签3-5个
7. 风格：亲切、真实、有温度，像朋友推荐

输出格式：
【标题】
正文...
#话题1 #话题2 #话题3"""
    resp = client.chat.completions.create(
        model=TEXT_MODEL,
        messages=[
            {"role": "system", "content": "你是小红书种草文案专家，风格亲切有温度，像朋友推荐一样自然。"},
            {"role": "user", "content": prompt}
        ],
        temperature=0.7,
        max_tokens=4000,
    )
    return resp.choices[0].message.content.strip()


def generate_friends(req):
    """生成朋友圈文案"""
    info = build_product_info(req)
    prompt = f"""请为以下商品生成朋友圈文案。

商品信息：
{info}

要求：
1. 简洁有力，80字以内
2. 一句话突出核心卖点
3. 口语化，像发朋友圈的自然语气
4. 可以加emoji
5. 结尾带购买引导或互动
6. 风格：轻松、有趣、不像广告

输出格式：
文案（80字以内）+ emoji + 购买引导"""
    resp = client.chat.completions.create(
        model=TEXT_MODEL,
        messages=[
            {"role": "system", "content": "你是朋友圈文案专家，风格轻松有趣，像朋友分享一样自然。"},
            {"role": "user", "content": prompt}
        ],
        temperature=0.7,
        max_tokens=1000,
    )
    return resp.choices[0].message.content.strip()


def generate_live_script(req):
    """生成直播口播文案"""
    info = build_product_info(req)
    prompt = f"""请为以下商品生成直播口播文案。

商品信息：
{info}

要求：
1. 语言简洁、口语化，适合主播快速念出
2. 语速感强，有节奏，通过问句引导观众共鸣
3. 突出痛点+解决方案，比如"你是不是还在为XXX烦恼？"
4. 包含：开场吸引、产品介绍、卖点讲解、催单逼单
5. 每段标注建议语速（快/慢/停顿）
6. 风格：激情、亲切、有感染力，像朋友推荐而不是销售员

输出格式：
【开场】
...（吸引注意力）

【产品介绍】
...（1-2句话点题）

【卖点讲解】
...（3-4个核心卖点，每个2-3句话）

【催单话术】
...（制造紧迫感）

【结尾引导】
..."""
    resp = client.chat.completions.create(
        model=TEXT_MODEL,
        messages=[
            {"role": "system", "content": "你是直播带货主播，文案要有感染力、有节奏、像朋友推荐一样亲切。"},
            {"role": "user", "content": prompt}
        ],
        temperature=0.7,
        max_tokens=4000,
    )
    return resp.choices[0].message.content.strip()


def generate_detail_page(req):
    """生成商品详情页介绍"""
    info = build_product_info(req)
    prompt = f"""请为以下商品生成淘宝/天猫/京东风格的商品详情页文案。

商品信息：
{info}

要求：
1. 风格专业、数据化、用权威背书增加信任感
2. 结构清晰：痛点引入→产品介绍→细节展示→对比说明→购买保障
3. 每个模块要有2-3句话，数据要具体（面料含量、针距、尺寸等要有细节）
4. 避免空洞形容词，要写具体感受和真实体验
5. 适合电商店铺详情页展示

输出格式：
【痛点引入】
...（1-2段）

【产品介绍】
...（2-3段）

【细节展示】
...（面料/做工/版型等3-4段）

【对比说明】
...（与普通商品对比1-2段）

【购买保障】
..."""
    resp = client.chat.completions.create(
        model=TEXT_MODEL,
        messages=[
            {"role": "system", "content": "你是电商详情页文案专家，风格专业、数据化、有说服力。"},
            {"role": "user", "content": prompt}
        ],
        temperature=0.5,
        max_tokens=5000,
    )
    return resp.choices[0].message.content.strip()


def generate_titles(req, count=5):
    """生成多种标题"""
    info = build_product_info(req)
    prompt = f"""请为以下商品生成{count}个优化标题。

商品信息：
{info}

要求：
1. 每个标题20-30字
2. 涵盖不同风格：卖点型、场景型、痛点解决型、情绪型
3. 要有吸引力，激发点击欲望
4. 包含关键词（商品品类/核心卖点）
5. 参考格式：
   - 卖点型：100%新疆长绒棉T恤，夏日透气不闷热
   - 场景型：通勤约会两相宜，这件Polo让你告别选择困难
   - 痛点型：告别廉价面料！这件珠地网眼Polo质感绝了
   - 情绪型：穿出高级感！这件轻奢Polo让你秒变绅士

输出格式：
标题1：...
标题2：...
标题3：...
标题4：...
标题5：..."""
    resp = client.chat.completions.create(
        model=TEXT_MODEL,
        messages=[
            {"role": "system", "content": "你是标题优化专家，擅长生成高点击率标题。"},
            {"role": "user", "content": prompt}
        ],
        temperature=0.7,
        max_tokens=2000,
    )
    return resp.choices[0].message.content.strip()


def generate_all(req):
    """
    生成所有平台文案

    Returns:
        dict: 各平台文案
    """
    result = {}
    try:
        result['小红书'] = generate_xiaohongshu(req)
    except Exception as e:
        result['小红书'] = f"生成失败: {str(e)}"

    try:
        result['朋友圈'] = generate_friends(req)
    except Exception as e:
        result['朋友圈'] = f"生成失败: {str(e)}"

    try:
        result['直播口播'] = generate_live_script(req)
    except Exception as e:
        result['直播口播'] = f"生成失败: {str(e)}"

    try:
        result['详情页'] = generate_detail_page(req)
    except Exception as e:
        result['详情页'] = f"生成失败: {str(e)}"

    try:
        result['标题优化'] = generate_titles(req)
    except Exception as e:
        result['标题优化'] = f"生成失败: {str(e)}"

    return result
