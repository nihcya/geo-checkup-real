"""
DOM Final Inspector v2 — 深入探测特定引擎的 DOM 选择器
重点：yiyan contenteditable、qianwen、xinghuo SparkDesk
"""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

def analyze_page(page, sid, name, url, extra_wait=0):
    print(f"\n{'='*60}")
    print(f"[{sid}] {name}: {url}")

    ctx = browser.new_context(viewport={"width": 1400, "height": 900}, locale="zh-CN")
    ctx_page = ctx.new_page()

    try:
        ctx_page.goto(url, timeout=30000, wait_until="domcontentloaded")
        ctx_page.wait_for_timeout(3000 + extra_wait)
        ctx_page.screenshot(path=f"screenshots/{sid}_v2.png")

        title = ctx_page.title()
        print(f"  Title: {title}")

        # === 分析所有输入元素 ===
        print(f"\n  [INPUT ELEMENTS]")
        for sel in [
            "textarea",
            "[contenteditable]",
            "[contenteditable='true']",
            "[role='textbox']",
            "[role='searchbox']",
            "input[type='text']",
            "input[type='search']",
            "input:not([type])",
        ]:
            try:
                loc = ctx_page.locator(sel)
                n = loc.count()
                if n > 0:
                    for i in range(min(n, 5)):
                        try:
                            el = loc.nth(i)
                            if el.is_visible(timeout=1000):
                                info = el.evaluate("""el => {
                                    const style = window.getComputedStyle(el);
                                    return {
                                        tag: el.tagName,
                                        placeholder: (el.placeholder || '').slice(0,60),
                                        cls: (el.className || '').slice(0,120),
                                        id: el.id || '',
                                        ariaLabel: el.getAttribute('aria-label') || '',
                                        role: el.getAttribute('role') || '',
                                        contenteditable: el.contentEditable,
                                        w: el.offsetWidth,
                                        h: el.offsetHeight,
                                        minH: style.minHeight,
                                        padding: style.padding,
                                        fontSize: style.fontSize,
                                        fontFamily: style.fontFamily.slice(0, 40),
                                    }
                                }""")
                                print(f"    [{sel}][{i}]: ph='{info['placeholder']}' cls='{info['cls'][:80]}' id='{info['id'][:20]}' w={info['w']} h={info['h']} minH={info['minH']} pad={info['padding']} fs={info['fontSize']} role={info['role']}")
                        except Exception:
                            pass
            except Exception as e:
                print(f"    [{sel}] error: {e}")

        # === 分析按钮 ===
        print(f"\n  [BUTTONS]")
        try:
            for el in ctx_page.query_selector_all("button"):
                info = el.evaluate("""el => {
                    const style = window.getComputedStyle(el);
                    return {
                        text: (el.textContent || '').trim().slice(0,40),
                        cls: (el.className || '').slice(0,80),
                        id: el.id || '',
                        ariaLabel: el.getAttribute('aria-label') || '',
                        type: el.type || '',
                        w: el.offsetWidth,
                        h: el.offsetHeight,
                        visible: el.offsetParent !== null,
                        display: style.display,
                        bg: style.backgroundColor.slice(0, 20),
                    }
                }""")
                if info["visible"] and info["display"] not in ("none",) and info["text"]:
                    print(f"    BTN: '{info['text']}' cls='{info['cls'][:60]}' aria='{info['ariaLabel'][:20]}' type={info['type']} w={info['w']} h={info['h']}")
        except Exception as e:
            print(f"    error: {e}")

        # === 分析聊天消息区域 ===
        print(f"\n  [CHAT/RESPONSE CONTAINERS]")
        for sel in [
            "[class*='chat']",
            "[class*='message']",
            "[class*='response']",
            "[class*='bubble']",
            "[class*='answer']",
            "[class*='result']",
            "[class*='content']",
            "[class*='render']",
            "[class*='conversation']",
            "[class*='viewer']",
            "[role='article']",
            "[data-testid]",
        ]:
            try:
                loc = ctx_page.locator(sel)
                n = loc.count()
                if n > 0:
                    for i in range(min(n, 3)):
                        try:
                            el = loc.nth(i)
                            if el.is_visible(timeout=1000):
                                info = el.evaluate("""el => {
                                    const style = window.getComputedStyle(el);
                                    return {
                                        tag: el.tagName,
                                        cls: (el.className || '').slice(0,100),
                                        id: el.id || '',
                                        w: el.offsetWidth,
                                        h: el.offsetHeight,
                                        text: (el.textContent || '').trim().slice(0,60),
                                        overflow: style.overflow,
                                        display: style.display,
                                        maxH: style.maxHeight,
                                    }
                                }""")
                                if info["w"] > 100 and info["display"] not in ("none",):
                                    print(f"    [{sel}][{i}]: cls='{info['cls'][:70]}' w={info['w']} h={info['h']} overflow={info['overflow']} text='{info['text'][:40]}'")
                        except Exception:
                            pass
            except Exception:
                pass

        # === 分析页面整体布局 ===
        print(f"\n  [TOP LEVEL STRUCTURE]")
        try:
            root = ctx_page.query_selector("#root")
            if root:
                children = root.query_selector_all(":scope > *")
                for i, el in enumerate(children[:15]):
                    info = el.evaluate("""el => {
                        const style = window.getComputedStyle(el);
                        return {
                            tag: el.tagName,
                            cls: (el.className || '').slice(0,80),
                            id: el.id || '',
                            w: el.offsetWidth,
                            h: el.offsetHeight,
                            visible: el.offsetParent !== null,
                            display: style.display,
                        }
                    }""")
                    if info["visible"] and info["display"] not in ("none",):
                        print(f"    {i}: <{info['tag']}> cls='{info['cls'][:60]}' id='{info['id'][:20]}' {info['w']}x{info['h']} display={info['display']}")
        except Exception as e:
            print(f"    error: {e}")

        print(f"\n  URL: {ctx_page.url}")

    except Exception as e:
        print(f"  ERROR: {e}")
    finally:
        ctx.close()


def main():
    output_dir = Path("c:/Users/Administrator/WorkBuddy/20260512111619/geo-checkup/screenshots")
    output_dir.mkdir(exist_ok=True)

    with sync_playwright() as p:
        global browser
        browser = p.chromium.launch(headless=True)

        # 1. yiyan - contenteditable 深度分析
        analyze_page(None, "yiyan", "文心一言",
                     "https://yiyan.baidu.com", extra_wait=2000)

        # 2. qianwen - Tailwind contenteditable 深度分析
        analyze_page(None, "qianwen", "千问",
                     "https://www.qianwen.com/?ch=tongyi_redirect", extra_wait=3000)

        # 3. xinghuo - 独立 AI 助手入口
        analyze_page(None, "xinghuo", "讯飞星火",
                     "https://xinghuo.xfyun.cn/ai", extra_wait=2000)

        # 4. quark - 等待 SPA 渲染
        analyze_page(None, "quark", "夸克",
                     "https://quark.cn/l/10002", extra_wait=5000)

        browser.close()

    print("\nDone.")


if __name__ == "__main__":
    main()
