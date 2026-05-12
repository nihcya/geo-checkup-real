"""
DOM Inspector — 探测 7 个 Batch 2 引擎的 DOM 选择器
运行方式: python dom_inspector.py
"""
import asyncio
import json
import re
from pathlib import Path
from playwright.async_api import async_playwright

BATCH2_ENGINES = [
    {
        "id": "yiyan",
        "name": "文心一言",
        "url": "https://yiyan.baidu.com",
        "desc": "在输入框输入'可口可乐公司介绍'，然后分析DOM结构",
    },
    {
        "id": "qianwen",
        "name": "千问",
        "url": "https://qianwen.ai.com",
        "desc": "在输入框输入'可口可乐公司介绍'，然后分析DOM结构",
    },
    {
        "id": "nami",
        "name": "纳米AI",
        "url": "https://nami.sensetime.com",
        "desc": "在输入框输入'可口可乐公司介绍'，然后分析DOM结构",
    },
    {
        "id": "xinghuo",
        "name": "讯飞星火",
        "url": "https://xinghuo.xfyun.cn",
        "desc": "在输入框输入'可口可乐公司介绍'，然后分析DOM结构",
    },
    {
        "id": "baidu_ai",
        "name": "百度AI搜索",
        "url": "https://www.baidu.com/s?wd=%E5%8F%AF%E5%8F%AF%E4%B9%90%E4%B9%90%E5%85%AC%E5%8F%B8&ai=1",
        "desc": "分析百度AI搜索结果页面的DOM结构",
    },
    {
        "id": "douyin",
        "name": "抖音AI",
        "url": "https://www.douyin.com/search/%E5%8F%AF%E5%8F%AF%E4%B9%90%E4%B9%90",
        "desc": "分析抖音搜索页面的DOM结构",
    },
    {
        "id": "quark",
        "name": "夸克AI",
        "url": "https://quark.cn",
        "desc": "在输入框输入'可口可乐公司介绍'，然后分析DOM结构",
    },
]

# 常见输入字段选择器
INPUT_SELECTORS = [
    "textarea[placeholder*='请']",
    "textarea[placeholder*='想']",
    "textarea[placeholder*='输入']",
    "textarea[placeholder*='问']",
    "textarea[placeholder*='search']",
    "textarea[placeholder*='Search']",
    "textarea",
    '[contenteditable="true"]',
    '[contenteditable=""]',
    "[role='textbox']",
    "input[type='search']",
    "input[placeholder*='搜索']",
    "input[placeholder*='请']",
]

# 常见提交按钮选择器
BUTTON_SELECTORS = [
    "button[type='submit']",
    "button:has-text('发送')",
    "button:has-text('提交')",
    "button:has-text('发送')",
    "button:has-text('问')",
    "button:has-text('搜索')",
    "button[aria-label*='发送']",
    "button[aria-label*='submit']",
    "[data-testid='send-button']",
    ".send-btn",
    "[class*='send']",
]

# 常见消息/响应容器选择器
RESPONSE_SELECTORS = [
    "[class*='message']",
    "[class*='response']",
    "[class*='answer']",
    "[class*='result']",
    "[class*='content']",
    "[class*='chat']",
    "[class*='bubble']",
    "[class*='text']",
    "[role='article']",
    "[data-testid='message']",
]


def find_login_page(page) -> bool:
    """检测是否需要登录"""
    login_indicators = [
        "[class*='login']",
        "[class*='signin']",
        "[id*='login']",
        "[class*='login-modal']",
        "text=登录",
        "text=登录后",
        "text=请先登录",
    ]
    for sel in login_indicators:
        try:
            if page.locator(sel).first.is_visible(timeout=2000):
                return True
        except Exception:
            pass
    return False


def try_selectors(page, selectors, attr=None) -> list[dict]:
    """尝试多个选择器，返回匹配结果"""
    results = []
    for sel in selectors:
        try:
            loc = page.locator(sel)
            count = loc.count()
            if count > 0:
                visible = 0
                for i in range(min(count, 3)):
                    try:
                        if loc.nth(i).is_visible(timeout=1000):
                            visible += 1
                    except Exception:
                        pass
                results.append({
                    "selector": sel,
                    "total": count,
                    "visible": visible,
                })
        except Exception:
            pass
    return results


