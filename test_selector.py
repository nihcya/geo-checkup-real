"""
Selector Test — 测试 qianwen 输入和发送功能
"""
import asyncio
import sys
from pathlib import Path
from playwright.async_api import async_playwright

async def test_qianwen():
    with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        ctx = await browser.new_context(
            viewport={"width": 1400, "height": 900},
            locale="zh-CN",
        )
        page = await ctx.new_page()
        
        print("Opening qianwen...")
        await page.goto("https://www.qianwen.com/?ch=tongyi_redirect", timeout=30000)
        await page.wait_for_timeout(3000)
        await page.screenshot(path="screenshots/test_qianwen_1.png")
        
        title = page.url
        print(f"URL: {title}")
        
        # 找到输入框
        print("\nLooking for input...")
        
        # 方法1: contenteditable
        try:
            el = page.locator("[contenteditable='true'][role='textbox']").first
            if await el.is_visible(timeout=3000):
                print(f"FOUND contenteditable[role='textbox']!")
                await el.click()
                await el.fill("可口可乐公司的主营业务是什么？")
                await page.wait_for_timeout(500)
                await page.screenshot(path="screenshots/test_qianwen_2.png")
                print("Text filled. Looking for send button...")
                
                # 找发送按钮
                try:
                    send_btn = page.locator("[aria-label='发送消息']").first
                    if await send_btn.is_visible(timeout=3000):
                        print("FOUND send button [aria-label='发送消息']!")
                        await send_btn.click()
                        print("Clicked send. Waiting for response...")
                        await page.wait_for_timeout(5000)
                        await page.screenshot(path="screenshots/test_qianwen_3.png")
                        
                        # 获取页面文本
                        body_text = await page.evaluate("document.body.innerText")
                        print(f"\nPage text (first 500 chars):\n{body_text[:500]}")
                    else:
                        print("Send button NOT visible")
                except Exception as e:
                    print(f"Send button error: {e}")
                    
        except Exception as e:
            print(f"Input error: {e}")
        
        # 备用：找 textarea
        try:
            el = page.locator("textarea").first
            if await el.is_visible(timeout=3000):
                print(f"Found textarea: {await el.get_attribute('placeholder')}")
        except:
            pass
            
        await ctx.close()
        await browser.close()
        print("\nDone.")
        return

if __name__ == "__main__":
    asyncio.run(test_qianwen())
