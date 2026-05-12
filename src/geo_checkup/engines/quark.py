"""夸克AI（阿里）搜索引擎适配器 - Phase 2 Batch 2

URL: https://www.quark.cn/

页面结构（2025-05-12 实测 Playwright Chromium headless）：
- 夸克是 React SPA，初始 #root div 为空（1400x171），需等待 JS 渲染
- 正确 URL: https://www.quark.cn/ (或 /l/xxxx 聊天路由)
- 导航栏有: 首页 / 超级搜索 / AI 助手
- 首页会显示"更多工具"、"浏览器插件"等入口
- AI 助手是 SPA 内的一个标签页，需要等待渲染

重要提示：
- 夸克是大型 SPA，需要等待 JS 完全渲染（建议 wait_until='networkidle' + 额外等待）
- 初始 DOM 为空，必须使用 wait_for_selector 等策略
- headless 模式下 SPA 可能无法正常渲染

已探测选择器（需要更多等待时间）：
- root: #root (React 挂载点)
- search_area: "input[type='search']" (超级搜索输入框)
- ai_tab: "text=AI 助手" (AI 助手导航入口)
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from loguru import logger

from .base import BaseSearchEngine, SearchMode

if TYPE_CHECKING:
    from playwright.async_api import Page


class QuarkEngine(BaseSearchEngine):
    """夸克AI（阿里）- 2025-05-12 实测版本

    注意：夸克是大型 React SPA，headless 模式下可能无法正常渲染。
    建议配合 --no-headless 使用。
    """

    id = "quark"
    name = "夸克AI搜索"
    url = "https://www.quark.cn/"

    # 尝试的 URL（按优先级）
    URL_CANDIDATES = [
        "https://www.quark.cn/",
        "https://quark.cn/",
        "https://www.quark.cn/l/10002",
    ]

    # React SPA 加载完成的标志
    SPA_READY_SELECTOR = "#root:has(> div)"
    # 搜索区域（超级搜索）
    SEARCH_INPUT_SELECTOR = "input[type='search']"
    # AI 助手标签
    AI_TAB_SELECTOR = "a:has-text('AI 助手'), button:has-text('AI 助手')"
    # 聊天输入框
    CHAT_INPUT_SELECTORS = [
        "textarea",
        "div[contenteditable='true']",
        "[role='textbox']",
        "input[type='text']",
    ]
    # 发送按钮
    SEND_BTN_SELECTOR = "button[type='submit'], button:has-text('发送'), [aria-label*='发送']"

    # 消息容器
    RESPONSE_SELECTORS = [
        "[class*='message']",
        "[class*='chat']",
        "[class*='response']",
        "[class*='answer']",
        "[class*='content']",
    ]

    @property
    def _base_url(self) -> str:
        return self.url

    def _build_url(self, keyword: str) -> str:
        return self.url

    def _build_prompt(self, keyword: str, company_name: str) -> str:
        return keyword

    def _build_search_prompt(self, keyword: str, company_name: str) -> str:
        return f"{keyword} {company_name}"

    async def _do_search(self, page: "Page", prompt: str, mode: SearchMode) -> str:
        """执行搜索 - SPA 特殊处理"""
        # 1. 加载页面，等待 SPA 渲染
        for url in self.URL_CANDIDATES:
            try:
                logger.debug(f"[quark] 尝试 URL: {url}")
                await page.goto(url, wait_until="networkidle", timeout=30000)
                # 额外等待 SPA 渲染
                await asyncio.sleep(5)

                # 截图调试
                await page.screenshot(path="screenshots/quark_debug.png")

                # 检查 SPA 是否渲染
                root_text = await page.locator("#root").inner_text()
                if root_text and len(root_text) > 50:
                    logger.info(f"[quark] SPA 渲染成功: {url} (content len={len(root_text)})")
                    break
            except Exception as e:
                logger.warning(f"[quark] URL {url} 失败: {e}")
                continue
        else:
            logger.error("[quark] 所有 URL 候选均失败")
            raise RuntimeError(
                "夸克AI加载失败，SPA 无法正常渲染。"
                "请尝试使用 --no-headless 模式。"
            )

        # 2. 尝试定位 AI 助手入口
        try:
            ai_tab = page.locator(self.AI_TAB_SELECTOR).first
            if await ai_tab.is_visible(timeout=5000):
                await ai_tab.click()
                await asyncio.sleep(3)
                await page.screenshot(path="screenshots/quark_ai_tab.png")
                logger.debug("[quark] 已点击 AI 助手标签")
        except Exception:
            logger.debug("[quark] 未找到 AI 助手标签，尝试直接搜索")

        # 3. 定位输入框（超级搜索或聊天）
        input_el = None
        for sel in [self.SEARCH_INPUT_SELECTOR] + self.CHAT_INPUT_SELECTORS:
            try:
                el = page.locator(sel).first
                if await el.is_visible(timeout=3000):
                    input_el = el
                    logger.debug(f"[quark] 找到输入框: {sel}")
                    break
            except Exception:
                pass

        if not input_el:
            logger.warning("[quark] 未找到输入框，尝试提取页面内容")
            return await self._extract_response(page)

        # 4. 输入并搜索
        await input_el.scroll_into_view_if_needed()
        await input_el.click()
        await asyncio.sleep(0.3)
        await input_el.fill(prompt)
        await asyncio.sleep(0.3)

        # 发送
        try:
            send_btn = page.locator(self.SEND_BTN_SELECTOR).first
            if await send_btn.is_visible(timeout=2000):
                await send_btn.click()
            else:
                await input_el.press("Enter")
        except Exception:
            await input_el.press("Enter")

        await asyncio.sleep(2)
        await page.screenshot(path="screenshots/quark_search_result.png")

        # 5. 等待响应
        await asyncio.sleep(5)

        # 6. 提取结果
        return await self._extract_response(page)

    async def _extract_response(self, page: "Page") -> str:
        """提取响应内容"""
        results = []

        for selector in self.RESPONSE_SELECTORS:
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
