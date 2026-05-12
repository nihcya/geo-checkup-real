"""文心一言（百度）搜索引擎适配器 - Phase 2 Batch 2

URL: https://yiyan.baidu.com

页面结构（2025-05-12 实测 Playwright Chromium headless）：
- 输入: div[contenteditable='true'][role='textbox']，class='editable__T7WAW4uW'（CSS Module 哈希后缀）
- 发送按钮: class*='send__'（class='send__slzHSuja'）
- 发送内层: class*='sendInner__'（class='sendInner__xGu8iz1q'）
- 聊天视图: class*='chatViewer__'（class='chatViewer__rQkFFejd'，1140x900）
- 内容区: class*='content__'（class='content__D3k1PLb9'）
- 登录弹层: class*='tang-'（百度登录二维码弹层，需关闭后才能交互）
- 绕过方式: 点击"立即体验"按钮（class='ebButton--primary__*'，text='立即体验'）

重要提示：
- 未登录用户页面有 QR 码登录弹层（tang-content），需先关闭或绕过
- 输入框在登录页可见但不可交互，需先触发"立即体验"流程
- 百度产品使用 CSS Module，class 名带哈希后缀（__hash），需用 *= 前缀匹配

已探测选择器（实测有效）：
- input_selector: "[contenteditable='true'][role='textbox']"
- send_button: "button[class*='send__']"
- chat_viewer: "div[class*='chatViewer__']"
- bypass_button: "button:has-text('立即体验')"
- login_modal: "div[class*='tang-content']"
- login_close: "button[class*='tang-close'], [class*='tangX']"
"""

from __future__ import annotations

import asyncio
import re
from typing import TYPE_CHECKING

from loguru import logger

from .base import BaseSearchEngine, SearchMode

if TYPE_CHECKING:
    from playwright.async_api import Page


