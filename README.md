# 群接龙私域团购文案生成技能

基于产品信息和实拍图分析，生成群接龙/私域团购风格的商品详情页文案。

## 版本信息

**当前版本**: v1.4.1

## 目录结构

```
group_buying_skill/
├── SKILL.md              # 技能说明文档
├── README.md             # 本文件
├── requirements.txt      # Python依赖
├── .env                  # 环境变量（API密钥）
├── src/
│   ├── __init__.py       # 包初始化
│   ├── main.py           # 入口文件
│   ├── validator.py      # JSON输入校验模块
│   ├── title_generator.py # 标题生成模块
│   ├── generator.py      # 文案生成模块
│   └── cleaner.py         # 文本清洗模块
├── input/                # 输入JSON目录（可自定义）
├── output/               # 输出目录（可自定义）
└── sample_input.json      # 示例输入文件
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置API密钥

编辑 `.env` 文件，填入你的 MiniMax API Key：

```
MINIMAX_API_KEY=你的API密钥
MINIMAX_BASE_URL=https://api.minimaxi.com/v1
MINIMAX_TEXT_MODEL=MiniMax-M2.7
```

### 3. 准备输入JSON

参考 `sample_input.json` 格式：

```json
{
  "product_name": "产品名称",
  "category": "鞋服/女装",
  "selling_points": ["卖点1", "卖点2"],
  "material": {
    "name": "材质名称",
    "features": ["特性1", "特性2"]
  }
}
```

### 4. 运行生成

```bash
python src/main.py --input sample_input.json --output output/result.json
```

或双击运行：

```bash
run.bat
```

## 输入字段说明

### 必填字段

| 字段 | 类型 | 说明 | 示例 |
|------|------|------|------|
| product_name | string | 产品名称 | "高帮帆布鞋" |
| category | string | 品类 | "鞋服/女鞋" |
| selling_points | array | 卖点列表 | ["高帮设计", "轻便透气"] |

### 选填字段

| 字段 | 类型 | 说明 |
|------|------|------|
| material | object/string | 材质信息，支持字符串或对象 |
| real_photo_analysis | object | 实拍图分析结果 |
| channel_sales | string/array | 对比渠道销量，支持字符串或数组 |
| size_info | object | 尺码信息 |
| after_sales | object | 售后规则 |

## JSON输入校验

`validator.py` 会自动处理以下格式问题：

- `channel_sales`: 字符串（如"累计售出10000件"）自动转为对象数组
- `material`: 字符串自动转为对象格式
- `selling_points`: 字符串自动转为数组

## 标题生成规则

`title_generator.py` 根据产品信息自动生成标题：

**参考风格**:
- "穿搭精选，传说中的纯欲天花板，新款5扣纯棉Polo衫来了！"
- "穿搭精选，夏季的墨镜来了！上新GM Rococo四色墨镜，辛芷蕾Jennie同款！"
- "48小时发，穿搭精选！MAI*on少女紫，乌梅紫酱色，超特别的颜色..."

**生成结构**: 前缀 + 钩子 + 产品名 + 产品特点 + 来啦

## 违禁词过滤

`cleaner.py` 内置违禁词过滤，包含：

- 极限词（"第一"、"最"等）
- 虚假背书词（"正品"、"原厂"、"专柜"等）

## 版本迭代

| 版本 | 日期 | 变更内容 |
|------|------|----------|
| v1.1.0 | - | 初始版本 |
| v1.2.0 | 2026-04-30 | 新增文案标题要求、开头种草分段结构 |
| v1.3.0 | 2026-04-30 | 新增不确定概念处理规则 |
| v1.4.0 | 2026-04-30 | 代码实现标题生成、重构JSON输入校验 |
| v1.4.1 | 2026-04-30 | 优化标题生成逻辑，参考示例风格 |

## 注意事项

1. **不确定概念**: 遇到不清楚或有歧义的概念时，会先向用户确认
2. **信息缺失**: 缺失信息的标题不输出，只在末尾提示栏列出
3. **图片处理**: 需要提供图片才能生成【实拍图+分析】段落

## 技术支持

如有问题，请检查：
1. API密钥是否配置正确
2. 输入JSON格式是否符合规范
3. 网络连接是否正常
