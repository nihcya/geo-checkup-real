"""百度AI搜索（文心一言集成）搜索引擎适配器 - Phase 2 Batch 2

URL: https://www.baidu.com/s?wd={keyword}&ai=1

页面结构（2025-05-12 实测）：
- 百度 AI 搜索在普通 baidu.com/s 页面基础上增加了 AI 摘要卡片
- 实际在未登录/无 cookie 时会触发"百度安全验证"（人机验证码 captcha）
- AI 结果通常出现在搜索结果上方的 #ai-content 或 .ai-card 区域
- 备用方案：使用 https://yiyan.baidu.com 作为文心一言入口

重要提示：
- 百度对自动化请求（无浏览器 cookie）会触发安全验证 captcha
- captcha 页面 URL: wappass.baidu.com/static/captcha/tuxing_v2.html
- 如果遇到 captcha，抛出 PermissionError 让用户手动处理

已探测选择器（实测有效，但 captcha 问题无法绕过）：
- ai_result: "div[id*='ai'], div[class*='ai-content'], div[class*='ai-answer']"
- search_input: "input[name='wd']"
- captcha: "text=安全验证"
"""

from __future__ import annotations

import asyncio
import re
from typing import TYPE_CHECKING

from loguru import logger

from .base import BaseSearchEngine, SearchMode

if TYPE_CHECKING:
    from playwright.async_api import Page


class BaiduAIEngine(BaseSearchEngine):
    """百度AI搜索（带文心一言摘要）- 2025-05-12 实测版本

    注意：百度对自动化爬虫有严格的 captcha 保护。
    headless 模式下大概率遇到"百度安全验证"页面。
    建议配合 --no-headless 使用有 cookie 的浏览器。
    """

    id = "baidu_ai"
    name = "百度AI搜索"
    url = "https://www.baidu.com"

    # 搜索 URL 模板（AI 增强模式）
    SEARCH_URL_TEMPLATE = "https://www.baidu.com/s?wd={keyword}&ai=1"

    # 已实测 captcha 页面标志
    CAPTCHA_INDICATORS = [
        "text=安全验证",
        "[class*='captcha']",
        "[id*='captcha']",
        "text=百度安全验证",
        "wappass.baidu.com",
    ]

    # AI 结果卡片选择器
    AI_CARD_SELECTORS = [
        # 策略1：AI 摘要卡片
        "div[id*='ai-content']",
        "div[class*='ai-content']",
        "div[id*='ai-answer']",
        "div[class*='ai-answer']",
        "div[id*='aiCard']",
        "div[class*='aiCard']",
        # 策略2：顶部 AI 结果
        "#content_right > div:first-child",
        ".result-op[data-opera]",
        # 策略3：普通搜索结果（兜底）
        ".result",
        ".c-container",
        "#content_left .c-container",
    ]

    # 搜索输入框
    SEARCH_INPUT_SELECTOR = "input[name='wd']"

    # 搜索按钮
    SEARCH_BTN_SELECTOR = "input[type='submit']"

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

        # 1. 检测是否被重定向到 captcha
        current_url = page.url
        if "wappass.baidu.com" in current_url:
            logger.warning("[baidu_ai] 检测到百度安全验证 captcha")
            raise PermissionError(
                "百度搜索触发了安全验证（captcha），"
                "建议使用 --no-headless 并确保浏览器已登录百度账号"
            )

        # 2. 加载搜索结果
        await page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(2)

        # 3. 检测 captcha
        await self._check_captcha(page)

        # 4. 等待 AI 结果加载
        try:
            ai_card = page.locator("div[id*='ai']").first
            await ai_card.wait_for(timeout=8000)
        except Exception:
            logger.debug("[baidu_ai] AI 卡片未在 8 秒内出现，使用普通结果")

        # 5. 提取结果
        return await self._extract_response(page)

    async def _check_captcha(self, page: "Page") -> None:
        """检测并处理 captcha"""
        for indicator in self.CAPTCHA_INDICATORS:
            try:
                if indicator.startswith("text="):
                    # 处理 text=xxx 格式
                    locator = page.get_by_text(indicator[5:])
                else:
                    locator = page.locator(indicator)

                if await locator.first.is_visible(timeout=2000):
                    logger.warning("[baidu_ai] 检测到 captcha/安全验证")
                    await page.screenshot(path="screenshots/baidu_ai_captcha.png")
                    raise PermissionError(
                        "百度安全验证（captcha）已触发，"
                        "请使用 --no-headless 或手动访问 baidu.com 完成验证"
                    )
            except PermissionError:
                raise
            except Exception:
                pass

    async def _extract_response(self, page: "Page") -> str:
        """提取 AI 摘要或搜索结果"""
        results = []

        # 按优先级提取
        for selector in self.AI_CARD_SELECTORS:
            try:
                loc = page.locator(selector)
                count = loc.count()
                if count > 0:
                    for i in range(min(count, 5)):
                        el = loc.nth(i)
                        if await el.is_visible(timeout=2000):
                            text = await el.inner_text()
                            text = text.strip()
                            if len(text) > 50:
                                # 过滤导航栏
                                lines = [l.strip() for l in text.split("\n") if l.strip() and len(l.strip()) > 10]
                                result = "\n".join(lines[:15])
                                results.append(result)
                                logger.debug(f"[baidu_ai] 从 {selector} 提取 {len(result)} 字符")
            except Exception:
                pass

            if results:
                break

        if results:
            return self._clean_response_text(results[0][:8000])

        # 最终兜底
        try:
            body = await page.inner_text("body")
            lines = [l.strip() for l in body.split("\n") if len(l.strip()) > 20]
            return "\n".join(lines[:20])
        except Exception:
            return ""
