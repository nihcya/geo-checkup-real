"""讯飞星火（科大讯飞）搜索引擎适配器 - Phase 2 Batch 2

URL: https://xinghuo.xfyun.cn/ai

页面结构（2025-05-12 实测 Playwright Chromium headless）：
- 主页（xinghuo.xfyun.cn/ai）显示产品介绍页，有"开始对话"按钮
- 点击"开始对话"或"立即体验"后，需要登录（手机号/微信）
- 登录墙：按钮 text='登录'
- 已观测到的 class：hm-content-x1, hm-content-v2, hm-content__title, hm-content__text
- 讯飞对自动化请求有保护，登录墙难以绕过

重要提示：
- 讯飞星火需要手机号注册登录
- 未登录用户无法访问 AI 对话功能
- 建议用户先在浏览器中登录后再运行本工具

已探测选择器（登录墙问题需用户处理）：
- exp_button: "button:has-text('立即体验')"
- chat_button: "button:has-text('开始对话')"
- login_wall: "text=登录"
- chat_input: 未观测到（需登录后才会渲染）
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from loguru import logger

from .base import BaseSearchEngine, SearchMode

if TYPE_CHECKING:
    from playwright.async_api import Page


class XinghuoEngine(BaseSearchEngine):
    """讯飞星火（科大讯飞）- 2025-05-12 实测版本

    注意：讯飞星火需要登录才能使用 AI 对话功能。
    建议配合 --no-headless 使用已登录讯飞账号的浏览器。
    """

    id = "xinghuo"
    name = "讯飞星火"
    url = "https://xinghuo.xfyun.cn/ai"

    # 搜索 URL 模板
    SEARCH_URL_TEMPLATE = "https://xinghuo.xfyun.cn/ai"

    # 登录检测
    LOGIN_INDICATORS = [
        "text=登录",
        "text=请先登录",
        "[class*='login-modal']",
        "[class*='loginMask']",
        "[class*='login-mask']",
    ]

    # 体验按钮（点击后可能进入登录流程）
    EXP_BTN_SELECTOR = "button:has-text('立即体验')"
    CHAT_BTN_SELECTOR = "button:has-text('开始对话')"

    # 输入框（登录后才可见）
    INPUT_SELECTORS = [
        "textarea",
        "div[contenteditable='true']",
        "input[type='text']",
        "[role='textbox']",
        "input[placeholder*='输入']",
        "input[placeholder*='想']",
    ]

    # 发送按钮
    SEND_BTN_SELECTOR = "button[type='submit']"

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
        return self.SEARCH_URL_TEMPLATE

    def _build_prompt(self, keyword: str, company_name: str) -> str:
        return (
            f"请用 3-5 句话介绍一下{company_name}，"
            f"包括它的主营业务、产品服务、在行业中的地位等基本信息。"
            f"请用简洁专业的语言回答，不要列表形式。"
        )

    def _build_search_prompt(self, keyword: str, company_name: str) -> str:
        return f"{keyword} {company_name}"

    async def _do_search(self, page: "Page", prompt: str, mode: SearchMode) -> str:
        """执行搜索"""
        # 1. 加载页面
        await page.goto(self.url, wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(2)

        # 2. 点击"开始对话"或"立即体验"
        clicked = False
        for btn_sel in [self.CHAT_BTN_SELECTOR, self.EXP_BTN_SELECTOR]:
            try:
                btn = page.locator(btn_sel).first
                if await btn.is_visible(timeout=3000):
                    await btn.click()
                    logger.info(f"[xinghuo] 已点击: {btn_sel}")
                    clicked = True
                    await asyncio.sleep(3)
                    await page.screenshot(path="screenshots/xinghuo_debug.png")
                    break
            except Exception:
                pass

        # 3. 检测登录墙
        if self._check_login_wall(page):
            logger.warning("[xinghuo] 检测到登录墙")
            raise PermissionError(
                "讯飞星火需要登录才能使用。"
                "请使用 --no-headless 模式，在浏览器中登录后再运行。"
            )

        # 4. 定位输入框
        input_el = None
        for sel in self.INPUT_SELECTORS:
            try:
                el = page.locator(sel).first
                if await el.is_visible(timeout=3000):
                    input_el = el
                    logger.debug(f"[xinghuo] 找到输入框: {sel}")
                    break
            except Exception:
                pass

        if not input_el:
            logger.warning("[xinghuo] 未找到输入框（可能需要登录）")
            raise PermissionError(
                "讯飞星火未检测到输入框，"
                "请确认已登录讯飞账号后再运行。"
            )

        # 5. 输入并发送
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

        await asyncio.sleep(1)

        # 6. 等待响应
        await self._wait_for_response(page)

        # 7. 提取结果
        return await self._extract_response(page)

    def _check_login_wall(self, page: "Page") -> bool:
        """检测是否需要登录"""
        for indicator in self.LOGIN_INDICATORS:
            try:
                if page.locator(indicator).first.is_visible(timeout=2000):
                    return True
            except Exception:
                pass
        return False

    async def _wait_for_response(self, page: "Page") -> None:
        """等待 AI 响应完成"""
        # 等待 loading 消失
        try:
            await asyncio.sleep(3)
            loading = page.locator(
                "[class*='loading'], [class*='generating'], [class*='streaming']"
            ).first
            if await loading.is_visible(timeout=2000):
                await loading.wait_for(state="hidden", timeout=35000)
        except Exception:
            pass

        # 固定等待（兜底）
        await asyncio.sleep(5)

    async def _extract_response(self, page: "Page") -> str:
        """提取 AI 响应"""
        for selector in self.RESPONSE_SELECTORS:
            try:
                loc = page.locator(selector)
                count = loc.count()
                if count > 0:
                    last_el = loc.nth(count - 1)
                    if await last_el.is_visible(timeout=3000):
                        text = await last_el.inner_text()
                        text = text.strip()
                        if len(text) > 20:
                            return self._clean_response_text(text[:8000])
            except Exception:
                pass

        # 兜底
        try:
            body = await page.inner_text("body")
            lines = [l.strip() for l in body.split("\n") if len(l.strip()) > 15]
            return "\n".join(lines[:20])
        except Exception:
            return ""
