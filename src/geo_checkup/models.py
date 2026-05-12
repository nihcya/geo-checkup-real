"""核心数据模型 - Pydantic v2 定义所有业务数据结构"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


# ============================================================
# Step 1-2: 企业信息
# ============================================================

class CompanyInfo(BaseModel):
    """企业基本信息"""

    name: str = Field(description="标准化企业名称")
    business_scope: str = Field(default="", description="经营范围")


# ============================================================
# Step 3: 搜索关键词
# ============================================================

class SearchIntent(str, Enum):
    """搜索意图类型"""
    STRONG_PURPOSE = "强目的性"          # 如 "XX城市最好的软件开发公司"
    WEAK_FUZZY = "弱需求+模糊匹配"       # 如 "企业上云选哪家"
    PROFESSIONAL = "专业领域"            # 如 "massive MIMO beamforming solution"


class Keyword(BaseModel):
    """单条搜索关键词"""

    keyword: str = Field(description="关键词文本")
    intent: SearchIntent = Field(description="搜索意图分类")


class KeywordGroup(BaseModel):
    """关键词组 - 三类搜索意图各一组"""

    strong_purpose: list[Keyword] = Field(default_factory=list, description="强目的性关键词")
    weak_fuzzy: list[Keyword] = Field(default_factory=list, description="弱需求+模糊匹配关键词")
    professional: list[Keyword] = Field(default_factory=list, description="专业领域关键词")

    @property
    def all_keywords(self) -> list[Keyword]:
        """合并为扁平列表"""
        return self.strong_purpose + self.weak_fuzzy + self.professional


# ============================================================
# Step 4: 搜索结果
# ============================================================

class SearchResult(BaseModel):
    """单个搜索引擎的单条搜索结果"""

    keyword: str = Field(description="搜索关键词")
    engine: str = Field(description="搜索引擎名称")
    result: str = Field(description="完整回答文本")
    mentioned_company: bool = Field(default=False, description="是否提及目标企业")
    ranking_position: int | None = Field(default=None, description="首次提及位置，从1开始")
    citations: list[str] = Field(default_factory=list, description="引用来源列表")
    contact_info: dict[str, str] = Field(default_factory=dict, description="联系方式 {phone/website/address: value}")
    # Phase 2 新增字段
    error: str | None = Field(default=None, description="搜索错误信息")
    raw_html: str | None = Field(default=None, description="原始 HTML（供调试用）")


# ============================================================
# Step 5: 分析评分
# ============================================================

class DimensionScore(BaseModel):
    """六维度评分"""

    exposure: float = Field(default=0, ge=0, le=100, description="曝光度：是否被提及及提及深度")
    quality: float = Field(default=0, ge=0, le=100, description="提及质量：描述的准确性")
    ranking: float = Field(default=0, ge=0, le=100, description="排名位置：首次提及的位置")
    coverage: float = Field(default=0, ge=0, le=100, description="场景覆盖：被提及的搜索意图类型数")
    competition: float = Field(default=0, ge=0, le=100, description="竞品对比：是否有竞品同时被提及")
    citation: float = Field(default=0, ge=0, le=100, description="引用来源：是否引用权威平台")
    total: float = Field(default=0, ge=0, le=100, description="加权总分（满分100）")


class EngineScore(BaseModel):
    """单个引擎的综合评分"""

    engine: str = Field(description="搜索引擎名称")
    dimensions: DimensionScore = Field(description="六维度分项评分")


# ============================================================
# Step 6: 报告数据
# ============================================================

class ReportData(BaseModel):
    """完整的报告数据"""

    company: CompanyInfo = Field(description="企业信息")
    keywords: KeywordGroup = Field(description="搜索关键词组")
    search_results: list[SearchResult] = Field(default_factory=list, description="所有搜索结果")
    engine_scores: list[EngineScore] = Field(default_factory=list, description="各引擎评分")
    summary: str = Field(default="", description="AI 生成的分析总结")
