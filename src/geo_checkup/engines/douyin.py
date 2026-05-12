"""抖音AI（字节跳动）搜索引擎适配器 - Phase 2 Batch 2

URL: https://www.douyin.com/search/{keyword}

页面结构（2025-05-12 实测）：
- 抖音搜索页面对自动化请求显示"验证码中间页"（anti-bot captcha）
- captcha 页面 class='middle_page_loading'
- 正确的搜索 URL: https://www.douyin.com/search/{keyword}
- 备用方案：使用字节跳动其他产品（如 coze.cn）或头条搜索

重要提示：
- 抖音有严格的 anti-bot 保护，headless Playwright 大概率触发验证码
- captcha 页面 URL: www.douyin.com（显示 class='middle_page_loading'）
- 如遇验证码，建议用户手动访问并完成验证后重试

已探测选择器（captcha 问题无法绕过）：
- captcha: div.middle_page_loading
- search_input: "input[placeholder*='搜索']"
- video_card: "div[data-e2e='search-card']"
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from loguru import logger

from .base import BaseSearchEngine, SearchMode

if TYPE_CHECKING:
    from playwright.async_api import Page


class DouyinEngine(BaseSearchEngine):
    """抖音AI搜索（字节跳动）- 2025-05-12 实测版本

    注意：抖音对自动化请求有严格的 anti-bot 保护。
    headless 模式几乎必定触发验证码页面。
    建议配合 --no-headless 使用，或手动完成验证后重试。
    """

    id = "douyin"
    name = "抖音AI搜索"
    url = "https://www.douyin.com"

    # 搜索 URL 模板
    SEARCH_URL_TEMPLATE = "https://www.douyin.com/search/{keyword}"

    # 已实测 captcha 页面标志
    CAPTCHA_INDICATORS = [
        "div.middle_page_loading",
        "text=验证码",
        "text=安全验证",
        "[class*='captcha']",
        "[class*='verify']",
    ]

    # 视频卡片选择器（正常情况下）
    VIDEO_CARD_SELECTORS = [
        "div[data-e2e='search-card']",
        "div[class*='search-card']",
        "div[class*='video-card']",
        "div[data-e2e='search-item']",
        "div[class*='search-item']",
        ".feed-list .item",
        "#sensitive-container",
    ]

    # 搜索输入框
    SEARCH_INPUT_SELECTOR = "input[placeholder*='搜索']"

    @property
    def _base_url(self) -> str:
        return self.url

    def _build_url(self, keyword: str) -> str:
        return self.SEARCH_URL_TEMPLATE.format(keyword=keyword)

    def _build_prompt(self, keyword: str, company_name: str) -> str:
        return keyword

    def _build_search_prompt(self, keyword: str, company_name: str) -> str:
        return f"{keyword} {company_name}"

    async def _do_search(self, page: "Page", prompt: str, mode: SearchMode) -> str:
        """执行搜索"""
        search_url = self.SEARCH_URL_TEMPLATE.format(keyword=prompt)

        # 1. 检测当前是否已在验证码页
        await page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(3)

        # 2. 检测 captcha
        await self._check_captcha(page)

        # 3. 等待内容加载（SPA）
        await asyncio.sleep(2)

        # 4. 提取结果
        return await self._extract_response(page)

    async def _check_captcha(self, page: "Page") -> None:
        """检测并处理验证码"""
        for indicator in self.CAPTCHA_INDICATORS:
            try:
                if indicator.startswith("text="):
                    locator = page.get_by_text(indicator[5:])
                else:
                    locator = page.locator(indicator)

                if await locator.first.is_visible(timeout=2000):
                    logger.warning("[douyin] 检测到验证码页面（anti-bot）")
                    await page.screenshot(path="screenshots/douyin_captcha.png")
                    raise PermissionError(
                        "抖音触发了人机验证码，"
                        "请使用 --no-headless 模式或手动访问 douyin.com 完成验证"
                    )
            except PermissionError:
                raise
            except Exception:
                pass

    async def _extract_response(self, page: "Page") -> str:
        """提取搜索结果内容"""
        results = []

        for selector in self.VIDEO_CARD_SELECTORS:
            try:
                loc = page.locator(selector)
                count = loc.count()
                if count > 0:
                    for i in range(min(count, 10)):
                        el = loc.nth(i)
                        if await el.is_visible(timeout=2000):
                            text = await el.inner_text()
                            text = text.strip()
                            if len(text) > 20:
                                results.append(text[:500])
            except Exception:
                pass

            if results:
                break

        if results:
            combined = "\n".join(results)
            return self._clean_response_text(combined[:8000])

        # 兜底
        try:
            body = await page.inner_text("body")
            lines = [l.strip() for l in body.split("\n") if len(l.strip()) > 15]
            return "\n".join(lines[:20])
        except Exception:
            return ""
