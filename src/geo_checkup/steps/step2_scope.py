"""Step 2: 通过 DeepSeek 获取企业经营范围"""

from __future__ import annotations

from loguru import logger

from geo_checkup.llm.deepseek import DeepSeekClient
from geo_checkup.models import CompanyInfo
from geo_checkup.prompts.scope import SCOPE_SYSTEM, SCOPE_PROMPT


def fetch_business_scope(company: CompanyInfo) -> CompanyInfo:
    """调用 DeepSeek API 获取企业经营范围

    Args:
        company: 包含标准化名称的 CompanyInfo

    Returns:
        填充了 business_scope 的 CompanyInfo
    """
    logger.info("[Step 2] 获取经营范围: {}", company.name)

    client = DeepSeekClient()
    prompt = SCOPE_PROMPT.format(company_name=company.name)
    result = client.call_json(prompt, system=SCOPE_SYSTEM)

    company_name = result.get("company_name", company.name)
    business_scope = result.get("business_scope", "")

    logger.info(
        "[Step 2] 经营范围获取完成: {} ({}字)",
        company_name, len(business_scope),
    )

    return CompanyInfo(
        name=company_name,
        business_scope=business_scope,
    )