async def inspect_engine(browser, engine: dict) -> dict:
    """检查单个引擎的 DOM 结构"""
    ctx = await browser.new_context(
        viewport={"width": 1400, "height": 900},
        locale="zh-CN",
    )
    page = await ctx.new_page()
    result = {
        "id": engine["id"],
        "name": engine["name"],
        "url": engine["url"],
        "login": False,
        "input_fields": [],
        "buttons": [],
        "response_containers": [],
        "notes": "",
        "screenshot": f"screenshots/{engine['id']}_initial.png",
    }

    try:
        print(f"\n{'='*60}")
        print(f"🔍 探测: {engine['name']} ({engine['url']})")
        print(f"{'='*60}")

        await page.goto(engine["url"], timeout=30000, wait_until="networkidle")
        await asyncio.sleep(2)
        await page.screenshot(path=result["screenshot"])
        print(f"  📸 截图已保存: {result['screenshot']}")

        # 检测登录
        if find_login_page(page):
            result["login"] = True
            result["notes"] = "检测到登录页面"
            print(f"  ⚠️  登录页面")
            return result

        # 尝试输入选择器
        result["input_fields"] = try_selectors(page, INPUT_SELECTORS)
        if result["input_fields"]:
            print(f"  ✏️  找到 {len(result['input_fields'])} 个输入相关元素")
            for item in result["input_fields"][:3]:
                print(f"      {item['selector']} (total={item['total']}, visible={item['visible']})")
        else:
            print(f"  ⚠️  未找到输入框")

        # 尝试按钮选择器
        result["buttons"] = try_selectors(page, BUTTON_SELECTORS)
        if result["buttons"]:
            print(f"  🔘 找到 {len(result['buttons'])} 个按钮相关元素")
            for item in result["buttons"][:3]:
                print(f"      {item['selector']} (total={item['total']}, visible={item['visible']})")

        # 尝试响应容器选择器
        result["response_containers"] = try_selectors(page, RESPONSE_SELECTORS)
        if result["response_containers"]:
            print(f"  📦 找到 {len(result['response_containers'])} 个响应容器元素")
            for item in result["response_containers"][:3]:
                print(f"      {item['selector']} (total={item['total']}, visible={item['visible']})")

        # 额外分析：列出页面上所有 textarea 和 input
        print(f"\n  📋 页面完整 input/textarea 清单:")
        try:
            for i, el in enumerate(page.query_selector_all("textarea, input[type='text'], input[type='search'], [contenteditable='true']")):
                tag = await el.evaluate("el => el.tagName")
                attrs = await el.evaluate("""el => ({
                    placeholder: el.placeholder,
                    type: el.type,
                    contenteditable: el.contentEditable,
                    className: el.className,
                    id: el.id,
                    visible: el.offsetParent !== null,
                    rect: { w: el.offsetWidth, h: el.offsetHeight }
                })""")
                if attrs.get("visible"):
                    print(f"      [{i}] <{tag}> class='{attrs.get('className', '')[:60]}' id='{attrs.get('id', '')}' placeholder='{attrs.get('placeholder', '')[:30]}' ({attrs['rect']['w']}x{attrs['rect']['h']})")
        except Exception as e:
            print(f"      (分析出错: {e})")

        # 分析页面所有 button
        print(f"\n  📋 页面按钮清单:")
        try:
            for i, el in enumerate(page.query_selector_all("button")):
                attrs = await el.evaluate("""el => ({
                    text: el.textContent.trim().substring(0, 40),
                    className: el.className,
                    id: el.id,
                    type: el.type,
                    ariaLabel: el.getAttribute('aria-label'),
                    visible: el.offsetParent !== null,
                })""")
                if attrs.get("visible") and attrs.get("text"):
                    print(f"      [{i}] text='{attrs['text']}' class='{attrs.get('className', '')[:50]}' aria-label='{attrs.get('ariaLabel', '')}'")
        except Exception as e:
            print(f"      (分析出错: {e})")

        # 截图
        await page.screenshot(path=f"screenshots/{engine['id']}_snapshot.png")
        print(f"  📸 快照截图: screenshots/{engine['id']}_snapshot.png")

    except Exception as e:
        result["notes"] = f"错误: {str(e)[:100]}"
        print(f"  ❌ 错误: {e}")
    finally:
        await ctx.close()

    return result


async def main():
    output_dir = Path("c:/Users/Administrator/WorkBuddy/20260512111619/geo-checkup/screenshots")
    output_dir.mkdir(exist_ok=True)

    all_results = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)

        for engine in BATCH2_ENGINES:
            result = await inspect_engine(browser, engine)
            all_results.append(result)

        await browser.close()

    # 保存结果
    report_path = "c:/Users/Administrator/WorkBuddy/20260512111619/geo-checkup/dom_inspection_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)
    print(f"\n✅ 结果已保存: {report_path}")
    return all_results


if __name__ == "__main__":
    asyncio.run(main())
