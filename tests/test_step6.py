"""Step 6 报告生成 测试"""

from __future__ import annotations

import re
from pathlib import Path

from geo_checkup.steps.step6_report import generate_report


def test_generate_report(sample_company, sample_keywords, sample_engine_scores, tmp_path):
    """测试报告生成 - 验证输出格式"""
    from unittest.mock import patch

    summary = "这是一段测试分析总结。"
    mock_output = tmp_path / "output"
    mock_output.mkdir()

    with patch("geo_checkup.steps.step6_report.get_output_dir", return_value=mock_output):
        report_path = generate_report(
            sample_company, sample_keywords, sample_engine_scores, summary
        )

    # 验证文件存在
    assert report_path.exists()
    content = report_path.read_text(encoding="utf-8")

    # 验证关键内容
    assert "# GEO 企业体检报告" in content
    assert sample_company.name in content
    assert sample_company.business_scope in content
    assert summary in content
    assert "DeepSeek" in content
    assert "豆包" in content

    # 验证 Markdown 结构
    assert "## 企业经营范围" in content
    assert "## 搜索关键词矩阵" in content
    assert "## AI 搜索引擎曝光评分" in content
    assert "## 分析总结" in content

    # 验证 section 锚点（供 Phase 2 PDF 转换使用）
    assert "<!-- section:header -->" in content
    assert "<!-- section:summary -->" in content

    # 验证 GFM 表格格式
    assert "| 排名 |" in content
    assert "---" in content
