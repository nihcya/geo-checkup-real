"""元宝 (腾讯) 搜索引擎适配器

页面结构:
- URL: https://yuanbao.tencent.com/chat
- 需登录才能使用
- 本适配器检测登录状态并降级
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from loguru import logger

from geo_checkup.engines.base import BaseSearchEngine

if TYPE_CHECKING:
    import playwright.async_api as pw


class YuanbaoEngine(BaseSearchEngine):
    """腾讯元宝搜索引擎适配器

    当前版本：检测登录页面，标记为 requires_login。
    后续可扩展登录流程。
    """

    name = "元宝"
    url = "https://yuanbao.tencent.com/chat"

    # 登录页面标识
    LOGIN_SELECTOR = "button:has-text('登录')"

    async def _type_query(self, page: "pw.Page", keyword: str) -> None:
        """检测登录并输入"""
        # 检查是否在登录页
        login_btn = await page.query_selector(self.LOGIN_SELECTOR)
        if login_btn:
            # 尝试点击"登录"按钮旁边有没有直接进入聊天的入口
            # 有些页面有"随便看看"之类的不登录入口
            try:
                chat_link = await page.query_selector(
                    "a[href*='chat']:not([href*='login']), "
                    "[class*='chat']"
                )
                if not chat_link:
                    raise PermissionError(
                        "元宝 requires login. "
                        "Please log in via browser and save cookies."
                    )
            except PermissionError:
                raise

        # 已登录：查找聊天输入
        try:
            textarea = page.locator(
                "textarea, input[type='text'], "
                "div[contenteditable='true']"
            )
            if await textarea.count() > 0:
                await textarea.first.click()
                await textarea.first.fill(keyword)
                await textarea.first.press("Enter")
                logger.debug("[元宝] 已发送: {}", keyword)
                return
        except Exception:
            pass

        raise RuntimeError("元宝 chat input not found.")

    async def _wait_for_response(self, page: "pw.Page") -> None:
        """等待元宝响应"""
        import asyncio

        login_btn = await page.query_selector(self.LOGIN_SELECTOR)
        if login_btn:
            raise PermissionError("元宝 requires login.")

        # 等待停止生成
        max_wait = 60
        waited = 0
        while waited < max_wait:
            await asyncio.sleep(2)
            waited += 2

            try:
                stop = await page.query_selector(
                    "[class*='generating'], [class*='loading']"
                )
                if not stop:
                    return
            except Exception:
                return

    async def _extract_result(self, page: "pw.Page") -> str:
        """提取元宝回答"""
        import asyncio
        from bs4 import BeautifulSoup

        try:
            msgs = await page.query_selector_all(
                "div[class*='message']:not([class*='user']), "
                "div[class*='answer'], "
                "div[class*='bubble']"
            )
            if msgs:
                last = msgs[-1]
                html = await last.inner_html()
                soup = BeautifulSoup(html, "html.parser")
                return soup.get_text(separator="\n", strip=True)[:8000]
        except Exception:
            pass

        try:
            body = await page.inner_text("body")
            lines = [l.strip() for l in body.split("\n") if len(l.strip()) > 15]
            return "\n".join(lines)[:8000]
        except Exception:
            pass

        return ""
