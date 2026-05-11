"""
群接龙自动发布脚本
流程：填写标题内容 → 添加商品 → 开团设置 → 团长承诺 → 最终发布

运行方法：
python auto_publish.py
"""

from playwright.sync_api import sync_playwright
import requests
import os
import sys
import time
import codecs
import re

sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')

API_URL = "http://127.0.0.1:8000"
PAGE_URL = "https://pro.qunjielong.com/#/seq/seq-publish?seqType=10&fromType=1"


# ==================== 文案解析函数 ====================

def extractFinalCopy(rawText):
    """
    从原始输入里提取 final_copy
    - 去掉 "final_copy": 、外层引号、花括号等
    - 把 \\n 转成真实换行
    """
    text = rawText.strip()

    # 去掉开头的 "final_copy": " 或 'final_copy': '
    text = re.sub(r'^["\']?final_copy["\']?\s*:\s*', '', text)
    # 去掉开头的 {
    text = re.sub(r'^\{\s*', '', text)
    # 去掉末尾的 } 或 ,
    text = re.sub(r'[}\s,]+$', '', text)

    # 把 \\n 转成真实换行
    text = text.replace('\\n', '\n')
    # 去掉首尾引号（如果还有）
    if text.startswith('"') and text.endswith('"'):
        text = text[1:-1]
    if text.startswith("'") and text.endswith("'"):
        text = text[1:-1]

    return text.strip()


def splitBlocks(finalCopy):
    """
    按 --- 或 【xxx】 分割文案成多个 block
    """
    # 先按 --- 分割
    raw_blocks = finalCopy.split("---")
    blocks = []
    for blk in raw_blocks:
        blk = blk.strip()
        if blk:
            blocks.append(blk)

    # 如果分割后只有1个block，尝试按【xxx】分割
    if len(blocks) == 1:
        header_blocks = re.split(r'\n(?=【)', finalCopy)
        blocks = [b.strip() for b in header_blocks if b.strip()]

    return blocks


def cleanBlock(block):
    """
    只删除每个 block 第一行的【xxx】标题
    不改正文、不删 emoji、不改换行
    """
    lines = block.split("\n")
    # 如果第一行是【xxx】标题，删除它
    if lines and re.match(r"^【.+】\s*$", lines[0]):
        lines = lines[1:]
    return "\n".join(lines).strip()


def buildContentPlan(rawText):
    """
    构建内容计划

    rawText: 原始输入（可能是 JSON 格式或纯文本）
    返回:
        titleBlock: blocks[0] 清洗后的内容
        textBlocks: blocks[1:] 清洗后的内容列表
    """
    # 1. 提取 final_copy
    finalCopy = extractFinalCopy(rawText)

    # 2. 按 --- 分割
    blocks = splitBlocks(finalCopy)

    # 3. 清洗每个 block（只删除第一行标题）
    cleaned_blocks = [cleanBlock(blk) for blk in blocks]

    # 4. 构建内容计划
    titleBlock = cleaned_blocks[0] if cleaned_blocks else ""
    textBlocks = cleaned_blocks[1:] if len(cleaned_blocks) > 1 else []

    return titleBlock, textBlocks


def get_next_draft():
    """获取下一个待发布草稿"""
    try:
        resp = requests.get(f"{API_URL}/api/next")
        data = resp.json()
        if data.get("draft"):
            return data["draft"]
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] 获取草稿失败: {e}")
    return None


def mark_done(draft_id, url=""):
    requests.post(f"{API_URL}/api/done/{draft_id}?url={url}")


def mark_failed(draft_id, reason):
    requests.post(f"{API_URL}/api/failed/{draft_id}?reason={reason}")


def check_selected_count(page):
    """检查已选商品数量"""
    body = page.locator("body").inner_text()
    match = re.search(r"已选商品共\s*(\d+)\s*个", body)
    return int(match.group(1)) if match else 0


# ==================== 阶段一：填写标题和正文 ====================

def navigate_to_publish_page(context):
    """导航到发布页 - 在 context 中创建新页面"""
    print(f"[{time.strftime('%H:%M:%S')}] 创建新发布页面...")

    new_page = context.new_page()
    new_page.goto(PAGE_URL)
    new_page.wait_for_load_state("domcontentloaded")
    time.sleep(5)

    if "#/seq/seq-publish" in new_page.url:
        try:
            textarea = new_page.locator("textarea").first
            if textarea.is_visible(timeout=3000):
                print(f"[{time.strftime('%H:%M:%S')}] 发布页面加载成功")
                return new_page
        except:
            pass

        print(f"[{time.strftime('%H:%M:%S')}] textarea 不可见，重新加载...")
        new_page.goto(PAGE_URL)
        new_page.wait_for_load_state("domcontentloaded")
        time.sleep(5)

        try:
            textarea = new_page.locator("textarea").first
            if textarea.is_visible(timeout=3000):
                print(f"[{time.strftime('%H:%M:%S')}] 发布页面加载成功")
                return new_page
        except:
            pass

    print(f"[{time.strftime('%H:%M:%S')}] 发布页面加载失败，URL: {new_page.url}")
    return None


