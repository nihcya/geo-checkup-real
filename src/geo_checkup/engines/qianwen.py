"""千问大模型（阿里云）搜索引擎适配器 - Phase 2 Batch 2

URL: https://www.qianwen.com (由 tongyi.com / tongyi.aliyun.com/qianwen 重定向)

页面结构（2025-05-12 实测 Playwright Chromium headless）：
- 输入: div[contenteditable='true'][role='textbox']，
  class='relative min-h-[24px] w-full whitespace-pre-wrap break-words text-left' (Tailwind)
- 发送: Enter 键 或 点击 [aria-label='发送消息'] 按钮
- 容器: div[data-testid='flex shrink-0 flex-col overflow-hidden']（"向千问提问" 输入区）
- 响应区: div[class*='message']/div[class*='response']/div[class*='answer']
- 登录: 无需登录，直接可用（未登录用户有"登录"按钮但不影响使用）

已探测选择器（实测有效）：
- input_selector: "[contenteditable='true'][role='textbox']"
- send_key: Enter
- alt_send: page.locator("[aria-label='发送消息']").click()
- wait_strategy: 等待新的 [class*='messageItem'] 或 loading 消失
"""

from __future__ import annotations

import asyncio
import re
from typing import TYPE_CHECKING

from loguru import logger

from .base import BaseSearchEngine, SearchMode

if TYPE_CHECKING:
    from playwright.async_api import Page


class QianwenEngine(BaseSearchEngine):
    """千问大模型（阿里云）- 实测无需登录"""

    id = "qianwen"
    name = "千问"
    url = "https://www.qianwen.com"

    # 已实测有效的选择器
    INPUT_SELECTOR = "[contenteditable='true'][role='textbox']"
    ALT_INPUT_SELECTOR = "div[contenteditable='true']"
    SEND_KEY = "Enter"
    # 备用：使用 aria-label 定位发送按钮
    SEND_BUTTON_SELECTOR = "[aria-label='发送消息']"
    LOADING_SELECTOR = "[class*='loading'], [class*='typing'], [aria-busy='true']"

    # 多策略响应提取（按优先级）
    RESPONSE_SELECTORS = [
        # 策略1：阿里系消息项容器
        "[class*='messageItem']",
        "[class*='message-item']",
        "[class*='chatItem']",
        "[class*='chat-item']",
        # 策略2：通用消息容器
        "[class*='message']",
        "[class*='response']",
        "[class*='answer']",
        # 策略3：最后一条消息
        "[class*='messageList'] > *:last-child",
        # 策略4：body 回退（取最后的 p/div 文本）
        "body",
    ]

    # 登录检测
    LOGIN_INDICATORS = [
        # 不把登录按钮误判为登录墙（未登录用户也能使用）
        # 真正的登录强制页面很少出现
    ]

    @property
    def _base_url(self) -> str:
        return self.url

    def _build_url(self, keyword: str) -> str:
        """千问使用 SPA，跳转到主页即可"""
        return self.url

    def _build_prompt(self, keyword: str, company_name: str) -> str:
        """构建搜索提示词"""
        return (
            f"请用 3-5 句话介绍一下{company_name}，"
            f"包括它的主营业务、产品服务、在行业中的地位等基本信息。"
            f"请用简洁专业的语言回答，不要列表形式。"
        )

    def _build_search_prompt(self, keyword: str, company_name: str) -> str:
        return f"{keyword} {company_name}"

    async def _do_search(self, page: "Page", prompt: str, mode: SearchMode) -> str:
        """执行搜索 - 2025-05-12 实测版本"""
        # 1. 等待页面加载
        await page.wait_for_load_state("domcontentloaded")
        await asyncio.sleep(1)

        # 2. 检测登录墙（千问通常无强制登录）
        if self._check_login_wall(page):
            logger.warning("[qianwen] 检测到登录强制页面")

        # 3. 定位输入框
        input_el = page.locator(self.INPUT_SELECTOR).first
        await input_el.wait_for(timeout=10000)
        await input_el.scroll_into_view_if_needed()

        # 4. 清空并输入
        await input_el.click()
        await asyncio.sleep(0.3)
        await input_el.fill("")
        await input_el.type(prompt, delay=50)
        await asyncio.sleep(0.3)

        # 5. 发送（Enter 或点击发送按钮）
        try:
            send_btn = page.locator(self.SEND_BUTTON_SELECTOR).first
            if await send_btn.is_visible(timeout=2000):
                await send_btn.click()
                logger.debug("[qianwen] 使用 aria-label 发送按钮")
            else:
                await input_el.press(self.SEND_KEY)
                logger.debug("[qianwen] 使用 Enter 发送")
        except Exception:
            await input_el.press(self.SEND_KEY)
            logger.debug("[qianwen] 使用 Enter 发送（备用）")

        # 6. 等待响应完成
        await self._wait_for_response(page)

        # 7. 提取结果
        return await self._extract_response(page)

    def _check_login_wall(self, page: "Page") -> bool:
        """检测是否需要强制登录（千问通常不需要）"""
        # 千问对未登录用户友好，检查是否有遮罩层
        for indicator in self.LOGIN_INDICATORS:
            try:
                if page.locator(indicator).first.is_visible(timeout=2000):
                    return True
            except Exception:
                pass
        return False

    async def _wait_for_response(self, page: "Page") -> None:
        """等待 AI 响应完成"""
        # 策略1：等待 loading 消失
        try:
            loading = page.locator(self.LOADING_SELECTOR).first
            if await loading.is_visible(timeout=3000):
                await loading.wait_for(state="hidden", timeout=30000)
                logger.debug("[qianwen] Loading 消失")
        except Exception:
            pass

        # 策略2：等待消息列表更新
        try:
            await asyncio.sleep(3)
            msg_count_before = await page.locator("[class*='messageItem']").count()
            if msg_count_before > 0:
                await page.wait_for_function(
                    f"document.querySelectorAll(\"[class*='messageItem']\").length > {msg_count_before}",
                    timeout=20000,
                )
                logger.debug("[qianwen] 消息数增加，响应完成")
        except Exception:
            pass

        # 策略3：固定等待（兜底）
        await asyncio.sleep(5)

    async def _extract_response(self, page: "Page") -> str:
        """从页面提取 AI 响应内容"""
        # 按优先级尝试各选择器
        for selector in self.RESPONSE_SELECTORS:
            try:
                loc = page.locator(selector)
                count = loc.count()
                if count > 0:
                    # 取最后一个（最新消息）
                    last_el = loc.nth(count - 1)
                    if await last_el.is_visible(timeout=3000):
                        text = await last_el.inner_text()
                        text = text.strip()
                        if len(text) > 20:
                            logger.debug(f"[qianwen] 提取成功: {selector} (text len={len(text)})")
                            return self._clean_response_text(text)
            except Exception:
                pass

        # 最终兜底：body 文本
        try:
            body = await page.inner_text("body")
            lines = [l.strip() for l in body.split("\n") if l.strip() and len(l.strip()) > 10]
            return "\n".join(lines[-10:])
        except Exception:
            return ""
