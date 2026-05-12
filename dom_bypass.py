"""
DOM Bypass Login Inspector — 尝试点击"立即体验"按钮绕过登录
"""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

def inspect_bypass(browser, sid, name, url):
    print(f"\n{'='*60}")
    print(f"[{sid}] {name}: {url}")

    ctx = browser.new_context(
        viewport={"width": 1400, "height": 900},
        locale="zh-CN",
    )
    page = ctx.new_page()

    try:
        page.goto(url, timeout=30000, wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        page.screenshot(path=f"screenshots/{sid}_before.png")

        # 尝试点击"立即体验"按钮
        try:
            exp_btn = page.locator("button", has_text="立即体验").first
            if exp_btn.is_visible(timeout=3000):
                print(f"  [FOUND] '立即体验' button, clicking...")
                exp_btn.click()
                page.wait_for_timeout(3000)
                page.screenshot(path=f"screenshots/{sid}_after_exp.png")
                print(f"  [OK] after click screenshot saved")
        except Exception as e:
            print(f"  [NO EXP BUTTON or ERROR] {e}")

        # 尝试点击"开始对话"按钮
        try:
            chat_btn = page.locator("button", has_text="开始对话").first
            if chat_btn.is_visible(timeout=3000):
                print(f"  [FOUND] '开始对话' button, clicking...")
                chat_btn.click()
                page.wait_for_timeout(3000)
                page.screenshot(path=f"screenshots/{sid}_after_chat.png")
                print(f"  [OK] after click screenshot saved")
        except Exception as e:
            print(f"  [NO CHAT BUTTON or ERROR] {e}")

        page.wait_for_timeout(2000)

        # 分析 DOM 状态
        print(f"\n  [STATE AFTER CLICKS]")
        print(f"  Title: {page.title()}")
        print(f"  URL: {page.url}")

        # 找输入框
        for sel in [
            "[contenteditable='true']",
            "[role='textbox']",
            "textarea",
        ]:
            try:
                loc = page.locator(sel)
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
                                        placeholder: (el.placeholder || '').slice(0,60),
                                        cls: (el.className || '').slice(0,100),
                                        id: el.id || '',
                                        w: el.offsetWidth,
                                        h: el.offsetHeight,
                                        minH: style.minHeight,
                                        bg: style.backgroundColor,
                                        fs: style.fontSize,
                                        fontFamily: style.fontFamily.slice(0,30),
                                        border: style.borderTopWidth,
                                        borderRadius: style.borderRadius,
                                        padding: style.padding,
                                    }
                                }""")
                                if info["w"] > 50:
                                    print(f"    INPUT <{info['tag']}> ph='{info['placeholder']}' cls='{info['cls'][:80]}' w={info['w']} h={info['h']} bg={info['bg']} pad={info['padding']} fs={info['fs']}")
                        except Exception:
                            pass
            except Exception:
                pass

        # 找消息容器
        for sel in [
            "[class*='chatViewer']",
            "[class*='chat']",
            "[class*='message']",
            "[class*='response']",
            "[class*='result']",
            "[class*='content']",
            "[class*='viewer']",
            "[class*='conversation']",
            "[data-testid*='message']",
        ]:
            try:
                loc = page.locator(sel)
                n = loc.count()
                if n > 0:
                    for i in range(min(n, 3)):
                        try:
                            el = loc.nth(i)
                            if el.is_visible(timeout=1000):
                                info = el.evaluate("""el => ({
                                    tag: el.tagName,
                                    cls: (el.className || '').slice(0,100),
                                    w: el.offsetWidth,
                                    h: el.offsetHeight,
                                    text: (el.textContent || '').trim().slice(0,60),
                                    overflow: window.getComputedStyle(el).overflow,
                                })""")
                                if info["w"] > 100:
                                    print(f"    CONTAINER <{info['tag']}> cls='{info['cls'][:70]}' {info['w']}x{info['h']} text='{info['text'][:40]}'")
                        except Exception:
                            pass
            except Exception:
                pass

        # 找发送按钮
        for sel in [
            "button[type='submit']",
            "[class*='send']",
            "[aria-label*='send']",
            "[aria-label*='发送']",
            "[data-testid*='send']",
        ]:
            try:
                loc = page.locator(sel)
                n = loc.count()
                if n > 0:
                    for i in range(min(n, 3)):
                        try:
                            el = loc.nth(i)
                            if el.is_visible(timeout=1000):
                                info = el.evaluate("""el => ({
                                    text: (el.textContent || '').trim().slice(0,20),
                                    cls: (el.className || '').slice(0,60),
                                    ariaLabel: el.getAttribute('aria-label') || '',
                                    type: el.type || '',
                                    w: el.offsetWidth,
                                    h: el.offsetHeight,
                                })""")
                                if info["w"] > 10:
                                    print(f"    SEND BTN: text='{info['text']}' cls='{info['cls'][:50]}' aria='{info['ariaLabel'][:20]}' type={info['type']}")
                        except Exception:
                            pass
            except Exception:
                pass

        # 截图
        page.screenshot(path=f"screenshots/{sid}_final.png")

    except Exception as e:
        print(f"  ERROR: {e}")
    finally:
        ctx.close()


def main():
    output_dir = Path("c:/Users/Administrator/WorkBuddy/20260512111619/geo-checkup/screenshots")
    output_dir.mkdir(exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # yiyan - 点击"立即体验"尝试绕过登录
        inspect_bypass(browser, "yiyan", "文心一言", "https://yiyan.baidu.com")

        # qianwen - 点击"立即体验"尝试绕过登录
        inspect_bypass(browser, "qianwen", "千问", "https://www.qianwen.com/?ch=tongyi_redirect")

        # xinghuo - 点击"开始对话"尝试
        inspect_bypass(browser, "xinghuo", "讯飞星火", "https://xinghuo.xfyun.cn/ai")

        # quark - 尝试直接访问 AI 助手页面
        inspect_bypass(browser, "quark", "夸克", "https://quark.cn")

        # 尝试 nami - 正确的 URL
        inspect_bypass(browser, "nami", "纳米AI", "https://platform.sensetime.com")

        browser.close()

    print("\nDone.")


if __name__ == "__main__":
    main()
