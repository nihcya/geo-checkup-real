"""豆包 (Doubao) 搜索引擎适配器

页面结构:
- URL: https://www.doubao.com
- 输入: textarea[placeholder='发消息...'] class='semi-input-textarea'
- 发送: Enter 键
- 等待: 新增消息元素出现
"""

from __future__ import annotations

import asyncio
import re
from typing import TYPE_CHECKING

from bs4 import BeautifulSoup
from loguru import logger

from geo_checkup.engines.base import BaseSearchEngine
from geo_checkup.models import SearchResult

if TYPE_CHECKING:
    import playwright.async_api as pw


class DoubaoEngine(BaseSearchEngine):
    """豆包搜索引擎适配器"""

    name = "豆包"
    url = "https://www.doubao.com"

    # 选择器
    INPUT_SELECTOR = "textarea[placeholder='发消息...']"
    # 消息容器：发消息后会出现 <ul class="..."> 消息列表
    RESPONSE_SELECTOR = "ul[class*='message'], div[class*='message-list'], div[class*='conversation']"
    # 发送按钮（备用）：有些版本有明确发送按钮
    SEND_BTN_SELECTOR = "[class*='send']:not([disabled]), button[class*='primary']:not([disabled])"

    async def _type_query(self, page: "pw.Page", keyword: str) -> None:
        """在 textarea 中输入关键词并发送"""
        # 点击激活 textarea
        textarea = page.locator(self.INPUT_SELECTOR)
        await textarea.click()
        await asyncio.sleep(0.3)

        # 清空并输入
        await textarea.fill(keyword)
        await asyncio.sleep(0.2)

        # 按 Enter 发送
        await textarea.press("Enter")
        logger.debug("[豆包] 已发送: {}", keyword)

    async def _wait_for_response(self, page: "pw.Page") -> None:
        """等待 AI 响应完成

        策略：等待 textarea 的父容器内容发生变化，
        或等待新的消息元素出现。
        """
        # 记录发送前的消息数量
        try:
            old_count = await page.locator(
                "div[class*='message-item'], div[class*='bubble'], div[class*='chat-item']"
            ).count()
        except Exception:
            old_count = 0

        # 等待新消息出现（最多 45 秒）
        max_wait = 45
        interval = 1.0
        waited = 0

        while waited < max_wait:
            await asyncio.sleep(interval)
            waited += interval

            try:
                new_count = await page.locator(
                    "div[class*='message-item'], div[class*='bubble'], div[class*='chat-item']"
                ).count()

                # 有新消息出现
                if new_count > old_count:
                    # 再等一下确保响应完整
                    await asyncio.sleep(2)
                    logger.debug("[豆包] 检测到新消息: {} -> {}", old_count, new_count)
                    return

            except Exception:
                pass

        logger.warning("[豆包] 等待响应超时（{}秒）", max_wait)

    async def _extract_result(self, page: "pw.Page") -> str:
        """提取 AI 回答文本"""
        # 策略1：直接取页面正文
        try:
            # 取最新的消息气泡
            bubbles = page.locator(
                "div[class*='message-item'] div[class*='bubble'], "
                "div[class*='chat-item'] div[class*='content'], "
                "div[class*='bubble-content']"
            )
            count = await bubbles.count()
            if count > 0:
                # 取最后一条（最新回复）
                last = bubbles.nth(count - 1)
                html = await last.inner_html()
                text = self._strip_html(html)
                if text.strip():
                    return text[:8000]
        except Exception as e:
            logger.debug("[豆包] Bubble 提取失败: {}", e)

        # 策略2：取页面主内容区
        try:
            content = page.locator(
                "div[class*='message-list'], "
                "div[class*='conversation'] > div:last-child"
            )
            html = await content.inner_html()
            text = self._strip_html(html)
            if text.strip():
                return text[:8000]
        except Exception as e:
            logger.debug("[豆包] Content 提取失败: {}", e)

        # 策略3：取整个 body
        try:
            body = await page.inner_text("body")
            # 去除 UI 元素文本（导航、按钮等）
            lines = body.split("\n")
            # 过滤掉太短的行（可能是 UI 元素）
            lines = [l.strip() for l in lines if len(l.strip()) > 20]
            return "\n".join(lines)[:8000]
        except Exception:
            pass

        return ""

    # ------------------------------------------------------------------
    # 辅助方法
    # ------------------------------------------------------------------

    @staticmethod
    def _strip_html(html: str) -> str:
        """用 BeautifulSoup 去除 HTML 标签"""
        try:
            soup = BeautifulSoup(html, "html.parser")
            text = soup.get_text(separator="\n", strip=True)
            return text
        except Exception:
            # fallback: 正则去除
            text = re.sub(r"<[^>]+>", "", html)
            return text.strip()
