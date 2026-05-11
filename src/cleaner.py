"""
文本清洗模块 v1.4.1

功能：
- 违禁词过滤
- 清理思考标签
- 清理Markdown格式
- 解析和填充文案段落
"""

import re


# 违禁词过滤映射
RISK_WORDS_MAP = {
    "全网最低": "价格具有一定竞争力",
    "销量第一": "同类商品有一定销量表现",
    "全网第一": "同类商品有一定关注度",
    "第一": "表现较好",
    "最强": "表现不错",
    "最舒服": "穿着体验较舒适",
    "百分百": "较大程度上",
    "永久": "长期使用中",
    "绝不": "不易",
    "顶级": "质感较好",
    "无敌": "表现不错",
    "正品": "渠道来源以商家说明为准",
    "原厂": "渠道来源以商家说明为准",
    "专柜": "渠道来源以商家说明为准",
    "官方授权": "渠道来源以商家说明为准"
}


# 12个标题
COPY_SECTION_TITLES = [
    "【开头种草】", "【对比渠道销量】", "【商品背景】", "【风格氛围】",
    "【版型说明】", "【设计亮点】", "【材质说明】", "【做工细节】",
    "【实拍图+分析】", "【穿搭推荐】", "【尺码/规格说明】", "【发货与售后】",
]


def clean_text(text):
    """
    清洗文本：违禁词过滤 + 清理多余换行
    
    Args:
        text: 原始文本
        
    Returns:
        (cleaned_text, removed_words): 清洗后的文本和被移除的词列表
    """
    removed = []
    for word, repl in RISK_WORDS_MAP.items():
        if word in text:
            removed.append(word)
            text = text.replace(word, repl)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip(), removed


def parse_and_fill(text, req):
    """
    解析文本，提取各段落内容
    
    Args:
        text: 清洗后的文本
        req: 原始请求对象
        
    Returns:
        str: 解析后的段落文本
    """
    # 清理思考标签
    text = re.sub(r'<\\/?think>.*?<\\/think>', '', text, flags=re.DOTALL)
    text = re.sub(r'<\\/?think>', '', text)
    
    # 清理Markdown格式
    text = re.sub(r'^#{1,6}\\s*[\\d\\u200b\\U0001F550-\\U0001F567]+\\s*', '', text, flags=re.MULTILINE)
    text = re.sub(r'^#{1,6}\\s*', '', text, flags=re.MULTILINE)
    text = re.sub(r'^[\\U0001F300-\\U0001F9FF\\U00002000-\\U0000203F\\U00002700-\\U000027BF]+\\s*', '', text, flags=re.MULTILINE)
    text = re.sub(r'^「.*文案.*」$', '', text, flags=re.MULTILINE)
    text = re.sub(r'^.*商品详情文案.*$', '', text, flags=re.MULTILINE)
    text = re.sub(r'^关键要点.*', '', text, flags=re.MULTILINE)
    text = re.sub(r'^现在开始.*', '', text, flags=re.MULTILINE)
    text = re.sub(r'^让我.*', '', text, flags=re.MULTILINE)
    text = re.sub(r'^注意.*', '', text, flags=re.MULTILINE)
    text = re.sub(r'^需要.*', '', text, flags=re.MULTILINE)
    text = re.sub(r'^-{3,}$', '', text, flags=re.MULTILINE)
    text = re.sub(r'^-+$', '', text, flags=re.MULTILINE)
    text = re.sub(r'^\\(\\d+\\)\\s*', '', text, flags=re.MULTILINE)
    text = re.sub(r'^\\d+[．.、]\\s*', '', text, flags=re.MULTILINE)
    text = text.strip()
    
    titles = COPY_SECTION_TITLES
    blocks = []

    for i, title in enumerate(titles):
        idx = text.find(title)
        if idx == -1:
            continue
        start = idx + len(title)
        if i + 1 < len(titles):
            next_idx = text.find(titles[i + 1], start)
            next_idx = next_idx if next_idx != -1 else len(text)
        else:
            next_idx = len(text)
        content = text[start:next_idx].strip()
        if not content:
            continue
        blocks.append(f"{title}\n{content}")

    return "\n\n".join(blocks).strip()
