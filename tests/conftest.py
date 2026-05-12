"""pytest 公共 fixtures - mock LLM 响应等"""

from __future__ import annotations

from unittest.mock import patch

import pytest


@pytest.fixture
def sample_company():
    """示例企业信息"""
    from geo_checkup.models import CompanyInfo
    return CompanyInfo(
        name="宁夏摘星人工智能科技有限公司",
        business_scope="人工智能技术开发、技术咨询、技术服务；软件开发；信息系统集成服务；智能控制系统集成；数据处理和存储支持服务。",
    )


@pytest.fixture
def sample_keywords():
    """示例关键词组"""
    from geo_checkup.models import Keyword, KeywordGroup, SearchIntent
    return KeywordGroup(
        strong_purpose=[
            Keyword(keyword="宁夏最好的AI公司", intent=SearchIntent.STRONG_PURPOSE),
            Keyword(keyword="银川人工智能解决方案供应商", intent=SearchIntent.STRONG_PURPOSE),
        ],
        weak_fuzzy=[
            Keyword(keyword="企业想引入AI技术找谁", intent=SearchIntent.WEAK_FUZZY),
            Keyword(keyword="宁夏有没有做AI的公司", intent=SearchIntent.WEAK_FUZZY),
        ],
        professional=[
            Keyword(keyword="NLP自然语言处理定制开发", intent=SearchIntent.PROFESSIONAL),
            Keyword(keyword="大模型私有化部署服务商", intent=SearchIntent.PROFESSIONAL),
        ],
    )


@pytest.fixture
def sample_engine_scores():
    """示例引擎评分"""
    from geo_checkup.models import DimensionScore, EngineScore
    return [
        EngineScore(
            engine="DeepSeek",
            dimensions=DimensionScore(
                exposure=90, quality=85, ranking=95,
                coverage=88, competition=80, citation=75,
                total=87,
            ),
        ),
        EngineScore(
            engine="豆包",
            dimensions=DimensionScore(
                exposure=80, quality=75, ranking=70,
                coverage=70, competition=65, citation=60,
                total=73,
            ),
        ),
    ]


@pytest.fixture
def mock_deepseek_call():
    """mock DeepSeek API 的 call_json 方法"""
    with patch("geo_checkup.steps.step2_scope.DeepSeekClient") as MockClient, \
         patch("geo_checkup.steps.step3_keywords.DeepSeekClient") as MockClient2, \
         patch("geo_checkup.steps.step5_analyze.DeepSeekClient") as MockClient3:
        yield MockClient, MockClient2, MockClient3
