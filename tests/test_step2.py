"""Step 2 经营范围获取 测试"""

from __future__ import annotations

from unittest.mock import MagicMock

from geo_checkup.models import CompanyInfo
from geo_checkup.steps.step2_scope import fetch_business_scope


def test_fetch_business_scope(sample_company):
    """测试经营范围获取 - mock LLM 返回"""
    from unittest.mock import patch

    mock_return = {
        "company_name": "宁夏摘星人工智能科技有限公司",
        "business_scope": "人工智能技术开发、技术咨询、技术服务；软件开发。",
    }

    with patch("geo_checkup.steps.step2_scope.DeepSeekClient") as MockClient:
        mock_instance = MagicMock()
        mock_instance.call_json.return_value = mock_return
        MockClient.return_value = mock_instance

        company = CompanyInfo(name="宁夏摘星人工智能科技有限公司")
        result = fetch_business_scope(company)

        assert result.name == "宁夏摘星人工智能科技有限公司"
        assert "人工智能" in result.business_scope
        mock_instance.call_json.assert_called_once()
