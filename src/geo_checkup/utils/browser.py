"""Playwright 浏览器生命周期管理

提供浏览器实例的全局管理，支持：
- 单例浏览器上下文复用
- 多引擎隔离上下文
- 随机 User-Agent
- 优雅关闭
"""

from __future__ import annotations

import asyncio
import random
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, AsyncGenerator

import playwright.async_api as pw
from loguru import logger

from geo_checkup.config import get_settings

if TYPE_CHECKING:
    import playwright.async_api as pw_types

# 全局 Playwright 实例和浏览器实例（单例）
_playwright: pw.Playwright | None = None
_browser: pw_types.Browser | None = None
_lock: asyncio.Lock = asyncio.Lock()

# 运行时 headless 覆盖（优先级高于配置）
_headless_override: bool | None = None

# 预置 User-Agent 池（PC + Mobile 混合）
USER_AGENTS = [
    # Windows Chrome
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    # Windows Edge
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36 Edg/125.0.0.0",
    # macOS Chrome
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    # macOS Safari
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
    # Linux
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    # Mobile iOS
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1",
    # Mobile Android
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Mobile Safari/537.36",
]


async def _get_playwright() -> pw.Playwright:
    """获取或创建全局 Playwright 实例"""
    global _playwright
    if _playwright is None:
        _playwright = await pw.async_playwright().start()
        logger.debug("Playwright 实例已启动")
    return _playwright


async def get_random_user_agent() -> str:
    """随机选择一个 User-Agent"""
    return random.choice(USER_AGENTS)


async def get_playwright_sync() -> pw.Playwright:
    """获取或创建全局 Playwright 实例（同步封装，供引擎直接调用）"""
    return await _get_playwright()


async def get_browser_sync() -> "pw_types.Browser":
    """获取或创建全局浏览器实例（同步封装，供引擎直接调用）"""
    global _browser

    headless = _headless_override
    if headless is None:
        headless = get_settings().playwright_headless

    async with _lock:
        p = await _get_playwright()
        if _browser is None or not _browser.is_connected():
            _browser = await p.chromium.launch(
                headless=headless,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--disable-dev-shm-usage",
                    "--no-sandbox",
                ],
            )
            logger.info("Chromium 浏览器已启动（headless={})", headless)
        return _browser


@asynccontextmanager
async def managed_browser(
    headless: bool | None = None,
) -> AsyncGenerator[pw_types.Browser, None]:
    """全局浏览器单例管理器

    使用上下文管理器，确保浏览器正确启动和关闭。
    同一进程内浏览器实例只启动一次（多引擎复用上下文）。

    Args:
        headless: 是否无头模式，
                   - None: 先查 _headless_override，再查配置
                   - True/False: 强制设置

    Yields:
        Playwright Browser 实例
    """
    global _browser

    # 优先级：参数 > _headless_override > 配置
    if headless is None:
        headless = _headless_override
    if headless is None:
        headless = get_settings().playwright_headless

    async with _lock:
        p = await _get_playwright()

        if _browser is None or not _browser.is_connected():
            logger.debug("启动 Chromium 浏览器...")
            _browser = await p.chromium.launch(
                headless=headless,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--disable-dev-shm-usage",
                    "--no-sandbox",
                ],
            )
            logger.info("Chromium 浏览器已启动（headless={})", headless)
        else:
            logger.debug("复用已有浏览器实例")

    try:
        yield _browser
    except Exception as e:
        logger.error("浏览器异常: {}", e)
        raise


@asynccontextmanager
async def new_context(
    browser: pw_types.Browser,
    user_agent: str | None = None,
) -> AsyncGenerator[pw_types.BrowserContext, None]:
    """创建新的浏览器上下文（隔离 cookie/storage)

    每个引擎使用独立的 Context，避免相互干扰。

    Args:
        browser: 浏览器实例
        user_agent: 指定 UA，None 则随机

    Yields:
        Playwright BrowserContext
    """
    if user_agent is None:
        user_agent = await get_random_user_agent()

    context = await browser.new_context(
        user_agent=user_agent,
        viewport={"width": 1280, "height": 800},
        locale="zh-CN",
        timezone_id="Asia/Shanghai",
        ignore_https_errors=True,
    )

    # 设置默认超时（毫秒）
    context.set_default_timeout(get_settings().playwright_timeout * 1000)

    try:
        yield context
    finally:
        await context.close()


async def close_browser() -> None:
    """强制关闭全局浏览器和 Playwright 实例

    通常在进程退出时调用。
    """
    global _browser, _playwright

    async with _lock:
        if _browser is not None and _browser.is_connected():
            await _browser.close()
            _browser = None
            logger.info("Chromium 浏览器已关闭")

        if _playwright is not None:
            await _playwright.stop()
            _playwright = None
            logger.info("Playwright 实例已停止")


def set_headless_override(headless: bool | None) -> None:
    """设置全局 headless 覆盖值（优先于配置）

    Args:
        headless: True=强制显示浏览器，False=强制无头，None=清除覆盖
    """
    global _headless_override
    _headless_override = headless
    if headless is None:
        logger.debug("已清除 headless 覆盖")
    else:
        logger.debug("headless 覆盖已设置: {}", headless)
