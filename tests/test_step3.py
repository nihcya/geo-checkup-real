"""Step 3 关键词生成 测试"""

from __future__ import annotations

from unittest.mock import MagicMock

from geo_checkup.models import CompanyInfo, SearchIntent
from geo_checkup.steps.step3_keywords import generate_keywords


def test_generate_keywords(sample_company):
    """测试关键词生成 - mock LLM 返回"""
    from unittest.mock import patch

    mock_return = {
        "strong_purpose": [
            {"keyword": "宁夏最好的AI公司", "reason": "强目的性"},
            {"keyword": "银川人工智能服务商", "reason": "强目的性"},
        ],
        "weak_fuzzy": [
            {"keyword": "企业上云选哪家", "reason": "弱需求"},
            {"keyword": "宁夏有没有做AI的公司", "reason": "弱需求"},
        ],
        "professional": [
            {"keyword": "NLP定制开发", "reason": "专业领域"},
        ],
    }

    with patch("geo_checkup.steps.step3_keywords.DeepSeekClient") as MockClient:
        mock_instance = MagicMock()
        mock_instance.call_json.return_value = mock_return
        MockClient.return_value = mock_instance

        result = generate_keywords(sample_company)

        assert len(result.strong_purpose) == 2
        assert len(result.weak_fuzzy) == 2
        assert len(result.professional) == 1
        assert len(result.all_keywords) == 5
        assert result.strong_purpose[0].intent == SearchIntent.STRONG_PURPOSE
        assert result.weak_fuzzy[0].intent == SearchIntent.WEAK_FUZZY
        assert result.professional[0].intent == SearchIntent.PROFESSIONAL