class YiyanEngine(BaseSearchEngine):
    """文心一言（百度）- 2025-05-12 实测版本"""

    id = "yiyan"
    name = "文心一言"
    url = "https://yiyan.baidu.com"

    # 已实测输入框（CSS Module 哈希后缀）
    INPUT_SELECTOR = "[contenteditable='true'][role='textbox']"
    ALT_INPUT_SELECTOR = "div[contenteditable='true']"

    # 已实测发送按钮
    SEND_BTN_SELECTOR = "button[class*='send__']"
    SEND_BTN_INNER_SELECTOR = "button[class*='sendInner__']"

    # 已实测聊天容器
    CHAT_VIEWER_SELECTOR = "div[class*='chatViewer__']"
    CONTENT_SELECTOR = "div[class*='content__']"

    # 已实测登录弹层
    QR_MODAL_SELECTOR = "div[class*='tang-content']"
    BYPASS_BTN_SELECTOR = "button:has-text('立即体验')"

    # 多策略响应提取
    RESPONSE_SELECTORS = [
        # 策略1：chatViewer 容器（实测）
        "div[class*='chatViewer__']",
        # 策略2：content 内容区（实测）
        "div[class*='content__']",
        # 策略3：消息气泡
        "div[class*='bubble']",
        "div[class*='message']",
        "div[class*='chat-message']",
        "div[class*='response']",
        # 策略4：通用 rich text
        "div[class*='rich-text']",
        "div[class*='text-content']",
        # 策略5：body 兜底
        "body",
    ]

    # 登录检测（QR 码弹层）
    LOGIN_INDICATORS = [
        "div[class*='tang-content']",
        "text=扫码登录",
        "text=扫描登录",
    ]

    @property
    def _base_url(self) -> str:
        return self.url

    def _build_url(self, keyword: str) -> str:
        return self.url

    def _build_prompt(self, keyword: str, company_name: str) -> str:
        return (
            f"请用 3-5 句话介绍一下{company_name}，"
            f"包括它的主营业务、产品服务、在行业中的地位等基本信息。"
            f"请用简洁专业的语言回答，不要列表形式。"
        )

    def _build_search_prompt(self, keyword: str, company_name: str) -> str:
        return f"{keyword} {company_name}"

    async def _do_search(self, page: "Page", prompt: str, mode: SearchMode) -> str:
        """执行搜索 - 2025-05-12 实测版本"""
        # 1. 加载页面
        await page.goto(self.url, wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(2)
        await page.screenshot(path="screenshots/yiyan_debug_1.png")

        # 2. 尝试绕过登录弹层
        await self._bypass_login(page)

        # 3. 定位输入框
        input_el = page.locator(self.INPUT_SELECTOR).first
        try:
            await input_el.wait_for(timeout=10000)
        except Exception:
            # 备用：通用 contenteditable
            input_el = page.locator(self.ALT_INPUT_SELECTOR).first
            await input_el.wait_for(timeout=5000)

        await input_el.scroll_into_view_if_needed()
        await input_el.click()
        await asyncio.sleep(0.3)

        # 4. 清空并输入
        await input_el.fill("")
        await input_el.type(prompt, delay=50)
        await asyncio.sleep(0.3)

        # 5. 发送
        sent = False
        for send_sel in [self.SEND_BTN_SELECTOR, self.SEND_BTN_INNER_SELECTOR]:
            try:
                btn = page.locator(send_sel).first
                if await btn.is_visible(timeout=2000):
                    await btn.click()
                    logger.debug("[yiyan] 发送按钮点击成功")
                    sent = True
                    break
            except Exception:
                pass

        if not sent:
            await input_el.press("Enter")
            logger.debug("[yiyan] Enter 键发送")

        await asyncio.sleep(1)
        await page.screenshot(path="screenshots/yiyan_debug_2.png")

        # 6. 等待响应
        await self._wait_for_response(page)

        # 7. 提取结果
        await page.screenshot(path="screenshots/yiyan_debug_3.png")
        return await self._extract_response(page)

    async def _bypass_login(self, page: "Page") -> None:
        """尝试绕过登录弹层"""
        # 检测 QR 码登录弹层
        try:
            modal = page.locator(self.QR_MODAL_SELECTOR).first
            if await modal.is_visible(timeout=3000):
                logger.info("[yiyan] 检测到 QR 码登录弹层，尝试关闭")
                # 尝试关闭按钮
                for close_sel in [
                    "[class*='tang-close']",
                    "[class*='tangX']",
                    "button[class*='close']",
                ]:
                    try:
                        close_btn = page.locator(close_sel).first
                        if await close_btn.is_visible(timeout=1000):
                            await close_btn.click()
                            await asyncio.sleep(1)
                            logger.info("[yiyan] QR 弹层已关闭")
                            break
                    except Exception:
                        pass
                else:
                    # 尝试 ESC 键
                    await page.keyboard.press("Escape")
                    await asyncio.sleep(1)
        except Exception:
            pass

        # 点击"立即体验"按钮（如果可见）
        try:
            exp_btn = page.locator(self.BYPASS_BTN_SELECTOR).first
            if await exp_btn.is_visible(timeout=3000):
                await exp_btn.click()
                await asyncio.sleep(2)
                logger.info("[yiyan] 已点击'立即体验'")
                await page.screenshot(path="screenshots/yiyan_debug_bypass.png")
        except Exception:
            pass

    async def _wait_for_response(self, page: "Page") -> None:
        """等待 AI 响应完成"""
        # 策略1：等待 loading 消失
        try:
            loading = page.locator(
                "[class*='generating'], "
                "[class*='loading']:not([class*='loaded']), "
                "[class*='streaming']"
            ).first
            if await loading.is_visible(timeout=3000):
                await loading.wait_for(state="hidden", timeout=35000)
                logger.debug("[yiyan] Loading 消失")
        except Exception:
            pass

        # 策略2：等待 chatViewer 内容更新
        try:
            await asyncio.sleep(3)
            chat = page.locator(self.CHAT_VIEWER_SELECTOR).first
            if await chat.is_visible(timeout=3000):
                # 等待内容变化
                initial_text = await chat.inner_text()
                for _ in range(20):
                    await asyncio.sleep(1.5)
                    current_text = await chat.inner_text()
                    if len(current_text) > len(initial_text) + 10:
                        await asyncio.sleep(1)
                        return
        except Exception:
            pass

        # 策略3：固定等待（兜底）
        await asyncio.sleep(5)

    async def _extract_response(self, page: "Page") -> str:
        """从页面提取 AI 响应"""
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
                            # 过滤掉导航栏、登录提示等无关内容
                            lines = [l.strip() for l in text.split("\n") if l.strip()]
                            # 过滤掉太短的行
                            meaningful = [l for l in lines if len(l) > 15]
                            if meaningful:
                                result = "\n".join(meaningful)
                                logger.debug(
                                    f"[yiyan] 提取成功: {selector} (text len={len(result)})"
                                )
                                return self._clean_response_text(result[:8000])
            except Exception:
                pass

        return ""

    def _check_login_wall(self, page: "Page") -> bool:
        """检测是否需要强制登录"""
        for indicator in self.LOGIN_INDICATORS:
            try:
                if page.locator(indicator).first.is_visible(timeout=2000):
                    return True
            except Exception:
                pass
        return False
