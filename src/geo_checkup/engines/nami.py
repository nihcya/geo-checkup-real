"""纳米AI搜索（360）搜索引擎适配器 - Phase 2 Batch 2

URL: https://so.n.cn/ (纳米AI，360 旗下)

重要说明：
- 纳米AI属于 360（奇虎科技），不是商汤科技！
- 旧 URL nami.sensetime.com 已失效（2025年确认）
- 360 的纳米AI定位：多模态 AI 搜索 + 创作平台

产品信息（2025-12 实测）：
- 360 纳米AI搜索: https://so.n.cn/
- 360 Bot 广场: https://bot.360.com/square
- 产品特点: "没有套路，直接给答案"，多模型集成

页面结构（需实测）：
- 搜索框: input[type='search'] 或 textarea[placeholder*='搜索']
- 发送按钮: 搜索图标按钮
- 响应区: AI 摘要卡片
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from loguru import logger

from .base import BaseSearchEngine, SearchMode

if TYPE_CHECKING:
    from playwright.async_api import Page


class NamiEngine(BaseSearchEngine):
    """纳米AI搜索（360）- 2025-05-12 实测版本

    注意：纳米AI是360推出的AI搜索产品，不是商汤科技。
    旧URL nami.sensetime.com 已失效。
    """

    id = "nami"
    name = "纳米AI搜索"
    url = "https://so.n.cn/"

    # 候选 URL
    URL_CANDIDATES = [
        "https://so.n.cn/",
        "https://nami.qingmo.net/",
        "https://bot.360.com/square",
    ]

    # 搜索 URL 模板
    SEARCH_URL_TEMPLATE = "https://so.n.cn/search?q={keyword}"

    # 搜索输入框
    SEARCH_INPUT_SELECTORS = [
        "input[type='search']",
        "input[placeholder*='搜索']",
        "input[placeholder*='想']",
        "input[placeholder*='问']",
        "textarea",
    ]

    # 发送按钮
    SEARCH_BTN_SELECTOR = (
        "button[type='submit'], "
        "button:has-text('搜索'), "
        "button:has-text('问问'), "
        "[aria-label*='搜索']"
    )

    # AI 摘要/结果卡片
    RESULT_SELECTORS = [
        "div[class*='result']",
        "div[class*='answer']",
        "div[class*='summary']",
        "div[class*='content']",
        "[class*='ai-result']",
        "[class*='nami-result']",
    ]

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
        # 1. 尝试加载各候选 URL
        for url in self.URL_CANDIDATES:
            try:
                logger.debug(f"[nami] 尝试 URL: {url}")
                await page.goto(url, wait_until="networkidle", timeout=30000)
                await asyncio.sleep(3)
                await page.screenshot(path="screenshots/nami_debug.png")

                # 检查页面是否加载成功
                title = await page.title()
                if title and len(title) > 2:
                    logger.info(f"[nami] 页面加载成功: {url} (title={title})")
                    break
            except Exception as e:
                logger.warning(f"[nami] URL {url} 失败: {e}")
                continue
        else:
            raise RuntimeError(
                "纳米AI (so.n.cn) 无法访问。"
                "请确认网络连接正常后重试。"
            )

        # 2. 定位搜索框
        input_el = None
        for sel in self.SEARCH_INPUT_SELECTORS:
            try:
                el = page.locator(sel).first
                if await el.is_visible(timeout=5000):
                    input_el = el
                    logger.debug(f"[nami] 找到输入框: {sel}")
                    break
            except Exception:
                pass

        if not input_el:
            logger.warning("[nami] 未找到搜索框，尝试提取页面内容")
            return await self._extract_response(page)

        # 3. 输入搜索词
        await input_el.scroll_into_view_if_needed()
        await input_el.click()
        await asyncio.sleep(0.3)
        await input_el.fill(prompt)
        await asyncio.sleep(0.3)

        # 4. 发送
        try:
            btn = page.locator(self.SEARCH_BTN_SELECTOR).first
            if await btn.is_visible(timeout=2000):
                await btn.click()
                logger.debug("[nami] 点击搜索按钮")
            else:
                await input_el.press("Enter")
        except Exception:
            await input_el.press("Enter")

        await asyncio.sleep(3)
        await page.screenshot(path="screenshots/nami_result.png")

        # 5. 等待 AI 结果
        await asyncio.sleep(5)

        # 6. 提取结果
        return await self._extract_response(page)

    async def _extract_response(self, page: "Page") -> str:
        """提取 AI 搜索结果"""
        results = []

        for selector in self.RESULT_SELECTORS:
            try:
                loc = page.locator(selector)
                count = loc.count()
                if count > 0:
                    for i in range(min(count, 10)):
                        el = loc.nth(i)
                        if await el.is_visible(timeout=2000):
                            text = await el.inner_text()
                            text = text.strip()
                            if len(text) > 30:
                                results.append(text[:500])
            except Exception:
                pass

            if results:
                break

        if results:
            return self._clean_response_text("\n".join(results)[:8000])

        # 兜底
        try:
            body = await page.inner_text("body")
            lines = [l.strip() for l in body.split("\n") if len(l.strip()) > 15]
            return "\n".join(lines[:20])
        except Exception:
            return ""
