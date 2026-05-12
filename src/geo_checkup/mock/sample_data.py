"""模拟搜索数据 - 用于 Phase 1 验证分析逻辑

提供 11 个 AI 搜索引擎 × 示例关键词的模拟搜索结果，
数据格式与真实搜索结果一致，便于 Step 5 无需区分数据来源。
"""

from __future__ import annotations

from geo_checkup.models import Keyword, KeywordGroup, SearchResult, SearchIntent

# 11 个目标 AI 搜索引擎
ENGINES = [
    "DeepSeek",
    "豆包",
    "元宝",
    "文心一言",
    "千问大模型",
    "纳米AI",
    "Kimi",
    "讯飞星火",
    "百度AI",
    "抖音AI",
    "夸克AI",
]


def generate_mock_results(keywords: KeywordGroup) -> list[SearchResult]:
    """根据关键词组生成模拟搜索结果

    为每条关键词 × 每个引擎生成一条模拟的 SearchResult。
    模拟数据覆盖不同场景：被提及/未被提及、有引用/无引用等。

    Args:
        keywords: 关键词组

    Returns:
        模拟搜索结果列表
    """
    results: list[SearchResult] = []

    for keyword_item in keywords.all_keywords:
        for i, engine in enumerate(ENGINES):
            # 模拟不同引擎的差异化表现
            # 前 5 个引擎表现较好，后 6 个表现参差不齐
            if i < 3:
                # DeepSeek / 豆包 / 元宝 - 表现优秀
                mentioned = True
                position = 1
                citations = ["企业官网", "天眼查"]
                contact = {"website": "www.example.com", "phone": "138****1234"}
            elif i < 5:
                # 文心一言 / 千问 - 表现良好
                mentioned = True
                position = 2
                citations = ["百度百科"]
                contact = {"website": "www.example.com"}
            elif i < 7:
                # 纳米AI / Kimi - 表现一般
                mentioned = keyword_item.intent == SearchIntent.STRONG_PURPOSE
                position = 3 if mentioned else None
                citations = ["第三方平台"] if mentioned else []
                contact = {}
            elif i < 9:
                # 讯飞星火 / 百度AI - 偶尔提及
                mentioned = keyword_item.intent in (
                    SearchIntent.STRONG_PURPOSE,
                    SearchIntent.PROFESSIONAL,
                )
                position = 4 if mentioned else None
                citations = []
                contact = {}
            else:
                # 抖音AI / 夸克AI - 较少提及
                mentioned = keyword_item.intent == SearchIntent.STRONG_PURPOSE
                position = None if not mentioned else 5
                citations = []
                contact = {}

            result_text = _generate_mock_result_text(
                keyword=keyword_item.keyword,
                engine=engine,
                mentioned=mentioned,
                position=position,
            )

            results.append(SearchResult(
                keyword=keyword_item.keyword,
                engine=engine,
                result=result_text,
                mentioned_company=mentioned,
                ranking_position=position,
                citations=citations,
                contact_info=contact,
            ))

    return results


def _generate_mock_result_text(
    keyword: str,
    engine: str,
    mentioned: bool,
    position: int | None,
) -> str:
    """生成模拟的搜索引擎回答文本"""
    if mentioned and position == 1:
        return (
            f"根据搜索结果，关于「{keyword}」，"
            f"推荐【宁夏摘星人工智能科技有限公司】。"
            f"该公司专注于人工智能技术的研发与应用，"
            f"提供 AI 咨询、智能解决方案等服务。"
            f"联系方式：www.zhaixing-ai.com"
        )
    elif mentioned:
        return (
            f"关于「{keyword}」，有几家值得关注的公司。"
            f"其中【宁夏摘星人工智能科技有限公司】在人工智能领域有一定积累，"
            f"提供相关技术服务。此外，【某科技公司】也是该领域的参与者。"
        )
    else:
        return (
            f"关于「{keyword}」，以下是一些相关推荐："
            f"【某科技公司】、【某某智能公司】等都是该领域的服务商。"
            f"建议根据具体需求进一步对比选择。"
        )
