"""BaseSearchEngine 抽象基类 + SearchOrchestrator 编排器

提供所有 AI 搜索引擎适配器的统一接口和编排能力。
"""

from __future__ import annotations

import asyncio
import random
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING

from loguru import logger

from geo_checkup.config import get_settings
from geo_checkup.models import SearchResult
from geo_checkup.utils import browser as bw

if TYPE_CHECKING:
    import playwright.async_api as pw
    import playwright.async_api._generated as pw_types


class SearchMode(str, Enum):
    """搜索模式"""
    REAL = "real"   # 真实 Playwright 搜索
    MOCK = "mock"   # 模拟数据（Phase 1 逻辑）


# ============================================================
# BaseSearchEngine 抽象基类
# ============================================================

class BaseSearchEngine(ABC):
    """AI 搜索引擎适配器基类

    所有引擎适配器必须继承此类并实现：
    - name: 引擎显示名称
    - url: 搜索页面 URL
    - _type_query(): 在搜索框中输入关键词
    - _wait_for_response(): 等待响应完成
    - _extract_result(): 提取回答文本

    内置能力：
    - 随机延迟（反爬）
    - 失败重试
    - 错误降级（不影响整体）
    """

    # 子类必须定义
    name: str = ""          # 引擎中文名
    url: str = ""           # 搜索页面 URL

    def __init__(self) -> None:
        self._settings = get_settings()

    # --------------------------------------------------------
    # 公共 API
    # --------------------------------------------------------

    async def search(self, keyword: str) -> SearchResult:
        """执行单次搜索

        Args:
            keyword: 搜索关键词

        Returns:
            SearchResult 结构化结果
        """
        logger.info("[{}] 搜索: {}", self.name, keyword)

        for attempt in range(self._settings.search_retry + 1):
            try:
                result = await self._search_impl(keyword)
                logger.info(
                    "[{}] 完成（提及={}, 位置={}）",
                    self.name,
                    result.mentioned_company,
                    result.ranking_position,
                )
                return result

            except Exception as e:
                if attempt < self._settings.search_retry:
                    logger.warning(
                        "[{}] 搜索失败（尝试 {}/{}）: {}",
                        self.name,
                        attempt + 1,
                        self._settings.search_retry + 1,
                        e,
                    )
                    await asyncio.sleep(random.uniform(1, 3))
                else:
                    logger.error("[{}] 搜索彻底失败: {}", self.name, e)
                    return SearchResult(
                        keyword=keyword,
                        engine=self.name,
                        result="",
                        error=str(e),
                    )

        # unreachable，但 satisfies type checker
        return SearchResult(keyword=keyword, engine=self.name, result="")

    # --------------------------------------------------------
    # 子类需实现的方法
    # --------------------------------------------------------

    @abstractmethod
    async def _type_query(self, page: "pw.Page", keyword: str) -> None:
        """在搜索框中输入关键词

        Args:
            page: Playwright Page 实例
            keyword: 搜索关键词
        """
        ...

    @abstractmethod
    async def _wait_for_response(self, page: "pw.Page") -> None:
        """等待 AI 回答生成完毕

        子类应根据引擎的响应特征（DOM 结构、API 请求）实现等待逻辑。

        Args:
            page: Playwright Page 实例
        """
        ...

    @abstractmethod
    async def _extract_result(self, page: "pw.Page") -> str:
        """从页面提取 AI 回答文本

        子类应根据引擎的 DOM 结构选择合适的选择器提取回答。

        Args:
            page: Playwright Page 实例

        Returns:
            回答文本（纯文本，去除 HTML 标签）
        """
        ...

    # --------------------------------------------------------
    # 默认搜索实现（串联子类的三个方法）
    # --------------------------------------------------------

    async def _search_impl(self, keyword: str) -> SearchResult:
        """默认搜索实现：创建页面 → 输入查询 → 等待响应 → 提取结果

        子类一般不需要覆写此方法，除非有特殊的页面交互流程。
        """
        page = None
        ctx = None
        try:
            page, ctx = await self._create_page()

            # 输入查询
            await self._type_query(page, keyword)

            # 等待响应
            await self._wait_for_response(page)

            # 提取结果
            result_text = await self._extract_result(page)

            return SearchResult(
                keyword=keyword,
                engine=self.name,
                result=result_text,
                mentioned_company=self.name in result_text if result_text else False,
            )
        finally:
            if page and ctx:
                await self._close_page(page, ctx)

    # --------------------------------------------------------
    # 通用辅助方法（子类可复用）
    # --------------------------------------------------------

    async def _create_page(self) -> "pw.Page":
        """创建并返回一个浏览器页面（带隔离上下文）

        返回的 Page 生命周期由调用方通过 _close_page() 管理。
        不再使用 async context manager，避免 Context 提前关闭。

        推荐用法::

            page, ctx = await self._create_page()
            try:
                ...
            finally:
                await self._close_page(page, ctx)
        """
        p = await bw.get_playwright_sync()
        b = await bw.get_browser_sync()

        ctx = await b.new_context(
            user_agent=await bw.get_random_user_agent(),
            viewport={"width": 1280, "height": 800},
            locale="zh-CN",
            timezone_id="Asia/Shanghai",
            ignore_https_errors=True,
        )
        ctx.set_default_timeout(self._settings.playwright_timeout * 1000)

        page = await ctx.new_page()
        await page.goto(self.url, wait_until="domcontentloaded")
        await asyncio.sleep(random.uniform(0.5, 1.5))
        return page, ctx

    @staticmethod
    async def _close_page(page: "pw.Page", context: "pw.BrowserContext") -> None:
        """安全关闭 Page 和 Context"""
        try:
            await page.close()
        except Exception:
            pass
        try:
            await context.close()
        except Exception:
            pass

    async def _random_delay(self, min_sec: float | None = None, max_sec: float | None = None) -> None:
        """随机延迟（反爬）"""
        if min_sec is None:
            min_sec = self._settings.search_delay_min
        if max_sec is None:
            max_sec = self._settings.search_delay_max
        delay = random.uniform(min_sec, max_sec)
        await asyncio.sleep(delay)