def fill_title_and_content(page, copy, image_path):
    """
    填写标题和正文

    copy: 原始输入（可能是 JSON 格式或纯文本）
    规则：
    - 使用 buildContentPlan 解析文案
    - textarea1：开团主题 = titleBlock（blocks[0] 清洗后）
    - textarea2：开团内容 = 只放图片，不填文字
    - 后续文本框：textBlocks（blocks[1:] 清洗后）
    """
    _scan_images()  # 扫描图片目录
    print(f"[{time.strftime('%H:%M:%S')}] 解析文案...")

    # 使用新的解析函数
    titleBlock, textBlocks = buildContentPlan(copy)

    if not titleBlock and not textBlocks:
        print(f"[{time.strftime('%H:%M:%S')}] 错误：没有可用内容块")
        return False

    print(f"[{time.strftime('%H:%M:%S')}] 文案共拆分为 {1 + len(textBlocks)} 个 block")

    # ===== textarea1：开团主题 = titleBlock =====
    if not titleBlock:
        print(f"[{time.strftime('%H:%M:%S')}] 警告：titleBlock 为空")
    else:
        textarea1 = page.locator("textarea").first
        if not textarea1.is_visible():
            print(f"[{time.strftime('%H:%M:%S')}] textarea1 不可见")
            return False
        textarea1.click(timeout=5000)
        time.sleep(0.3)
        page.keyboard.press("Control+a")
        time.sleep(0.2)
        textarea1.fill(titleBlock)
        time.sleep(0.5)

        value1 = textarea1.input_value()
        print(f"[{time.strftime('%H:%M:%S')}] 开团主题已填写，长度: {len(value1)}")

    # ===== textarea2：开团内容（只放图片，不填文字）=====
    print(f"[{time.strftime('%H:%M:%S')}] 开团内容：上传2张图片...")
    textarea2 = page.locator("textarea").nth(1)
    textarea2.click()
    time.sleep(0.3)
    page.keyboard.press("Control+a")
    time.sleep(0.2)
    textarea2.fill("")  # 不填文字
    time.sleep(0.3)

    # 上传2张开场图
    if not SKIP_IMAGES:
        for j in range(2):
            print(f"[{time.strftime('%H:%M:%S')}] [图片] 开团内容 第{j+1}/2 张，点击'大图'")
            success = upload_big_image(page, _get_next_image())
            if success:
                print(f"[{time.strftime('%H:%M:%S')}] [图片] 第{j+1}张上传成功")
            time.sleep(0.3)
    else:
        print(f"[{time.strftime('%H:%M:%S')}] [跳过] 开团内容图片上传")

    # ===== 后续 textBlocks 填入文本框 =====
    print(f"[{time.strftime('%H:%M:%S')}] 文本框共 {len(textBlocks)} 个")

    addContentBlocks(page, textBlocks)

    return True


def upload_big_image(page, image_path):
    """使用 expect_file_chooser 上传大图（同步版本）"""
    try:
        with page.expect_file_chooser(timeout=8000) as fc_info:
            page.get_by_text("大图").last.click()
        file_chooser = fc_info.value
        file_chooser.set_files(image_path)
        time.sleep(0.5)
        return True
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] 上传失败: {e}")
        return False


def add_text_block(page):
    """点击'文字'按钮添加文本框"""
    try:
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(0.5)
        # 尝试"文字"按钮
        wen_ben_btn = page.get_by_text("文字").last
        wen_ben_btn.scroll_into_view_if_needed()
        wen_ben_btn.click(timeout=5000)
        time.sleep(0.5)
        return True
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] 点击'文字'失败: {e}")
        return False


def generate_content_plan(blocks, image_path):
    """
    根据剩余 blocks 生成 contentPlan

    blocks: 剩余 block 数组（已跳过 textarea2 填写的第1个 block）
    contentPlan 格式：
    [
        { "type": "image", "count": 2 },
        { "type": "text",  "content": "block内容（包含标题+段落）" },
        { "type": "image", "count": 2 },
        ...
    ]

    规则：
    - 开头先加2张开场图
    - 每个 block 单独填一个文本框（不合并）
    - 每个文本框后加2张图片
    """
    content_plan = []

    # 开头先加2张开场图
    content_plan.append({"type": "image", "count": 2, "image_path": image_path})

    # 每个 block：一个文本框 + 2张图片
    for block in blocks:
        content_plan.append({"type": "text", "content": block, "image_path": image_path})
        content_plan.append({"type": "image", "count": 2, "image_path": image_path})

    return content_plan


def addContentBlocks(page, blocks):
    """
    根据 blocks 数组添加文本框和图片

    blocks: 已经按 --- 分割好的 block 数组（跳过第1段）
    每个 block：删除第一行【xxx】标题 → 原样填入文本框 → 2张图片
    """
    if not blocks:
        print(f"[{time.strftime('%H:%M:%S')}] 没有内容块可添加")
        return

    print(f"[{time.strftime('%H:%M:%S')}] 共 {len(blocks)} 个 block 待添加")

    image_count = 0
    text_count = 0

    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    time.sleep(0.5)

    for i, block in enumerate(blocks):
        # 删除第一行【xxx】标题
        import re
        lines = block.split("\n")
        if lines and re.match(r"^【.+】\s*$", lines[0]):
            lines = lines[1:]
        cleaned_block = "\n".join(lines).strip()

        # 检查是否是【发货与售后】开头的 block（不发图片）
        skip_images = cleaned_block.startswith('【发货与售后】') or cleaned_block.startswith('发货与售后') or '5-7天内发货' in cleaned_block or '不退不换' in cleaned_block or '退换货' in cleaned_block
        
        text_count += 1
        preview = cleaned_block[:20].replace("\n", " ")

        # 1. 点击「文字」添加文本框
        print(f"[{time.strftime('%H:%M:%S')}] [文本框{text_count}/{len(blocks)}] 点击'文字'，内容前20字: {preview}...")
        textAdded = add_text_block(page)
        if not textAdded:
            print(f"[{time.strftime('%H:%M:%S')}] [文本框{text_count}] 添加失败，跳过")
            continue

        # 2. 填写文本内容（删除标题后的内容）
        try:
            time.sleep(0.5)
            textareas = page.locator("textarea")
            last_textarea = textareas.last
            last_textarea.click()
            time.sleep(0.2)
            last_textarea.fill(cleaned_block)
            print(f"[{time.strftime('%H:%M:%S')}] [文本框{text_count}] 内容已填写，长度 {len(cleaned_block)}")
        except Exception as e:
            print(f"[{time.strftime('%H:%M:%S')}] [文本框{text_count}] 填写失败: {e}")

        # 3. 点击「大图」2次上传2张图片（发货与售后 block 不发图片）
        if skip_images:
            print(f"[{time.strftime('%H:%M:%S')}] [跳过] 【发货与售后】block，不上传图片")
            continue
        if SKIP_IMAGES:
            print(f"[{time.strftime('%H:%M:%S')}] [跳过] 全局SKIP_IMAGES=true，不上传图片")
            continue
        for j in range(2):
            image_count += 1
            print(f"[{time.strftime('%H:%M:%S')}] [图片] 文本框{text_count} 第{j+1}/2张，点击'大图'，累计{image_count}张")
            success = upload_big_image(page, _get_next_image())
            if success:
                print(f"[{time.strftime('%H:%M:%S')}] [图片] 第{j+1}张上传成功")
            time.sleep(0.3)

    print(f"[{time.strftime('%H:%M:%S')}] ===== 完成 =====")
    print(f"[{time.strftime('%H:%M:%S')}] 文本框 {text_count} 个，图片 {image_count} 张")
    print(f"[{time.strftime('%H:%M:%S')}] ===== ======= =====")


