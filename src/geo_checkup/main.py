"""GEO 企业体检工作流 - CLI 入口 + 管道编排"""

from __future__ import annotations

import sys
from pathlib import Path

from loguru import logger


def setup_logging(level: str = "INFO") -> None:
    """配置 loguru 日志"""
    logger.remove()
    logger.add(
        sys.stderr,
        level=level,
        format=(
            "<green>{time:HH:mm:ss}</green> | "
            "<level>{level:<8}</level> | "
            "<cyan>{message}</cyan>"
        ),
    )


def run_pipeline(
    company_name: str,
    *,
    mode: str = "mock",
    engine_ids: list[str] | None = None,
    headless: bool | None = None,
    concurrent: int = 3,
    formats: list[str] | None = None,
) -> dict[str, Path]:
    """执行完整的 GEO 企业体检管道

    Step 1 → Step 2 → Step 3 → Step 4 → Step 5 → Step 6

    Args:
        company_name: 企业名称
        mode: 搜索模式，"mock"（模拟）或 "real"（真实 Playwright）
        engine_ids: 要使用的引擎 ID 列表，None 则使用全部
        headless: 是否无头模式，None 则从配置读取
        concurrent: 最大并发搜索数
        formats: 输出格式 ["md", "html", "pdf"]，None = ["md", "html", "pdf"]

    Returns:
        {format: path} 字典，包含所有生成的报告文件路径
    """
    from geo_checkup import __version__
    from geo_checkup.config import get_settings
    from geo_checkup.utils.browser import set_headless_override

    settings = get_settings()

    # 设置 headless 覆盖（browser 模块会优先使用这个值）
    set_headless_override(headless)

    setup_logging(settings.log_level)

    logger.info("=" * 56)
    logger.info("GEO 企业体检工作流 v{}", __version__)
    logger.info("目标企业: {}", company_name)
    logger.info("搜索模式: {}", mode.upper())
    if mode == "real":
        from geo_checkup.engines import (
            DEFAULT_REAL_ENGINES, FREE_ENGINES, LOGIN_REQUIRED,
            CAPTCHA_BLOCKED, ENGINE_NAMES,
        )
        effective_engines = engine_ids or DEFAULT_REAL_ENGINES
        logger.info("引擎列表: {}", [ENGINE_NAMES.get(e, e) for e in effective_engines])
        if not engine_ids:
            logger.info(
                "提示: 默认使用免登录引擎。如需更多引擎，使用 --engines 指定 "
                "(需登录: {})，配合 --no-headless 手动登录",
                [ENGINE_NAMES.get(e, e) for e in LOGIN_REQUIRED],
            )
    logger.info("=" * 56)

    # Step 1: 名称标准化
    from geo_checkup.steps.step1_normalize import normalize_company_name
    company = normalize_company_name(company_name)
    logger.info("[Step 1] 企业名称: {}", company.name)

    # Step 2: 获取经营范围
    from geo_checkup.steps.step2_scope import fetch_business_scope
    company = fetch_business_scope(company)
    if company.business_scope:
        logger.info("[Step 2] 经营范围: {}...", company.business_scope[:50])
    else:
        logger.warning("[Step 2] 未获取到经营范围（可能未设置 API Key）")

    # Step 3: 生成搜索关键词
    from geo_checkup.steps.step3_keywords import generate_keywords
    keywords = generate_keywords(company)
    kw_list = keywords.all_keywords
    logger.info(
        "[Step 3] 生成 {} 个关键词（强目的={}, 弱需求={}, 专业={}）",
        len(kw_list),
        len(keywords.strong_purpose),
        len(keywords.weak_fuzzy),
        len(keywords.professional),
    )

    # Step 4: 搜索（mock 或 real）
    if mode == "real":
        from geo_checkup.steps.step4_real_search import real_search_sync
        effective_engine_ids = engine_ids or DEFAULT_REAL_ENGINES if mode == "real" else None
        search_results = real_search_sync(
            keywords,
            engine_ids=effective_engine_ids,
            concurrent=concurrent,
        )
    else:
        from geo_checkup.steps.step4_mock_search import mock_search
        search_results = mock_search(keywords)

    # 统计提及率
    mentioned = sum(1 for r in search_results if r.mentioned_company)
    total = len(search_results)
    logger.info(
        "[Step 4] 搜索完成: {} 条结果（提及率 {:.1f}%）",
        total,
        mentioned / total * 100 if total else 0,
    )

    # Step 5: 多维度分析评分
    from geo_checkup.steps.step5_analyze import analyze_results
    engine_scores, summary = analyze_results(company, keywords, search_results)
    logger.info("[Step 5] 分析完成: {} 个引擎评分", len(engine_scores))

    # Step 6: 生成报告（支持 Markdown + HTML + PDF）
    from geo_checkup.steps.step6_report import generate_all_reports
    report_files = generate_all_reports(
        company, keywords, engine_scores, summary,
        formats=formats, headless=headless, mode=mode,
    )

    logger.info("=" * 56)
    logger.info("体检完成! 报告文件:")
    for fmt, path in report_files.items():
        logger.info("  {}: {}", fmt.upper(), path)
    logger.info("=" * 56)

    return report_files


