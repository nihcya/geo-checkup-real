"""Step 5: 多维度分析评分"""

from __future__ import annotations

from loguru import logger

from geo_checkup.llm.deepseek import DeepSeekClient
from geo_checkup.models import (
    CompanyInfo,
    DimensionScore,
    EngineScore,
    KeywordGroup,
    SearchResult,
)
from geo_checkup.prompts.analysis import ANALYSIS_SYSTEM, ANALYSIS_PROMPT


def analyze_results(
    company: CompanyInfo,
    keywords: KeywordGroup,
    search_results: list[SearchResult],
) -> tuple[list[EngineScore], str]:
    """调用 DeepSeek API 对搜索结果进行多维度分析评分

    Args:
        company: 企业信息
        keywords: 关键词组
        search_results: 搜索结果列表

    Returns:
        (引擎评分列表, 分析总结文本)
    """
    logger.info("[Step 5] 开始多维度分析: {}", company.name)

    client = DeepSeekClient()

    # 格式化关键词文本
    keywords_text = "\n".join(
        f"- [{kw.intent.value}] {kw.keyword}"
        for kw in keywords.all_keywords
    )

    # 格式化搜索结果文本
    results_parts: list[str] = []
    for r in search_results:
        results_parts.append(
            f"**引擎**: {r.engine}\n"
            f"**关键词**: {r.keyword}\n"
            f"**结果**: {r.result}\n"
            f"**提及企业**: {'是' if r.mentioned_company else '否'}"
            + (f"（第{r.ranking_position}条）" if r.ranking_position else "")
            + (f"\n**引用来源**: {', '.join(r.citations)}" if r.citations else "")
            + (f"\n**联系方式**: {r.contact_info}" if r.contact_info else "")
        )
    results_text = "\n\n---\n\n".join(results_parts)

    prompt = ANALYSIS_PROMPT.format(
        company_name=company.name,
        business_scope=company.business_scope,
        keywords_text=keywords_text,
        results_text=results_text,
    )

    result = client.call_json(prompt, system=ANALYSIS_SYSTEM)

    # 解析引擎评分
    engine_scores: list[EngineScore] = []
    for item in result.get("engine_scores", []):
        dims_data = item.get("dimensions", {})
        dimensions = DimensionScore(
            exposure=dims_data.get("exposure", 0),
            quality=dims_data.get("quality", 0),
            ranking=dims_data.get("ranking", 0),
            coverage=dims_data.get("coverage", 0),
            competition=dims_data.get("competition", 0),
            citation=dims_data.get("citation", 0),
            total=dims_data.get("total", 0),
        )
        engine_scores.append(EngineScore(
            engine=item.get("engine", "未知"),
            dimensions=dimensions,
        ))

    summary = result.get("summary", "分析完成，暂无总结。")

    logger.info(
        "[Step 5] 分析完成: {} 个引擎已评分, 总结 {} 字",
        len(engine_scores), len(summary),
    )
    return engine_scores, summary