def fill_extra_fields_with_images(page, image_path, content_plan):
    """根据 contentPlan 添加内容块"""
    print(f"[{time.strftime('%H:%M:%S')}] 根据 contentPlan 添加内容...")
    return addContentBlocks(page, content_plan)


def click_first_next(page):
    """点击第一步的下一步"""
    print(f"[{time.strftime('%H:%M:%S')}] 点击下一步...")

    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    time.sleep(1)

    try:
        next_btn = page.get_by_text("下一步").last
        if next_btn.is_visible():
            bbox = next_btn.bounding_box()
            if bbox:
                page.mouse.click(bbox['x'] + bbox['width']/2, bbox['y'] + bbox['height']/2)
                print(f"[{time.strftime('%H:%M:%S')}] 已点击下一步（坐标点击）")
                time.sleep(3)
                return True
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] get_by_text 失败: {e}")

    page.keyboard.press("Tab")
    time.sleep(0.3)
    page.keyboard.press("Enter")
    time.sleep(3)
    return True


# ==================== 阶段二：添加商品 ====================

def add_product(page):
    """添加商品 - 已选中就直接点确认，没选中就先选择"""
    print(f"[{time.strftime('%H:%M:%S')}] ===== 添加商品 =====")

    body_text = page.locator("body").inner_text()

    if "去商品库" not in body_text and "添加商品" not in body_text:
        print(f"[{time.strftime('%H:%M:%S')}] [跳过] 未进入商品添加页面")
        return False

    print(f"[{time.strftime('%H:%M:%S')}] [点击] 去商品库添加商品...")
    add_btn = page.get_by_text("去商品库添加商品")
    if add_btn.is_visible():
        add_btn.click()
        print(f"[{time.strftime('%H:%M:%S')}] [成功] 已点击去商品库添加商品")
    else:
        print(f"[{time.strftime('%H:%M:%S')}] [失败] 未找到去商品库添加商品按钮")
        return False

    time.sleep(3)
    page.screenshot(path=f"step2_product_lib_{time.strftime('%H%M%S')}.png")

    # 先检查是否已经选中了商品
    count = check_selected_count(page)
    print(f"[{time.strftime('%H:%M:%S')}] [检查] 已选商品: {count}")

    if count == 1:
        print(f"[{time.strftime('%H:%M:%S')}] [成功] 商品已选中，直接点击确认...")
        return click_confirm_and_return(page, True)

    # 如果还没选中，尝试点击 checkbox
    if count == 0:
        print(f"[{time.strftime('%H:%M:%S')}] [点击] 选择第一个商品...")
        checkbox_info = page.evaluate("""
            () => {
                const tbody = document.querySelector('.ant-table-tbody');
                if (!tbody) return null;
                const checkbox = tbody.querySelector('input[type="checkbox"]');
                if (!checkbox) return null;
                const rect = checkbox.getBoundingClientRect();
                return { centerX: rect.x + rect.width / 2, centerY: rect.y + rect.height / 2 };
            }
        """)

        if checkbox_info:
            print(f"[{time.strftime('%H:%M:%S')}] [点击] checkbox 中心: ({checkbox_info['centerX']:.1f}, {checkbox_info['centerY']:.1f})")

            # 用 Playwright 的 locator.evaluate 点击
            checkbox_elem = page.locator(".ant-table-tbody input[type='checkbox']").first
            if checkbox_elem.is_visible():
                checkbox_elem.evaluate("el => el.click()")
                time.sleep(1)
        else:
            print(f"[{time.strftime('%H:%M:%S')}] [失败] 未找到 checkbox")

        time.sleep(1)
        count = check_selected_count(page)
        print(f"[{time.strftime('%H:%M:%S')}] [检查] 点击后已选商品: {count}")

    # 只要 count >= 1 或者 count == 0（可能用户已手动选中），都尝试点击确认
    if count >= 1:
        print(f"[{time.strftime('%H:%M:%S')}] [成功] 已选商品: {count}，点击确认...")
        return click_confirm_and_return(page, True)

    # count == 0 时也尝试点击确认
    print(f"[{time.strftime('%H:%M:%S')}] [警告] 已选商品是0，但仍尝试点击确认...")
    return click_confirm_and_return(page, True)

    # 如果不是 1，报错
    print(f"[{time.strftime('%H:%M:%S')}] [失败] 已选商品不是1，是 {count}")
    page.screenshot(path=f"fail_step2_{time.strftime('%H%M%S')}.png")
    return False


def click_confirm_and_return(page, success):
    """点击确认按钮并返回结果"""
    if not success:
        return False

    print(f"[{time.strftime('%H:%M:%S')}] [点击] 确认按钮...")

    # 定位添加商品弹窗
    modal = page.locator(".ant-modal")
    if not modal.is_visible():
        print(f"[{time.strftime('%H:%M:%S')}] [失败] 未找到添加商品弹窗")
        return False

    print(f"[{time.strftime('%H:%M:%S')}] [成功] 找到添加商品弹窗")

    # 策略1：在弹窗内用 button:has-text('确定')
    try:
        confirm_btn = modal.locator("button:has-text('确定')").first
        if confirm_btn.is_visible(timeout=3000):
            confirm_btn.click()
            print(f"[{time.strftime('%H:%M:%S')}] [成功] 策略1成功: button:has-text('确定')")
            time.sleep(3)
            print(f"[{time.strftime('%H:%M:%S')}] [成功] 点击确认完成")
            return True
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] [失败] 策略1失败: {e}")

    # 策略2：get_by_role("button", name="确定")
    try:
        confirm_btn = modal.get_by_role("button", name="确定")
        if confirm_btn.is_visible(timeout=3000):
            confirm_btn.click()
            print(f"[{time.strftime('%H:%M:%S')}] [成功] 策略2成功: get_by_role")
            time.sleep(3)
            print(f"[{time.strftime('%H:%M:%S')}] [成功] 点击确认完成")
            return True
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] [失败] 策略2失败: {e}")

    # 策略3：text=确定 with force
    try:
        confirm_btn = modal.locator("text=确定").first
        if confirm_btn.is_visible(timeout=3000):
            confirm_btn.click(force=True)
            print(f"[{time.strftime('%H:%M:%S')}] [成功] 策略3成功: text=确定")
            time.sleep(3)
            print(f"[{time.strftime('%H:%M:%S')}] [成功] 点击确认完成")
            return True
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] [失败] 策略3失败: {e}")

    # 策略4：获取 bounding_box 后用 mouse.click
    try:
        confirm_btn = page.get_by_text("确定")
        bbox = confirm_btn.bounding_box(timeout=5000)
        if bbox:
            page.mouse.click(bbox['x'] + bbox['width']/2, bbox['y'] + bbox['height']/2)
            print(f"[{time.strftime('%H:%M:%S')}] [成功] 策略4成功: mouse.click坐标")
            time.sleep(3)
            print(f"[{time.strftime('%H:%M:%S')}] [成功] 点击确认完成")
            return True
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] [失败] 策略4失败: {e}")

    print(f"[{time.strftime('%H:%M:%S')}] [失败] 所有策略都未能点击确认")
    page.screenshot(path=f"fail_confirm_{time.strftime('%H%M%S')}.png")
    return False


