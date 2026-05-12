"""Step 1 名称标准化 测试"""

from __future__ import annotations

from geo_checkup.steps.step1_normalize import normalize_company_name


class TestNormalizeCompanyName:
    def test_basic(self):
        result = normalize_company_name("宁夏摘星人工智能科技有限公司")
        assert result.name == "宁夏摘星人工智能科技有限公司"
        assert result.business_scope == ""

    def test_strip_whitespace(self):
        result = normalize_company_name("  测试公司  ")
        assert result.name == "测试公司"

    def test_fullwidth_space(self):
        result = normalize_company_name("测试\u3000公司")
        assert result.name == "测试 公司"

    def test_merge_spaces(self):
        result = normalize_company_name("测试  公司")
        assert result.name == "测试 公司"

    def test_brackets(self):
        result = normalize_company_name("《测试公司》")
        assert result.name == "测试公司"

    def test_quotes(self):
        result = normalize_company_name("\u201c测试公司\u201d")
        assert result.name == "测试公司"

    def test_tab(self):
        result = normalize_company_name("测试\t公司")
        assert result.name == "测试 公司"

    def test_combined(self):
        result = normalize_company_name("  《\u201c测试公司\u201d》  ")
        assert result.name == "测试公司"
