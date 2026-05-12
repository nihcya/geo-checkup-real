import sys
import asyncio
from pathlib import Path
from playwright.sync_api import sync_playwright

def test_qianwen():
    print("Testing qianwen engine with Playwright...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 1400, "height": 900}, locale="zh-CN")
        page = ctx.new_page()

        print("Opening qianwen...")
        page.goto("https://www.qianwen.com/?ch=tongyi_redirect", timeout=30000)
        page.wait_for_timeout(3000)
        page.screenshot(path="screenshots/verify_qianwen_1.png")
        print(f"URL: {page.url}")
        print(f"Title: {page.title()}")

        # Step 1: Find input
        print("\nLooking for contenteditable input...")
        el = page.locator("[contenteditable='true'][role='textbox']").first
        if el.is_visible(timeout=5000):
            print("FOUND: [contenteditable='true'][role='textbox']")
            el.click()
            el.fill("可口可乐公司的主营业务是什么？")
            page.wait_for_timeout(500)
            page.screenshot(path="screenshots/verify_qianwen_2.png")
            print("Text filled.")

            # Step 2: Find send button
            print("\nLooking for send button...")
            try:
                send_btn = page.locator("[aria-label='发送消息']").first
                if send_btn.is_visible(timeout=3000):
                    print("FOUND: [aria-label='发送消息']")
                    send_btn.click()
                    print("Clicked send. Waiting 10s for response...")
                    page.wait_for_timeout(10000)
                    page.screenshot(path="screenshots/verify_qianwen_3.png")

                    body_text = page.evaluate("document.body.innerText")
                    print(f"\nRESPONSE (first 600 chars):\n{body_text[:600]}")
                else:
                    print("Send button NOT visible")
            except Exception as e:
                print(f"Send button error: {e}")

        else:
            print("INPUT NOT FOUND")

        ctx.close()
        browser.close()
        print("\nDone.")

if __name__ == "__main__":
    test_qianwen()