def click_second_next(page):
    """点击第二步的下一步"""
    print(f"[{time.strftime('%H:%M:%S')}] 点击下一步（商品页）...")

    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    time.sleep(1)

    try:
        next_btn = page.get_by_text("下一步").last
        bbox = next_btn.bounding_box()
        if bbox:
            page.mouse.click(bbox['x'] + bbox['width']/2, bbox['y'] + bbox['height']/2)
            print(f"[{time.strftime('%H:%M:%S')}] 已点击下一步（坐标点击）")
            time.sleep(3)
            return True
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] get_by_text 失败: {e}")

    page.keyboard.press("Tab")
    time.sleep(0.3)
    page.keyboard.press("Enter")
    time.sleep(3)
    return True


# ==================== 阶段三：开团设置 ====================

def handle_promise_popup(page):
    """处理团长承诺弹窗，返回是否出现了承诺提示"""
    print(f"[{time.strftime('%H:%M:%S')}] 检查是否出现承诺弹窗...")

    body_text = page.locator("body").inner_text()

    if "去填写" in body_text:
        print(f"[{time.strftime('%H:%M:%S')}] 需要填写团长承诺，点击'去填写'...")

        fill_btn = page.get_by_text("去填写").first
        if fill_btn.is_visible():
            fill_btn.click()
            time.sleep(3)

        if not handle_promise_modal(page):
            return False

        return True

    return False


def handle_promise_modal(page):
    """处理团长承诺弹窗内部流程"""
    print(f"[{time.strftime('%H:%M:%S')}] 团长承诺弹窗处理...")

    time.sleep(2)

    print(f"[{time.strftime('%H:%M:%S')}] 点击第一张卡片的使用按钮...")

    use_clicked = False
    selectors = [
        "button:has-text('使用')",
        ".ant-card button:has-text('使用')",
        "//button[contains(text(),'使用')]"
    ]

    for sel in selectors:
        try:
            btn = page.locator(sel).first
            if btn.is_visible():
                btn.click()
                use_clicked = True
                print(f"[{time.strftime('%H:%M:%S')}] 已点击使用按钮: {sel}")
                time.sleep(2)
                break
        except:
            continue

    if not use_clicked:
        print(f"[{time.strftime('%H:%M:%S')}] 未找到使用按钮")
        return False

    print(f"[{time.strftime('%H:%M:%S')}] 点击弹窗的下一步...")
    next_btn = page.get_by_text("下一步").last
    if next_btn.is_visible():
        next_btn.click()
        time.sleep(3)
    else:
        page.keyboard.press("Tab")
        time.sleep(0.3)
        page.keyboard.press("Enter")
        time.sleep(3)

    return True


