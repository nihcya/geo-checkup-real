"""
DOM Retry Inspector — 探测修正 URL 后的引擎 DOM
"""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

# 修正后的 URL
SITES = [
    ("baidu_ai", "百度AI搜索", "https://www.baidu.com/s?wd=%E5%8F%AF%E5%8F%AF%E4%B9%90%E4%B9%90&ai=1"),
    ("qianwen", "千问大模型", "https://tongyi.com"),
    ("nami", "纳米AI", "https://nami.sensetime.com/chat"),
    ("quark", "夸克AI", "https://www.quark.cn"),
    ("yiyan", "文心一言", "https://yiyan.baidu.com"),
    ("xinghuo", "讯飞星火", "https://xinghuo.xfyun.cn/ai"),
    ("douyin", "抖音搜索", "https://www.douyin.com/search/%E5%8F%AF%E5%8F%AF%E4%B9%90%E4%B9%90"),
]

def main():
    output_dir = Path("c:/Users/Administrator/WorkBuddy/20260512111619/geo-checkup/screenshots")
    output_dir.mkdir(exist_ok=True)

    all_results = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        for sid, name, url in SITES:
            print(f"\n{'='*60}")
            print(f"[{sid}] {name}: {url}")

            ctx = browser.new_context(viewport={"width": 1400, "height": 900}, locale="zh-CN")
            page = ctx.new_page()
            result = {
                "id": sid,
                "name": name,
                "url": url,
                "input_fields": [],
                "buttons": [],
                "body_text_sample": "",
                "page_title": "",
                "notes": "",
            }

            try:
                page.goto(url, timeout=25000, wait_until="domcontentloaded")
                page.wait_for_timeout(3000)

                result["page_title"] = page.title()

                # 保存截图
                ss_path = f"screenshots/{sid}_retry.png"
                page.screenshot(path=ss_path)
                print(f"  [OK] title='{result['page_title'][:60]}'")

                # 检测登录
                login_found = False
                for sel in ["text=登录", "[class*='login']", "[class*='Login']", "[class*='signin']"]:
                    try:
                        if page.locator(sel).first.is_visible(timeout=1000):
                            print(f"  [LOGIN] detected by: {sel}")
                            login_found = True
                            break
                    except Exception:
                        pass

                if not login_found:
                    print(f"  [NO LOGIN]")

                    # 获取输入元素
                    print(f"\n  INPUT elements:")
                    for el in page.query_selector_all("textarea, input[type=text], input[type=search], [contenteditable=true]"):
                        info = el.evaluate("""el => ({
                            tag: el.tagName,
                            placeholder: el.placeholder,
                            cls: (el.className || '').substring(0,80),
                            id: el.id,
                            visible: el.offsetParent !== null,
                            w: el.offsetWidth,
                            h: el.offsetHeight,
                            ariaLabel: el.getAttribute('aria-label') || ''
                        })""")
                        if info["visible"] and info["w"] > 50:
                            result["input_fields"].append(info)
                            print(f"    <{info['tag']}> ph='{info['placeholder'][:40]}' cls='{info['cls'][:60]}' id='{info['id'][:30]}' aria='{info['ariaLabel'][:20]}' {info['w']}x{info['h']}")

                    # 获取按钮
                    print(f"\n  BUTTON elements:")
                    for el in page.query_selector_all("button"):
                        info = el.evaluate("""el => ({
                            text: el.textContent.trim().substring(0,30),
                            cls: (el.className || '').substring(0,60),
                            ariaLabel: el.getAttribute('aria-label') || '',
                            visible: el.offsetParent !== null
                        })""")
                        if info["visible"] and info["text"]:
                            result["buttons"].append(info)
                            print(f"    BTN: '{info['text']}' cls='{info['cls'][:50]}' aria='{info['ariaLabel'][:20]}'")

                    # 获取主要容器 class
                    print(f"\n  Main containers:")
                    body = page.query_selector("body")
                    if body:
                        top_divs = body.query_selector_all(":scope > *")
                        for el in top_divs[:10]:
                            info = el.evaluate("""el => ({
                                tag: el.tagName,
                                cls: (el.className || '').substring(0,60),
                                id: el.id,
                                visible: el.offsetParent !== null
                            })""")
                            if info["visible"]:
                                print(f"    <{info['tag']}> cls='{info['cls'][:50]}' id='{info['id']}'")

            except Exception as e:
                result["notes"] = str(e)[:150]
                print(f"  [ERROR] {e}")

            all_results.append(result)
            ctx.close()

        browser.close()

    report_path = "c:/Users/Administrator/WorkBuddy/20260512111619/geo-checkup/dom_inspection_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)
    print(f"\nDone. Report: {report_path}")


if __name__ == "__main__":
    main()