def cli() -> None:
    """CLI 入口点"""
    import argparse
    from geo_checkup import __version__
    from geo_checkup.engines import ENGINE_NAMES

    parser = argparse.ArgumentParser(
        description="GEO 企业体检工作流 - AI 搜索曝光分析工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "\n支持的引擎 (--engines):\n"
            + "  doubao  豆包 (无需登录)\n"
            + "  kimi    Kimi (无需登录)\n"
            + "  deepseek  DeepSeek (需登录)\n"
            + "  yuanbao  元宝 (需登录)\n"
            + "  yiyan   文心一言 (需登录)\n"
            + "  qianwen 千问大模型 (需登录)\n"
            + "  nami    纳米AI (需登录)\n"
            + "  xinghuo 讯飞星火 (需登录)\n"
            + "  baidu_ai 百度AI\n"
            + "  douyin  抖音AI (需登录)\n"
            + "  quark   夸克AI\n"
            +             "\n示例:\n"
            + "  geo-checkup \"宁夏摘星人工智能科技有限公司\"\n"
            + "  geo-checkup \"宁夏摘星\" --mode real --engines doubao kimi\n"
            + "  geo-checkup \"测试公司\" --mode real --engines doubao --no-headless\n"
            + "  geo-checkup \"测试公司\" --mode real --engines doubao kimi --format md html\n"
            + "  geo-checkup \"测试公司\" --mode real --format pdf --no-headless\n"
        ),
    )
    parser.add_argument(
        "company",
        help="企业名称",
    )
    parser.add_argument(
        "--mode",
        choices=["mock", "real"],
        default="mock",
        help="搜索模式: mock=模拟数据（默认），real=真实 Playwright 搜索",
    )
    parser.add_argument(
        "--engines",
        nargs="+",
        metavar="ENGINE_ID",
        help=(
            "使用的引擎 ID（仅 real 模式）。"
            "不指定则使用全部已实现引擎。"
            "已实现（无需登录）: doubao kimi"
        ),
    )
    parser.add_argument(
        "--no-headless",
        action="store_true",
        help="显示浏览器窗口（调试模式）",
    )
    parser.add_argument(
        "--concurrent",
        type=int,
        default=2,
        metavar="N",
        help="最大并发搜索数（默认 2，建议不超过 3）",
    )
    parser.add_argument(
        "--format",
        nargs="+",
        choices=["md", "html", "pdf", "all"],
        default=["md", "html", "pdf"],
        metavar="FORMAT",
        help="报告输出格式（默认 md html pdf）: md=Markdown, html=HTML, pdf=PDF, all=全部格式",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"geo-checkup {__version__}",
    )

    args = parser.parse_args()

    # headless 逻辑
    headless: bool | None = None
    if args.no_headless:
        headless = False

    try:
        report_files = run_pipeline(
            args.company,
            mode=args.mode,
            engine_ids=args.engines,
            headless=headless,
            concurrent=args.concurrent,
            formats=args.format,
        )
        print("\n报告已生成:")
        for fmt, path in report_files.items():
            print(f"  [{fmt.upper()}] {path}")
    except KeyboardInterrupt:
        print("\n已取消")
        sys.exit(1)
    except Exception as e:
        logger.exception("体检失败")
        print(f"\n错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    cli()