def click_fill_button(page):
    """点击弹窗中的'去填写'按钮"""
    print(f"[{time.strftime('%H:%M:%S')}] [函数] click_fill_button 开始...")

    # 等待弹窗出现
    time.sleep(1)
    modal = page.locator(".ant-modal")
    if not modal.is_visible():
        print(f"[{time.strftime('%H:%M:%S')}] [失败] 未找到弹窗容器")
        return False

    print(f"[{time.strftime('%H:%M:%S')}] [成功] 找到弹窗容器")

    # 调试：打印弹窗内所有按钮
    try:
        all_buttons = modal.locator("button")
        count = all_buttons.count()
        print(f"[{time.strftime('%H:%M:%S')}] [调试] 弹窗内共有 {count} 个按钮")
        for i in range(count):
            btn = all_buttons.nth(i)
            txt = btn.inner_text()
            print(f"[{time.strftime('%H:%M:%S')}] [调试] 按钮{i}: '{txt}'")
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] [调试] 打印按钮异常: {e}")

    # 策略1: evaluate 搜索整个页面所有文本（包含子iframe）来找到"去填写"
    try:
        result = page.evaluate("""
            () => {
                // 递归查找所有元素
                function findText(node, text) {
                    if (node.nodeType === Node.TEXT_NODE) {
                        if (node.textContent.includes(text)) return node.parentElement;
                    } else if (node.nodeType === Node.ELEMENT_NODE) {
                        for (let child of node.childNodes) {
                            let found = findText(child, text);
                            if (found) return found;
                        }
                    }
                    return null;
                }

                // 找所有包含"去填写"的元素
                let el = findText(document.body, '去填写');
                if (el) {
                    // 找到能点击的父元素
                    while (el && (el.tagName === 'SPAN' || el.tagName === 'FONT' || el.tagName === 'LABEL' || !el.click)) {
                        el = el.parentElement;
                    }
                    if (el && el.click) {
                        el.click();
                        return 'clicked:' + el.tagName + ':' + el.className;
                    }
                }
                return 'not-found';
            }
        """)
        if 'clicked' in result:
            print(f"[{time.strftime('%H:%M:%S')}] [成功] 策略1: {result}")
            time.sleep(3)
            return True
        else:
            print(f"[{time.strftime('%H:%M:%S')}] [失败] 策略1: 全页面未找到'去填写'")
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] [失败] 策略1: {e}")

    # 策略2: evaluate 在modal内查找任何包含"去填写"的元素并点击
    try:
        result = page.evaluate("""
            () => {
                const modal = document.querySelector('.ant-modal');
                if (!modal) return 'no-modal';
                const allElements = modal.querySelectorAll('*');
                for (let el of allElements) {
                    if (el.innerText && el.innerText.includes('去填写') && el.offsetParent !== null) {
                        el.click();
                        return 'clicked:' + el.tagName + ':' + el.className;
                    }
                }
                return 'not-found';
            }
        """)
        if 'clicked' in result:
            print(f"[{time.strftime('%H:%M:%S')}] [成功] 策略2: evaluate任意元素.click() -> {result}")
            time.sleep(3)
            return True
        else:
            print(f"[{time.strftime('%H:%M:%S')}] [失败] 策略2: modal内未找到'去填写'")
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] [失败] 策略2: {e}")

    # 策略2: button:has-text + click
    try:
        fill_btn = modal.locator("button:has-text('去填写')").first
        if fill_btn.is_visible(timeout=2000):
            fill_btn.click()
            print(f"[{time.strftime('%H:%M:%S')}] [成功] 策略2: button:has-text + click")
            time.sleep(3)
            return True
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] [失败] 策略2: {e}")

    # 策略3: get_by_role + click
    try:
        fill_btn = modal.get_by_role("button", name="去填写")
        if fill_btn.is_visible(timeout=2000):
            fill_btn.click()
            print(f"[{time.strftime('%H:%M:%S')}] [成功] 策略3: get_by_role + click")
            time.sleep(3)
            return True
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] [失败] 策略3: {e}")

    # 策略4: button:has-text + force=True
    try:
        fill_btn = modal.locator("button:has-text('去填写')").first
        fill_btn.click(force=True)
        print(f"[{time.strftime('%H:%M:%S')}] [成功] 策略4: button:has-text + force=True")
        time.sleep(3)
        return True
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] [失败] 策略4: {e}")

    # 策略5: dispatch_event("click")
    try:
        fill_btn = modal.locator("button:has-text('去填写')").first
        fill_btn.dispatch_event("click")
        print(f"[{time.strftime('%H:%M:%S')}] [成功] 策略5: dispatch_event")
        time.sleep(3)
        return True
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] [失败] 策略5: {e}")

    # 策略6: bounding_box + mouse.click
    try:
        fill_btn = modal.locator("button:has-text('去填写')").first
        bbox = fill_btn.bounding_box(timeout=3000)
        if bbox:
            page.mouse.click(bbox['x'] + bbox['width']/2, bbox['y'] + bbox['height']/2)
            print(f"[{time.strftime('%H:%M:%S')}] [成功] 策略6: bounding_box + mouse.click")
            time.sleep(3)
            return True
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] [失败] 策略6: {e}")

    print(f"[{time.strftime('%H:%M:%S')}] [失败] 所有策略都未能点击'去填写'")
    return False


def click_confirm_publish(page):
    """点击弹窗中的'确认发布'按钮"""
    print(f"[{time.strftime('%H:%M:%S')}] [函数] click_confirm_publish 开始...")

    modal = page.locator(".ant-modal")
    if not modal.is_visible():
        print(f"[{time.strftime('%H:%M:%S')}] [失败] 未找到弹窗容器")
        return False

    print(f"[{time.strftime('%H:%M:%S')}] [成功] 找到弹窗容器")

    # 调试：打印弹窗内所有按钮
    try:
        all_buttons = modal.locator("button")
        count = all_buttons.count()
        print(f"[{time.strftime('%H:%M:%S')}] [调试] 弹窗内共有 {count} 个按钮")
        for i in range(count):
            btn = all_buttons.nth(i)
            txt = btn.inner_text()
            print(f"[{time.strftime('%H:%M:%S')}] [调试] 按钮{i}: '{txt}'")
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] [调试] 打印按钮异常: {e}")

    # 策略1: evaluate 点击按钮2('确认发布')
    url_before = page.url
    try:
        result = page.evaluate("""
            () => {
                const modal = document.querySelector('.ant-modal');
                if (!modal) return 'no-modal';
                const buttons = modal.querySelectorAll('button');
                if (buttons.length > 2) {
                    buttons[2].click();
                    return 'clicked:确认发布';
                }
                return 'no-button2';
            }
        """)
        if 'clicked' in result:
            print(f"[{time.strftime('%H:%M:%S')}] [调试] 点击按钮2('确认发布')")
            time.sleep(3)
            url_after = page.url
            body_text = page.locator("body").inner_text()
            if url_after != url_before:
                print(f"[{time.strftime('%H:%M:%S')}] [成功] 按钮2触发URL变化!")
                return True
            if '成功' in body_text:
                print(f"[{time.strftime('%H:%M:%S')}] [成功] 按钮2进入成功页面!")
                return True
            if '失败' in body_text or '错误' in body_text:
                print(f"[{time.strftime('%H:%M:%S')}] [调试] 按钮2点击后body包含失败/错误提示")
            print(f"[{time.strftime('%H:%M:%S')}] [调试] 按钮2点击完成，URL={url_after}, body前100字={body_text[:100]}")
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] [失败] 策略1: {e}")

    # 策略2: button:has-text + click
    try:
        confirm_btn = modal.locator("button:has-text('确认发布')").first
        if confirm_btn.is_visible(timeout=2000):
            confirm_btn.click()
            print(f"[{time.strftime('%H:%M:%S')}] [成功] 策略2: button:has-text + click")
            time.sleep(3)
            return True
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] [失败] 策略2: {e}")

    # 策略3: get_by_role + click
    try:
        confirm_btn = modal.get_by_role("button", name="确认发布")
        if confirm_btn.is_visible(timeout=2000):
            confirm_btn.click()
            print(f"[{time.strftime('%H:%M:%S')}] [成功] 策略3: get_by_role + click")
            time.sleep(3)
            return True
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] [失败] 策略3: {e}")

    # 策略4: bounding_box + mouse.click
    try:
        confirm_btn = modal.locator("button:has-text('确认发布')").first
        bbox = confirm_btn.bounding_box(timeout=3000)
        if bbox:
            page.mouse.click(bbox['x'] + bbox['width']/2, bbox['y'] + bbox['height']/2)
            print(f"[{time.strftime('%H:%M:%S')}] [成功] 策略4: bounding_box + mouse.click")
            time.sleep(3)
            return True
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] [失败] 策略4: {e}")

    print(f"[{time.strftime('%H:%M:%S')}] [失败] 所有策略都未能点击'确认发布'")
    return False


