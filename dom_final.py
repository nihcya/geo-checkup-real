"""
DOM Final Selector — 精确探测 qianwen、yiyan、xinghuo、quark 的选择器
"""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

def final_inspect(browser, sid, name, url, login_bypass=None):
    print(f"\n{'='*60}")
    print(f"[{sid}] {name}")

    ctx = browser.new_context(viewport={"width": 1400, "height": 900}, locale="zh-CN")
    page = ctx.new_page()

    try:
        page.goto(url, timeout=30000, wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        page.screenshot(path=f"screenshots/{sid}_sel.png")

        # 可选的登录绕过
        if login_bypass:
            try:
                page.locator(login_bypass).first.click()
                page.wait_for_timeout(3000)
                page.screenshot(path=f"screenshots/{sid}_after.png")
            except Exception as e:
                print(f"  [bypass failed] {e}")

        print(f"  URL: {page.url}")
        print(f"  Title: {page.title()}")

        # === 精确输入框分析 ===
        print(f"\n  [INPUT ANALYSIS]")
        for el in page.query_selector_all("[contenteditable='true'], textarea, [role='textbox'], input[type='text'], input[type='search']"):
            info = el.evaluate("""el => {
                const style = window.getComputedStyle(el);
                const rect = el.getBoundingClientRect();
                return {
                    tag: el.tagName,
                    cls: (el.className || '').slice(0,150),
                    id: el.id || '',
                    placeholder: (el.placeholder || '').slice(0,80),
                    role: el.getAttribute('role') || '',
                    contenteditable: el.contentEditable,
                    w: el.offsetWidth,
                    h: el.offsetHeight,
                    bg: style.backgroundColor,
                    color: style.color,
                    border: style.border,
                    borderRadius: style.borderRadius,
                    padding: style.padding,
                    fontSize: style.fontSize,
                    fontFamily: style.fontFamily.slice(0,30),
                    display: style.display,
                    visibility: style.visibility,
                    cursor: style.cursor,
                    minH: style.minHeight,
                    maxH: style.maxHeight,
                    overflow: style.overflow,
                    pos: style.position,
                    top: rect.top,
                    left: rect.left,
                    ariaLabel: el.getAttribute('aria-label') || '',
                    ariaPlaceholder: el.getAttribute('aria-placeholder') || '',
                    dataTest: el.getAttribute('data-testid') || '',
                    name: el.getAttribute('name') || '',
                }
            }""")
            if info["display"] not in ("none", "contents") and info["visibility"] == "visible" and info["w"] > 40:
                print(f"    <{info['tag']}> role={info['role']} contenteditable={info['contenteditable']}")
                print(f"      cls: {info['cls'][:120]}")
                print(f"      bg={info['bg']} color={info['color']} border={info['border']}")
                print(f"      size={info['w']}x{info['h']} pos=({info['left']:.0f},{info['top']:.0f})")
                print(f"      pad={info['padding']} fs={info['fontSize']} cursor={info['cursor']}")
                print(f"      aria={info['ariaLabel']} placeholder='{info['placeholder'][:40]}'")

        # === 精确按钮分析 ===
        print(f"\n  [BUTTON ANALYSIS]")
        for el in page.query_selector_all("button"):
            info = el.evaluate("""el => {
                const style = window.getComputedStyle(el);
                const rect = el.getBoundingClientRect();
                return {
                    text: (el.textContent || '').trim().slice(0,40),
                    cls: (el.className || '').slice(0,100),
                    ariaLabel: el.getAttribute('aria-label') || '',
                    type: el.type || '',
                    w: el.offsetWidth,
                    h: el.offsetHeight,
                    pos: `(${rect.left.toFixed(0)},${rect.top.toFixed(0)})`,
                    display: style.display,
                    bg: style.backgroundColor,
                    color: style.color,
                    cursor: style.cursor,
                }
            }""")
            if info["display"] not in ("none",) and info["w"] > 5 and info["h"] > 5:
                print(f"    BTN '{info['text']}' cls='{info['cls'][:80]}' type={info['type']}")
                print(f"      pos={info['pos']} {info['w']}x{info['h']} bg={info['bg'][:20]} cursor={info['cursor']}")
                print(f"      aria='{info['ariaLabel'][:30]}'")

        # === 聊天容器分析 ===
        print(f"\n  [CHAT CONTAINER ANALYSIS]")
        for el in page.query_selector_all("[class*='viewer'], [class*='chatBody'], [class*='messageList'], [class*='conversation']"):
            info = el.evaluate("""el => {
                const style = window.getComputedStyle(el);
                const rect = el.getBoundingClientRect();
                return {
                    tag: el.tagName,
                    cls: (el.className || '').slice(0,120),
                    w: el.offsetWidth,
                    h: el.offsetHeight,
                    pos: `(${rect.left.toFixed(0)},${rect.top.toFixed(0)})`,
                    text: (el.textContent || '').trim().slice(0,80),
                    overflow: style.overflow,
                    overflowY: style.overflowY,
                    bg: style.backgroundColor,
                }
            }""")
            if info["w"] > 100 and info["h"] > 50:
                print(f"    <{info['tag']}> cls='{info['cls'][:80]}' {info['w']}x{info['h']} pos={info['pos']}")
                print(f"      bg={info['bg'][:20]} overflow={info['overflow']}/{info['overflowY']}")
                print(f"      text='{info['text'][:60]}'")

        # === 分析输入框相邻按钮（发送按钮）===
        print(f"\n  [SEND BUTTON ANALYSIS]")
        for el in page.query_selector_all("[class*='send'], [aria-label*='发送'], [class*='submit']"):
            try:
                info = el.evaluate("""el => {
                    const style = window.getComputedStyle(el);
                    const rect = el.getBoundingClientRect();
                    return {
                        tag: el.tagName,
                        text: (el.textContent || '').trim().slice(0,20),
                        cls: (el.className || '').slice(0,100),
                        ariaLabel: el.getAttribute('aria-label') || '',
                        type: el.type || '',
                        w: el.offsetWidth,
                        h: el.offsetHeight,
                        pos: `(${rect.left.toFixed(0)},${rect.top.toFixed(0)})`,
                        display: style.display,
                        cursor: style.cursor,
                    }
                }""")
                if info["display"] not in ("none",) and info["w"] > 5:
                    print(f"    <{info['tag']}> '{info['text']}' cls='{info['cls'][:80]}'")
                    print(f"      pos={info['pos']} {info['w']}x{info['h']} type={info['type']} cursor={info['cursor']}")
                    print(f"      aria='{info['ariaLabel'][:30]}'")
            except Exception:
                pass

        page.screenshot(path=f"screenshots/{sid}_complete.png")

    except Exception as e:
        print(f"  ERROR: {e}")
    finally:
        ctx.close()


def main():
    output_dir = Path("c:/Users/Administrator/WorkBuddy/20260512111619/geo-checkup/screenshots')
    output_dir.mkdir(exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # qianwen - 最清晰的 AI 助手，无需登录
        final_inspect(browser, "qianwen", "千问",
                     "https://www.qianwen.com/?ch=tongyi_redirect")

        # yiyan - 需要登录，点击输入框尝试触发登录
        final_inspect(browser, "yiyan", "文心一言",
                     "https://yiyan.baidu.com",
                     login_bypass="[class*='tang-close'], [aria-label*='关闭']")

        # xinghuo - 找 AI 助手入口
        final_inspect(browser, "xinghuo", "讯飞星火",
                     "https://xinghuo.xfyun.cn/ai")

        # quark - 找 AI 助手入口
        final_inspect(browser, "quark", "夸克",
                     "https://www.quark.cn/")

        browser.close()

    print("\nDone.")


if __name__ == "__main__":
    main()
