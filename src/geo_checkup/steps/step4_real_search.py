"""Step 4: Playwright 真实搜索（Phase 2）

使用 Playwright 浏览器自动化，在真实 AI 搜索引擎中执行搜索。
支持 11 个引擎，支持 --mode real --engines 切换。
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from loguru import logger

from geo_checkup.config import get_settings
from geo_checkup.engines import (
    ENGINE_NAMES,
    ENGINE_REGISTRY,
    SearchOrchestrator,
    DEFAULT_REAL_ENGINES,
)
from geo_checkup.models import KeywordGroup, SearchResult
from geo_checkup.utils import browser as bw

if TYPE_CHECKING:
    from geo_checkup.engines.base import BaseSearchEngine


async def real_search(
    keywords: KeywordGroup,
    engine_ids: list[str] | None = None,
    concurrent: int = 3,
) -> list[SearchResult]:
    """使用 Playwright 执行真实搜索

    Args:
        keywords: 关键词组
        engine_ids: 要使用的引擎 ID 列表，None 则使用全部
        concurrent: 最大并发数

    Returns:
        所有 (engine, keyword) 组合的搜索结果
    """
    settings = get_settings()

    # 设置 headless 覆盖（如果传入了 headless 参数）
    # 注意：headless 是在 run_pipeline 中通过 CLI 参数传入的
    # 但这里没有直接访问，需要在 orchestrator 层面处理
    # 已通过 bw.set_headless_override() 在 main.py 中设置

    # 确定要使用的引擎（默认只使用免登录引擎）
    if engine_ids is None:
        engine_ids = DEFAULT_REAL_ENGINES

    # 实例化引擎
    engines: list[BaseSearchEngine] = []
    skipped: list[str] = []

    for eid in engine_ids:
        cls = ENGINE_REGISTRY.get(eid)
        if cls is None:
            logger.warning("未知引擎 ID: {}", eid)
            skipped.append(eid)
            continue

        try:
            engine = cls()
            engines.append(engine)
        except Exception as e:
            logger.error("引擎 {} 实例化失败: {}", eid, e)
            skipped.append(eid)

    if not engines:
        logger.error("没有可用的引擎")
        return []

    if skipped:
        logger.warning("跳过以下引擎: {}", skipped)

    engine_names = [e.name for e in engines]
    logger.info(
        "[Step 4] 真实搜索启动: {} 个引擎 x {} 关键词 = {} 次搜索",
        len(engines),
        len(keywords.all_keywords),
        len(engines) * len(keywords.all_keywords),
    )
    logger.info("引擎列表: {}", engine_names)

    # 构建编排器
    orchestrator = SearchOrchestrator(engines=engines, concurrent=concurrent)

    # 执行搜索
    all_keywords = [kw.keyword for kw in keywords.all_keywords]

    try:
        results = await orchestrator.run_all(all_keywords)
    finally:
        # 关闭浏览器
        await bw.close_browser()

    # 打印统计
    stats = orchestrator.stats
    logger.info(
        "[Step 4] 搜索完成: 成功={}, 失败={}, 总计={}",
        stats.success,
        stats.failed,
        stats.total,
    )

    return results


def real_search_sync(
    keywords: KeywordGroup,
    engine_ids: list[str] | None = None,
    concurrent: int = 3,
) -> list[SearchResult]:
    """real_search 的同步封装（供 CLI 同步管道调用）"""
    return asyncio.run(
        real_search(keywords, engine_ids=engine_ids, concurrent=concurrent)
    )