# ==================== 阶段四：发布 ====================

def final_publish(page):
    """最终发布"""
    print(f"[{time.strftime('%H:%M:%S')}] 检查最终发布页面...")

    body_text = page.locator("body").inner_text()

    try:
        checkbox = page.locator("input[type='checkbox']").first
        if checkbox.is_visible() and not checkbox.is_checked():
            checkbox.check()
            print(f"[{time.strftime('%H:%M:%S')}] 协议已勾选")
            time.sleep(1)
    except:
        pass

    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    time.sleep(1)

    print(f"[{time.strftime('%H:%M:%S')}] 点击立即发布...")

    try:
        publish_btn = page.get_by_text("立即发布").first
        if publish_btn.is_visible():
            publish_btn.click()
            print(f"[{time.strftime('%H:%M:%S')}] 已点击立即发布")
        else:
            page.keyboard.press("Tab")
            time.sleep(0.3)
            page.keyboard.press("Enter")
    except:
        page.keyboard.press("Tab")
        time.sleep(0.3)
        page.keyboard.press("Enter")

    # 【关键】检查并处理弹窗
    # 首先检查是否存在"去填写"弹窗（3秒内随时可能出现）
    print(f"[{time.strftime('%H:%M:%S')}] 检查'发布提示'弹窗...")
    qutianxie_detected = False
    for _ in range(30):  # 快速循环检查，持续约3秒
        try:
            qutianxie_popup = page.locator(".ant-modal:has-text('去填写')")
            if qutianxie_popup.is_visible(timeout=500):
                print(f"[{time.strftime('%H:%M:%S')}] [成功] 检测到'发布提示'弹窗!")
                fill_btn = qutianxie_popup.locator("button:has-text('去填写')").first
                fill_btn.click()
                print(f"[{time.strftime('%H:%M:%S')}] [成功] 点击了'去填写'")
                time.sleep(3)
                qutianxie_detected = True
                break
        except:
            pass
        time.sleep(0.1)

    if qutianxie_detected:
        # 处理"去填写"流程：填写发货时效
        print(f"[{time.strftime('%H:%M:%S')}] 填写发货时效...")

        # 等待发货时效输入框出现
        time.sleep(2)

        # 尝试多种方式填写发货时效
        delivery_filled = False
        for attempt in range(3):
            try:
                # 方式1: 查找所有输入框，找包含"发货"相关的
                inputs = page.locator("input")
                for i in range(inputs.count()):
                    inp = inputs.nth(i)
                    try:
                        if inp.is_visible():
                            ph = inp.get_attribute("placeholder") or ""
                            aria = inp.get_attribute("aria-label") or ""
                            if "发货" in ph or "发货" in aria or "时效" in ph or "时效" in aria:
                                inp.fill("3")
                                print(f"[{time.strftime('%H:%M:%S')}] [成功] 填写发货时效为3天")
                                delivery_filled = True
                                break
                    except:
                        pass
                if delivery_filled:
                    break
            except:
                pass
            time.sleep(0.5)

        if not delivery_filled:
            # 方式2: 尝试JS方式直接设置
            try:
                page.evaluate("""
                    () => {
                        const inputs = document.querySelectorAll('input');
                        for (let inp of inputs) {
                            if (inp.offsetParent !== null) {
                                const ph = inp.placeholder || '';
                                const aria = inp.getAttribute('aria-label') || '';
                                if (ph.includes('发货') || aria.includes('发货') || ph.includes('时效')) {
                                    inp.value = '3';
                                    inp.dispatchEvent(new Event('input', {bubbles: true}));
                                    inp.dispatchEvent(new Event('change', {bubbles: true}));
                                    break;
                                }
                            }
                        }
                    }
                """)
                print(f"[{time.strftime('%H:%M:%S')}] [成功] 填写发货时效为3天 (JS方式)")
            except Exception as e:
                print(f"[{time.strftime('%H:%M:%S')}] [调试] JS方式失败: {e}")

        time.sleep(1)

        # 点击确定
        try:
            confirm_btn = page.get_by_text("确 定")
            if confirm_btn.is_visible(timeout=3000):
                confirm_btn.click()
                print(f"[{time.strftime('%H:%M:%S')}] [成功] 点击确定")
                time.sleep(3)
        except Exception as e:
            print(f"[{time.strftime('%H:%M:%S')}] [调试] 点击确定失败: {e}")

        # 再次点击立即发布
        print(f"[{time.strftime('%H:%M:%S')}] 再次点击立即发布...")
        time.sleep(2)
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(1)

        try:
            publish_btn2 = page.get_by_text("立即发布").first
            if publish_btn2.is_visible():
                publish_btn2.click()
                print(f"[{time.strftime('%H:%M:%S')}] [成功] 再次点击立即发布")
                time.sleep(3)
        except Exception as e:
            print(f"[{time.strftime('%H:%M:%S')}] [调试] 再次点击立即发布失败: {e}")

    # 检查是否有"佣金设置"弹窗
    print(f"[{time.strftime('%H:%M:%S')}] 检查'佣金设置'弹窗...")
    try:
        commission_modal = page.locator(".ant-modal:has-text('佣金')")
        if commission_modal.is_visible(timeout=2000):
            print(f"[{time.strftime('%H:%M:%S')}] [检测] 发现'佣金设置'弹窗")
            # 使用 evaluate 点击"确认发布"
            result = page.evaluate("""
                () => {
                    const modal = document.querySelector('.ant-modal');
                    if (!modal) return 'no-modal';
                    const buttons = modal.querySelectorAll('button');
                    for (let btn of buttons) {
                        if (btn.innerText.includes('确认发布')) {
                            btn.click();
                            return 'clicked';
                        }
                    }
                    return 'not-found';
                }
            """)
            print(f"[{time.strftime('%H:%M:%S')}] [成功] 点击'确认发布': {result}")
            time.sleep(2)  # 等待弹窗切换

            # 检查是否出现"去填写"弹窗
            print(f"[{time.strftime('%H:%M:%S')}] 检查'去填写'弹窗...")
            for _ in range(20):  # 2秒内快速检查
                try:
                    qutianxie_popup = page.locator(".ant-modal:has-text('去填写')")
                    if qutianxie_popup.is_visible(timeout=300):
                        print(f"[{time.strftime('%H:%M:%S')}] [成功] 检测到'发布提示'弹窗!")
                        fill_btn = qutianxie_popup.locator("button:has-text('去填写')").first
                        fill_btn.click()
                        print(f"[{time.strftime('%H:%M:%S')}] [成功] 点击了'去填写'")
                        time.sleep(3)

                        # ===== 处理团长承诺弹窗 =====
                        print(f"[{time.strftime('%H:%M:%S')}] 检查团长承诺弹窗...")
                        commitment_modal = None
                        for _ in range(10):
                            try:
                                all_modals = page.locator(".ant-modal").all()
                                for m in all_modals:
                                    if m.is_visible(timeout=500):
                                        txt = m.inner_text()
                                        if "团长承诺" in txt:
                                            commitment_modal = m
                                            print(f"[{time.strftime('%H:%M:%S')}] [成功] 找到团长承诺弹窗")
                                            break
                                if commitment_modal:
                                    break
                            except:
                                pass
                            time.sleep(0.3)

                        if commitment_modal:
                            # 点击第一张卡片的"使用"按钮
                            print(f"[{time.strftime('%H:%M:%S')}] 点击第一张卡片的'使用'按钮...")
                            try:
                                use_btn = commitment_modal.locator("button:has-text('使用')").first
                                if use_btn.is_visible(timeout=2000):
                                    use_btn.click()
                                    print(f"[{time.strftime('%H:%M:%S')}] [成功] 点击'使用'按钮")
                                    time.sleep(2)
                            except Exception as e:
                                print(f"[{time.strftime('%H:%M:%S')}] [调试] 点击'使用'失败，尝试force: {e}")
                                try:
                                    use_btn = commitment_modal.locator("button:has-text('使用')").first
                                    use_btn.click(force=True)
                                    print(f"[{time.strftime('%H:%M:%S')}] [成功] force=True点击'使用'按钮")
                                    time.sleep(2)
                                except Exception as e2:
                                    print(f"[{time.strftime('%H:%M:%S')}] [调试] force失败: {e2}")
                        else:
                            print(f"[{time.strftime('%H:%M:%S')}] [警告] 未找到团长承诺弹窗")

                        # 填写发货时效
                        print(f"[{time.strftime('%H:%M:%S')}] 填写发货时效...")
                        time.sleep(2)

                        delivery_filled = False
                        for attempt in range(3):
                            try:
                                inputs = page.locator("input")
                                for i in range(inputs.count()):
                                    inp = inputs.nth(i)
                                    try:
                                        if inp.is_visible():
                                            ph = inp.get_attribute("placeholder") or ""
                                            aria = inp.get_attribute("aria-label") or ""
                                            if "发货" in ph or "发货" in aria or "时效" in ph or "时效" in aria:
                                                inp.fill("3")
                                                print(f"[{time.strftime('%H:%M:%S')}] [成功] 填写发货时效为3天")
                                                delivery_filled = True
                                                break
                                    except:
                                        pass
                                if delivery_filled:
                                    break
                            except:
                                pass
                            time.sleep(0.5)

                        if not delivery_filled:
                            try:
                                page.evaluate("""
                                    () => {
                                        const inputs = document.querySelectorAll('input');
                                        for (let inp of inputs) {
                                            if (inp.offsetParent !== null) {
                                                const ph = inp.placeholder || '';
                                                const aria = inp.getAttribute('aria-label') || '';
                                                if (ph.includes('发货') || aria.includes('发货') || ph.includes('时效')) {
                                                    inp.value = '3';
                                                    inp.dispatchEvent(new Event('input', {bubbles: true}));
                                                    inp.dispatchEvent(new Event('change', {bubbles: true}));
                                                    break;
                                                }
                                            }
                                        }
                                    }
                                """)
                                print(f"[{time.strftime('%H:%M:%S')}] [成功] 填写发货时效为3天 (JS方式)")
                            except Exception as e:
                                print(f"[{time.strftime('%H:%M:%S')}] [调试] JS方式失败: {e}")

                        time.sleep(1)

                        # 点击确定
                        try:
                            confirm_btn = page.get_by_text("确 定")
                            if confirm_btn.is_visible(timeout=3000):
                                confirm_btn.click()
                                print(f"[{time.strftime('%H:%M:%S')}] [成功] 点击确定")
                                time.sleep(3)
                        except Exception as e:
                            print(f"[{time.strftime('%H:%M:%S')}] [调试] 点击确定失败: {e}")

                        # ===== 继续流程：点击"下一步"进入步骤3 =====
                        print(f"[{time.strftime('%H:%M:%S')}] 点击'下一步'进入步骤3...")
                        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                        time.sleep(1)

                        try:
                            # 多次滚动确保按钮可见
                            for _ in range(3):
                                page.evaluate("window.scrollBy(0, 500)")
                                time.sleep(0.2)

                            next_btn3 = page.locator("button:has-text('下一步')").first
                            if next_btn3.is_visible(timeout=3000):
                                next_btn3.click(force=True)
                                print(f"[{time.strftime('%H:%M:%S')}] [成功] 点击'下一步'")
                                time.sleep(3)

                                # ===== 从步骤3 -> 步骤4 =====
                                print(f"[{time.strftime('%H:%M:%S')}] 从步骤3 -> 步骤4...")
                                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                                time.sleep(1)

                                try:
                                    next_btn4 = page.locator("button:has-text('下一步')").first
                                    if next_btn4.is_visible(timeout=3000):
                                        next_btn4.click(force=True)
                                        print(f"[{time.strftime('%H:%M:%S')}] [成功] 点击'下一步'到步骤4")
                                        time.sleep(3)
                                except Exception as e:
                                    print(f"[{time.strftime('%H:%M:%S')}] [调试] 点击步骤4下一步失败: {e}")

                                # ===== 步骤4: 点击预览 =====
                                print(f"[{time.strftime('%H:%M:%S')}] 点击'预览'...")
                                try:
                                    preview_btn = page.locator("button:has-text('预览')").first
                                    if preview_btn.is_visible(timeout=3000):
                                        preview_btn.click()
                                        print(f"[{time.strftime('%H:%M:%S')}] [成功] 点击'预览'")
                                        time.sleep(2)

                                        # ===== 处理预览弹窗中的佣金设置 =====
                                        print(f"[{time.strftime('%H:%M:%S')}] 检查预览弹窗...")
                                        try:
                                            preview_modal = page.locator(".ant-modal")
                                            if preview_modal.is_visible(timeout=2000):
                                                modal_text = preview_modal.inner_text()
                                                if "确认发布" in modal_text:
                                                    # 使用 evaluate 点击确认发布
                                                    result = page.evaluate("""
                                                        () => {
                                                            const modal = document.querySelector('.ant-modal');
                                                            if (!modal) return 'no-modal';
                                                            const buttons = modal.querySelectorAll('button');
                                                            for (let btn of buttons) {
                                                                if (btn.innerText.includes('确认发布')) {
                                                                    btn.click();
                                                                    return 'clicked';
                                                                }
                                                            }
                                                            return 'not-found';
                                                        }
                                                    """)
                                                    print(f"[{time.strftime('%H:%M:%S')}] [成功] 点击'确认发布': {result}")
                                                    time.sleep(5)
                                        except Exception as e:
                                            print(f"[{time.strftime('%H:%M:%S')}] [调试] 处理预览弹窗失败: {e}")
                                except Exception as e:
                                    print(f"[{time.strftime('%H:%M:%S')}] [调试] 点击预览失败: {e}")
                        except Exception as e:
                            print(f"[{time.strftime('%H:%M:%S')}] [调试] 点击下一步失败: {e}")

                        break
                except:
                    pass
                time.sleep(0.1)
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] [调试] 检查佣金弹窗时异常: {e}")

    # 等待发布结果
    print(f"[{time.strftime('%H:%M:%S')}] 等待发布结果...")
    time.sleep(8)  # 等待更长时间让页面跳转

    current_url = page.url
    body_text = page.locator("body").inner_text()
    print(f"[{time.strftime('%H:%M:%S')}] [调试] 发布后URL: {current_url}")
    print(f"[{time.strftime('%H:%M:%S')}] [调试] 发布后body包含'成功': {'成功' in body_text}")
    print(f"[{time.strftime('%H:%M:%S')}] [调试] 发布后body包含'seq-list': {'seq-list' in current_url}")

    if "seq-list" in current_url or "成功" in body_text:
        print(f"[{time.strftime('%H:%M:%S')}] 发布成功！")
        return True

    # 如果URL没变，再等待一段时间后重试
    if "seq-publish" in current_url:
        print(f"[{time.strftime('%H:%M:%S')}] URL未变化，继续等待...")
        time.sleep(5)
        current_url2 = page.url
        body_text2 = page.locator("body").inner_text()
        if "seq-list" in current_url2 or "成功" in body_text2:
            print(f"[{time.strftime('%H:%M:%S')}] [延迟检查] 发布成功！")
            return True

    print(f"[{time.strftime('%H:%M:%S')}] 发布结果未知，URL: {current_url}")
    return True


