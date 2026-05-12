"""
DOM Final Inspector — 针对 SPA 页面的深入探测
等待 JS 渲染完成后分析 DOM
"""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

SITES = [
    ("quark", "夸克AI", "https://quark.cn/l/10002"),
    ("yiyan", "文心一言", "https://yiyan.baidu.com"),
    ("qianwen", "千问", "https://tongyi.com"),
    ("xinghuo", "讯飞星火", "https://xinghuo.xfyun.cn"),
    ("baidu_ai", "百度AI", "https://www.baidu.com/s?wd=%E5%8F%AF%E5%8F%AF%E4%B9%90%E4%B9%90&ai=1"),
    ("douyin", "抖音", "https://www.douyin.com"),
]

def deep_inspect(page, sid):
    """深入分析页面 DOM"""
    print(f"\n  === DEEP DOM ANALYSIS ===")

    # 等待足够长让 SPA 渲染
    page.wait_for_timeout(5000)

    # 截图
    page.screenshot(path=f"screenshots/{sid}_deep.png")

    # 找输入框
    print(f"\n  [INPUT FIELDS]")
    input_selectors = [
        "textarea",
        "input[type='text']",
        "input[type='search']",
        "input[placeholder]",
        "[contenteditable='true']",
        "[role='textbox']",
        "[role='searchbox']",
    ]

    for sel in input_selectors:
        try:
            loc = page.locator(sel)
            n = loc.count()
            if n > 0:
                for i in range(min(n, 5)):
                    try:
                        el = loc.nth(i)
                        visible = el.is_visible(timeout=2000)
                        if visible:
                            info = el.evaluate("""el => ({
                                tag: el.tagName,
                                placeholder: (el.placeholder || '').substring(0,50),
                                type: el.type || '',
                                cls: (el.className || '').substring(0,80),
                                id: el.id || '',
                                w: el.offsetWidth,
                                h: el.offsetHeight,
                                ariaLabel: el.getAttribute('aria-label') || '',
                                dataTestId: el.getAttribute('data-testid') || '',
                                contenteditable: el.contentEditable,
                                name: el.getAttribute('name') || '',
                            })""")
                            if info["w"] > 30:
                                print(f"    [{sel}] #{i}: ph='{info['placeholder']}' cls='{info['cls'][:60]}' id='{info['id'][:20]}' w={info['w']} h={info['h']} aria='{info['ariaLabel'][:20]}'")
                    except Exception:
                        pass
        except Exception:
            pass

    # 找按钮
    print(f"\n  [BUTTONS]")
    try:
        for el in page.query_selector_all("button"):
            info = el.evaluate("""el => ({
                text: (el.textContent || '').trim().substring(0,30),
                cls: (el.className || '').substring(0,70),
                id: el.id || '',
                ariaLabel: el.getAttribute('aria-label') || '',
                dataTest: el.getAttribute('data-testid') || '',
                visible: el.offsetParent !== null,
                type: el.type || '',
            })""")
            if info["visible"] and info["text"]:
                print(f"    BTN: text='{info['text']}' cls='{info['cls'][:50]}' aria='{info['ariaLabel'][:25]}' type='{info['type']}'")
    except Exception as e:
        print(f"    (error: {e})")

    # 找特定容器
    print(f"\n  [RESPONSE/MESSAGE CONTAINERS]")
    container_selectors = [
        "[class*='message']",
        "[class*='chat']",
        "[class*='response']",
        "[class*='result']",
        "[class*='bubble']",
        "[class*='content']",
        "[class*='answer']",
        "[class*='render']",
    ]
    for sel in container_selectors:
        try:
            loc = page.locator(sel)
            n = loc.count()
            if n > 0:
                for i in range(min(n, 3)):
                    try:
                        el = loc.nth(i)
                        visible = el.is_visible(timeout=1000)
                        if visible:
                            info = el.evaluate("""el => ({
                                cls: (el.className || '').substring(0,80),
                                id: el.id || '',
                                tag: el.tagName,
                                w: el.offsetWidth,
                                h: el.offsetHeight,
                                text: (el.textContent || '').trim().substring(0,50),
                            })""")
                            if info["w"] > 50:
                                print(f"    [{sel}][{i}]: tag={info['tag']} cls='{info['cls'][:50]}' w={info['w']} h={info['h']} text='{info['text'][:30]}'")
                    except Exception:
                        pass
        except Exception:
            pass

    # 打印 body 直接子元素
    print(f"\n  [BODY CHILDREN]")
    try:
        body = page.query_selector("body")
        children = body.query_selector_all(":scope > *")
        for i, el in enumerate(children):
            info = el.evaluate("""el => ({
                tag: el.tagName,
                cls: (el.className || '').substring(0,70),
                id: el.id || '',
                visible: el.offsetParent !== null,
                w: el.offsetWidth,
                h: el.offsetHeight,
            })""")
            if info["visible"]:
                print(f"    {i}: <{info['tag']}> cls='{info['cls'][:50]}' id='{info['id'][:20]}' {info['w']}x{info['h']}")
    except Exception as e:
        print(f"    (error: {e})")

    # 页面 URL 和标题
    print(f"\n  URL: {page.url}")
    print(f"  Title: {page.title()}")


def main():
    output_dir = Path("c:/Users/Administrator/WorkBuddy/20260512111619/geo-checkup/screenshots")
    output_dir.mkdir(exist_ok=True)

    all_results = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        for sid, name, url in SITES:
            print(f"\n{'='*60}")
            print(f"[{sid}] {name}")

            ctx = browser.new_context(
                viewport={"width": 1400, "height": 900},
                locale="zh-CN",
                extra_http_headers={
                    "Accept-Language": "zh-CN,zh;q=0.9",
                }
            )
            page = ctx.new_page()

            result = {"id": sid, "name": name, "url": url}

            try:
                page.goto(url, timeout=30000, wait_until="domcontentloaded")
                deep_inspect(page, sid)
                result["status"] = "ok"
            except Exception as e:
                result["status"] = "error"
                result["error"] = str(e)[:100]
                print(f"\n  ERROR: {e}")
            finally:
                ctx.close()

            all_results.append(result)

        browser.close()

    report_path = "c:/Users/Administrator/WorkBuddy/20260512111619/geo-checkup/dom_inspection_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)
    print(f"\n\nDone.")


if __name__ == "__main__":
    main()
