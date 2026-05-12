"""Step 4: 模拟搜索结果填充（Phase 1 占位）

Phase 2 将替换为真实的 Playwright 浏览器自动化搜索。
"""

from __future__ import annotations

from loguru import logger

from geo_checkup.mock.sample_data import generate_mock_results
from geo_checkup.models import KeywordGroup, SearchResult


def mock_search(keywords: KeywordGroup) -> list[SearchResult]:
    """生成模拟搜索结果

    Args:
        keywords: 关键词组

    Returns:
        模拟的搜索结果列表（11 引擎 × N 关键词）
    """
    results = generate_mock_results(keywords)
    logger.info(
        "[Step 4] 模拟搜索完成: {} 引擎 x {} 关键词 = {} 条结果",
        len(set(r.engine for r in results)),
        len(keywords.all_keywords),
        len(results),
    )
    return results