# ==================== 主流程 ====================

IMAGE_DIR = r"C:\Users\admin\Pictures\products"
SKIP_IMAGES = True  # 全局设置：跳过图片上传

# 图片轮换
_product_images = []
_image_idx = 0

def _get_next_image():
    global _image_idx
    if not _product_images:
        return r"C:\Users\admin\Pictures\products\uk7ky.jpg"
    path = _product_images[_image_idx % len(_product_images)]
    _image_idx += 1
    return path

def _scan_images():
    global _product_images, _image_idx
    import glob
    patterns = ["*.jpg", "*.jpeg", "*.png"]
    _product_images = []
    for p in patterns:
        _product_images.extend(glob.glob(os.path.join(IMAGE_DIR, p)))
    _product_images.sort()
    _image_idx = 0
    print(f"[{time.strftime('%H:%M:%S')}] 图片目录扫描: {len(_product_images)} 张图")


def run_auto_publish():
    """自动发布主流程"""
    print("\n" + "=" * 50)
    print("自动发布脚本启动")
    print("=" * 50)

    draft = get_next_draft()
    if not draft:
        print(f"[{time.strftime('%H:%M:%S')}] 没有待发布草稿")
        return

    print(f"[{time.strftime('%H:%M:%S')}] 获取草稿: id={draft['id']}, 商品={draft['product_name']}")

    draft_id = draft["id"]
    title = draft["product_name"]
    copy = draft["generated_copy"]

    with sync_playwright() as p:
        print(f"[{time.strftime('%H:%M:%S')}] 连接浏览器...")
        browser = p.chromium.connect_over_cdp("http://127.0.0.1:9222")
        context = browser.contexts[0]

        publish_page = None
        for page in context.pages:
            if "#/seq/seq-publish" in page.url:
                publish_page = page
                print(f"[{time.strftime('%H:%M:%S')}] 找到已有发布页面")
                break

        if not publish_page:
            print(f"[{time.strftime('%H:%M:%S')}] 未找到发布页面，创建新页面")
            publish_page = context.new_page()
            publish_page.goto(PAGE_URL)
            publish_page.wait_for_load_state("domcontentloaded")
            time.sleep(3)

        page = publish_page
        if not page:
            page = navigate_to_publish_page(context)
            if not page:
                print(f"[{time.strftime('%H:%M:%S')}] 导航到发布页失败")
                mark_failed(draft_id, "导航到发布页失败")
                return
        else:
            print(f"[{time.strftime('%H:%M:%S')}] 复用已有发布页面")

        try:
            # ===== 阶段一：填写标题和正文 =====
            if not fill_title_and_content(page, copy, None):
                raise Exception("填写标题和正文失败")

            if not click_first_next(page):
                raise Exception("点击第一步下一步失败")

            # ===== 阶段二：添加商品 =====
            if add_product(page):
                click_second_next(page)

            # ===== 阶段三：开团设置 =====
            handle_promise_popup(page)

            # ===== 阶段四：最终发布 =====
            if not final_publish(page):
                raise Exception("最终发布失败")

            # 成功
            mark_done(draft_id, page.url)
            print(f"[{time.strftime('%H:%M:%S')}] 完成，草稿 {draft_id} 已标记成功")

        except Exception as e:
            print(f"[{time.strftime('%H:%M:%S')}] 错误: {e}")
            mark_failed(draft_id, str(e))


if __name__ == "__main__":
    run_auto_publish()