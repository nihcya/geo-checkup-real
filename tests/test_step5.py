"""Step 5 多维度分析 测试"""

from __future__ import annotations

from unittest.mock import MagicMock

from geo_checkup.steps.step5_analyze import analyze_results


def test_analyze_results(sample_company, sample_keywords):
    """测试多维度分析 - mock LLM 返回"""
    from unittest.mock import patch

    mock_return = {
        "engine_scores": [
            {
                "engine": "DeepSeek",
                "dimensions": {
                    "exposure": 90, "quality": 85, "ranking": 95,
                    "coverage": 88, "competition": 80, "citation": 75,
                    "total": 87,
                },
                "brief": "表现优秀",
            },
            {
                "engine": "豆包",
                "dimensions": {
                    "exposure": 70, "quality": 65, "ranking": 60,
                    "coverage": 55, "competition": 50, "citation": 40,
                    "total": 60,
                },
                "brief": "表现一般",
            },
        ],
        "summary": "整体曝光情况良好，DeepSeek 表现最优。",
    }

    with patch("geo_checkup.steps.step5_analyze.DeepSeekClient") as MockClient:
        mock_instance = MagicMock()
        mock_instance.call_json.return_value = mock_return
        MockClient.return_value = mock_instance

        # 使用空列表作为搜索结果（Step 5 依赖 LLM 分析而非原始结果格式）
        scores, summary = analyze_results(sample_company, sample_keywords, [])

        assert len(scores) == 2
        assert scores[0].engine == "DeepSeek"
        assert scores[0].dimensions.total == 87
        assert "良好" in summary
