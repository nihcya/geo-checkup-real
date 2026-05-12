"""DeepSeek 搜索引擎适配器

DeepSeek 需要登录才能使用聊天功能。
本适配器支持两种模式：
1. 未登录：检测到登录页面，返回 requires_login 错误
2. 已登录（cookie/token）：直接使用聊天界面

页面结构（已登录）:
- URL: https://chat.deepseek.com
- 输入: 需在已登录状态下探测选择器
- 发送: Enter 键
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from loguru import logger

from geo_checkup.engines.base import BaseSearchEngine

if TYPE_CHECKING:
    import playwright.async_api as pw


class DeepSeekEngine(BaseSearchEngine):
    """DeepSeek 搜索引擎适配器

    当前状态：检测到登录页面则标记为 requires_login。
    后续可扩展登录流程。
    """

    name = "DeepSeek"
    url = "https://chat.deepseek.com"

    # 登录检测选择器
    LOGIN_SELECTOR = "input[placeholder*='手机号'], input[placeholder*='验证码']"
    # 聊天输入框（已登录，需探测）
    CHAT_INPUT_SELECTOR = (
        "textarea[placeholder*='输入'], "
        "div[contenteditable='true'][role='textbox']"
    )

    async def _type_query(self, page: "pw.Page", keyword: str) -> None:
        """检测登录状态并输入查询"""
        # 检查是否在登录页面
        login_input = await page.query_selector(self.LOGIN_SELECTOR)
        if login_input:
            raise PermissionError(
                "DeepSeek requires login. "
                "Please log in via browser and save cookies, "
                "or implement auto-login flow."
            )

        # 已登录：查找聊天输入框
        textarea = page.locator("textarea[placeholder*='输入']")
        if await textarea.count() > 0:
            await textarea.click()
            await textarea.fill(keyword)
            await textarea.press("Enter")
            logger.debug("[DeepSeek] 已发送: {}", keyword)
            return

        # 尝试 contenteditable
        editor = page.locator("div[contenteditable='true'][role='textbox']")
        if await editor.count() > 0:
            await editor.click()
            await editor.fill(keyword)
            await editor.press("Enter")
            logger.debug("[DeepSeek] 已发送(editor): {}", keyword)
            return

        raise RuntimeError(
            "DeepSeek chat input not found. "
            "URL may have changed or requires login."
        )

    async def _wait_for_response(self, page: "pw.Page") -> None:
        """等待 DeepSeek 响应完成（已登录模式）"""
        # 检测登录页面
        login_input = await page.query_selector(self.LOGIN_SELECTOR)
        if login_input:
            raise PermissionError("DeepSeek requires login.")

        # 等待停止生成信号
        max_wait = 60
        import asyncio
        waited = 0
        while waited < max_wait:
            await asyncio.sleep(2)
            waited += 2

            try:
                # 查找停止按钮或生成状态
                stop_btn = await page.query_selector(
                    "button[aria-label*='stop'], "
                    "button[class*='stop'], "
                    "[class*='generating'], [class*='streaming']"
                )
                if not stop_btn:
                    # 没有生成中，说明已完成
                    return
            except Exception:
                pass

        logger.warning("[DeepSeek] 等待响应超时")

    async def _extract_result(self, page: "pw.Page") -> str:
        """提取 DeepSeek 的回答（已登录模式）"""
        import asyncio
        from bs4 import BeautifulSoup

        try:
            # 取最后一条 assistant 消息
            messages = await page.query_selector_all(
                "div[class*='message'][class*='assistant'], "
                "div[class*='answer'], "
                "article"
            )
            if messages:
                last = messages[-1]
                html = await last.inner_html()
                soup = BeautifulSoup(html, "html.parser")
                return soup.get_text(separator="\n", strip=True)[:8000]
        except Exception as e:
            logger.debug("[DeepSeek] 提取失败: {}", e)

        # Fallback
        try:
            body = await page.inner_text("body")
            lines = [l.strip() for l in body.split("\n") if len(l.strip()) > 15]
            return "\n".join(lines)[:8000]
        except Exception:
            pass

        return ""