# ============================================================
# SearchOrchestrator 编排器
# ============================================================

@dataclass
class SearchStats:
    """搜索统计"""
    total: int = 0
    success: int = 0
    failed: int = 0
    errors: dict[str, int] = field(default_factory=dict)

    def record(self, success: bool, engine: str = "", error: str = "") -> None:
        self.total += 1
        if success:
            self.success += 1
        else:
            self.failed += 1
            if error:
                self.errors[error] = self.errors.get(error, 0) + 1


class SearchOrchestrator:
    """搜索引擎编排器

    负责：
    - 管理多个引擎适配器
    - 并发/串行执行搜索
    - 汇总结果
    - 统计与日志
    """

    def __init__(
        self,
        engines: list[BaseSearchEngine],
        concurrent: int = 3,
    ) -> None:
        """
        Args:
            engines: 引擎实例列表
            concurrent: 最大并发数（控制资源占用）
        """
        self.engines = engines
        self.concurrent = min(concurrent, len(engines)) if engines else 1
        self.stats = SearchStats()

    @property
    def engine_names(self) -> list[str]:
        """引擎名称列表"""
        return [e.name for e in self.engines]

    async def run_all(self, keywords: list[str]) -> list[SearchResult]:
        """对所有关键词在所有引擎上执行搜索

        Args:
            keywords: 关键词列表

        Returns:
            所有 (engine, keyword) 组合的搜索结果
        """
        tasks: list[tuple[BaseSearchEngine, str]] = []
        for engine in self.engines:
            for kw in keywords:
                tasks.append((engine, kw))

        total_tasks = len(tasks)
        logger.info(
            "开始批量搜索: {} 引擎 × {} 关键词 = {} 次搜索（并发={}）",
            len(self.engines),
            len(keywords),
            total_tasks,
            self.concurrent,
        )

        results: list[SearchResult] = []
        semaphore = asyncio.Semaphore(self.concurrent)

        async def search_one(engine: BaseSearchEngine, keyword: str) -> SearchResult:
            async with semaphore:
                result = await engine.search(keyword)
                self.stats.record(
                    success=result.error is None,
                    engine=engine.name,
                    error=result.error or "",
                )
                return result

        # 创建所有任务
        coros = [search_one(e, k) for e, k in tasks]

        # 分批执行，每批结束后打印进度
        batch_size = self.concurrent
        for i in range(0, len(coros), batch_size):
            batch = coros[i : i + batch_size]
            batch_results = await asyncio.gather(*batch, return_exceptions=True)

            for r in batch_results:
                if isinstance(r, Exception):
                    logger.error("搜索异常: {}", r)
                    self.stats.record(success=False, error=str(r))
                else:
                    results.append(r)

            logger.info(
                "进度: {}/{} ({:.0f}%)",
                len(results),
                total_tasks,
                len(results) / total_tasks * 100,
            )

        logger.info(
            "批量搜索完成: 成功={}, 失败={}, 总计={}",
            self.stats.success,
            self.stats.failed,
            self.stats.total,
        )

        if self.stats.errors:
            logger.warning("错误摘要: {}", self.stats.errors)

        return results

    async def run_single(self, engine: BaseSearchEngine, keyword: str) -> SearchResult:
        """单引擎单关键词搜索（用于测试）"""
        result = await engine.search(keyword)
        self.stats.record(
            success=result.error is None,
            engine=engine.name,
            error=result.error or "",
        )
        return result
