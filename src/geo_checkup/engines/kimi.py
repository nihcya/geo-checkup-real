"""Kimi (Moonshot) 搜索引擎适配器

页面结构:
- URL: https://kimi.moonshot.cn
- 输入: div.chat-input-editor (contenteditable, placeholder=' 尽管问...')
- 发送: Enter 键
- 等待: 新消息元素出现
"""

from __future__ import annotations

import asyncio
import re
from typing import TYPE_CHECKING

from bs4 import BeautifulSoup
from loguru import logger

from geo_checkup.engines.base import BaseSearchEngine

if TYPE_CHECKING:
    import playwright.async_api as pw


class KimiEngine(BaseSearchEngine):
    """Kimi (月之暗面) 搜索引擎适配器"""

    name = "Kimi"
    url = "https://kimi.moonshot.cn"

    # 选择器
    INPUT_SELECTOR = "div.chat-input-editor"
    # 消息项容器
    MESSAGE_ITEM_SELECTOR = "div[class*='message-item'], div[class*='chat-message'], div[class*='msg-item']"
    # 消息气泡内容
    BUBBLE_SELECTOR = (
        "div[class*='message-item'] p, "
        "div[class*='chat-message'] p, "
        "div[class*='msg-content']"
    )

    async def _type_query(self, page: "pw.Page", keyword: str) -> None:
        """在 contenteditable div 中输入关键词并发送"""
        editor = page.locator(self.INPUT_SELECTOR)
        await editor.click()
        await asyncio.sleep(0.3)

        # 清空现有内容
        await editor.fill("")
        await asyncio.sleep(0.2)

        # 输入关键词
        await editor.fill(keyword)
        await asyncio.sleep(0.2)

        # 按 Enter 发送
        await editor.press("Enter")
        logger.debug("[Kimi] 已发送: {}", keyword)

    async def _wait_for_response(self, page: "pw.Page") -> None:
        """等待 Kimi 生成回答完毕"""
        # 记录发送前消息数量
        try:
            old_count = await page.locator(self.MESSAGE_ITEM_SELECTOR).count()
        except Exception:
            old_count = 0

        max_wait = 45
        waited = 0
        interval = 1.0

        while waited < max_wait:
            await asyncio.sleep(interval)
            waited += interval

            try:
                new_count = await page.locator(self.MESSAGE_ITEM_SELECTOR).count()
                if new_count > old_count:
                    # 新消息已出现，等待内容填充
                    await asyncio.sleep(3)
                    logger.debug("[Kimi] 检测到新消息: {} -> {}", old_count, new_count)
                    return

                # 额外检查：是否正在生成（可能有 loading 状态）
                loading = await page.query_selector(
                    "[class*='generating'], [class*='loading'], "
                    "[class*='streaming']"
                )
                if loading and waited > 5:
                    # 正在生成，继续等待
                    continue

            except Exception:
                pass

        logger.warning("[Kimi] 等待响应超时（{}秒）", max_wait)

    async def _extract_result(self, page: "pw.Page") -> str:
        """提取 Kimi 的回答文本"""
        # 策略1：消息项列表
        try:
            items = page.locator(self.MESSAGE_ITEM_SELECTOR)
            count = await items.count()
            if count > 0:
                # 取最后一条（Kimi 的回复）
                last = items.nth(count - 1)
                html = await last.inner_html()
                text = self._strip_html(html)
                if text.strip():
                    return text[:8000]
        except Exception as e:
            logger.debug("[Kimi] 消息项提取失败: {}", e)

        # 策略2：取对话区主体内容
        try:
            # 找对话容器
            container = page.locator(
                "div[class*='chat-container'], "
                "div[class*='conversation']"
            )
            if await container.count() > 0:
                html = await container.inner_html()
                text = self._strip_html(html)
                if len(text) > 50:
                    return text[:8000]
        except Exception:
            pass

        # 策略3：整个 body
        try:
            body = await page.inner_text("body")
            lines = [l.strip() for l in body.split("\n") if len(l.strip()) > 15]
            return "\n".join(lines)[:8000]
        except Exception:
            pass

        return ""

    @staticmethod
    def _strip_html(html: str) -> str:
        """去除 HTML 标签"""
        try:
            soup = BeautifulSoup(html, "html.parser")
            return soup.get_text(separator="\n", strip=True)
        except Exception:
            return re.sub(r"<[^>]+>", "", html).strip()
