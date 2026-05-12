"""Step 3: 基于经营范围生成三类搜索关键词"""

from __future__ import annotations

from loguru import logger

from geo_checkup.llm.deepseek import DeepSeekClient
from geo_checkup.models import CompanyInfo, Keyword, KeywordGroup, SearchIntent
from geo_checkup.prompts.keywords import KEYWORDS_SYSTEM, KEYWORDS_PROMPT


def generate_keywords(company: CompanyInfo) -> KeywordGroup:
    """调用 DeepSeek API 生成三类搜索关键词

    Args:
        company: 包含经营范围的 CompanyInfo

    Returns:
        KeywordGroup 包含三类关键词
    """
    logger.info("[Step 3] 生成搜索关键词: {}", company.name)

    client = DeepSeekClient()
    prompt = KEYWORDS_PROMPT.format(
        company_name=company.name,
        business_scope=company.business_scope,
    )
    result = client.call_json(prompt, system=KEYWORDS_SYSTEM)

    # 解析三类关键词
    strong_purpose = [
        Keyword(keyword=item["keyword"], intent=SearchIntent.STRONG_PURPOSE)
        for item in result.get("strong_purpose", [])
    ]
    weak_fuzzy = [
        Keyword(keyword=item["keyword"], intent=SearchIntent.WEAK_FUZZY)
        for item in result.get("weak_fuzzy", [])
    ]
    professional = [
        Keyword(keyword=item["keyword"], intent=SearchIntent.PROFESSIONAL)
        for item in result.get("professional", [])
    ]

    group = KeywordGroup(
        strong_purpose=strong_purpose,
        weak_fuzzy=weak_fuzzy,
        professional=professional,
    )

    logger.info(
        "[Step 3] 关键词生成完成: 强目的性={}, 弱需求={}, 专业领域={}, 共计={}",
        len(strong_purpose), len(weak_fuzzy), len(professional),
        len(group.all_keywords),
    )
    return group
