"""Step 6: 生成诊断报告（Markdown + HTML + PDF）

Phase 2 升级：
- Markdown 报告：保留可编辑版本
- HTML 报告：专业排版，用于 PDF 导出
- PDF 报告：使用 Playwright 渲染 HTML 并导出

支持三种输出格式：--format md|html|pdf|all
"""

from __future__ import annotations

import asyncio
import re
import sys
from datetime import datetime
from pathlib import Path

import playwright.async_api as pw
from jinja2 import Environment, FileSystemLoader
from loguru import logger

from geo_checkup.config import get_output_dir, get_settings


# ============================================================
# 报告生成（Markdown）
# ============================================================

def generate_report(
    company,
    keywords,
    engine_scores: list,
    summary: str,
    mode: str = "mock",
) -> Path:
    """使用 Jinja2 模板生成 Markdown 报告

    Args:
        company: 企业信息
        keywords: 关键词组
        engine_scores: 引擎评分列表
        summary: 分析总结
        mode: 搜索模式 "mock" 或 "real"

    Returns:
        生成的 Markdown 报告文件路径
    """
    logger.info("[Step 6] 生成 Markdown 报告")

    # 按总分降序排列
    sorted_scores = sorted(
        engine_scores,
        key=lambda s: s.dimensions.total,
        reverse=True,
    )

    # 渲染模板
    templates_dir = Path(__file__).parent.parent / "templates"
    env = Environment(
        loader=FileSystemLoader(str(templates_dir)),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    template = env.get_template("report.md.j2")

    content = template.render(
        company=company,
        keywords=keywords,
        engine_scores=engine_scores,
        sorted_scores=sorted_scores,
        summary=summary,
        mode=mode,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
    )

    # 写入文件
    output_dir = get_output_dir()
    safe_name = _safe_filename(company.name)
    report_path = output_dir / f"{safe_name}_体检报告.md"

    report_path.write_text(content, encoding="utf-8")
    logger.info("[Step 6] Markdown 报告已生成: {}", report_path)

    return report_path


# ============================================================
# 报告生成（HTML）
# ============================================================

def generate_html_report(
    company,
    keywords,
    engine_scores: list,
    summary: str,
    mode: str = "mock",
) -> Path:
    """使用 Jinja2 模板生成 HTML 报告

    Args:
        company: 企业信息
        keywords: 关键词组
        engine_scores: 引擎评分列表
        summary: 分析总结
        mode: 搜索模式 "mock" 或 "real"

    Returns:
        生成的 HTML 报告文件路径
    """
    logger.info("[Step 6] 生成 HTML 报告")

    # 按总分降序排列
    sorted_scores = sorted(
        engine_scores,
        key=lambda s: s.dimensions.total,
        reverse=True,
    )

    # 渲染模板
    templates_dir = Path(__file__).parent.parent / "templates"
    env = Environment(
        loader=FileSystemLoader(str(templates_dir)),
        trim_blocks=True,
        lstrip_blocks=True,
        autoescape=False,  # HTML 模板不需要自动转义
    )
    template = env.get_template("report.html.j2")

    content = template.render(
        company=company,
        keywords=keywords,
        engine_scores=engine_scores,
        sorted_scores=sorted_scores,
        summary=summary,
        mode=mode,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
    )

    # 写入文件
    output_dir = get_output_dir()
    safe_name = _safe_filename(company.name)
    html_path = output_dir / f"{safe_name}_体检报告.html"

    html_path.write_text(content, encoding="utf-8")
    logger.info("[Step 6] HTML 报告已生成: {}", html_path)

    return html_path


# ============================================================
# PDF 导出（Playwright）
# ============================================================

async def _export_pdf_async(
    html_path: Path,
    pdf_path: Path,
    *,
    headless: bool | None = None,
) -> Path:
    """使用 Playwright 将 HTML 渲染为 PDF

    Args:
        html_path: HTML 文件路径
        pdf_path: 目标 PDF 文件路径
        headless: 是否无头模式，None 则从配置读取

    Returns:
        生成的 PDF 文件路径
    """
    logger.info("[Step 6] Playwright 正在渲染 PDF（headless={})...", headless)

    settings = get_settings()
    if headless is None:
        headless = settings.playwright_headless

    async with pw.async_playwright() as p:
        browser = await p.chromium.launch(
            headless=headless,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--disable-dev-shm-usage",
                "--no-sandbox",
            ],
        )

        page = await browser.new_page(
            viewport={"width": 1280, "height": 800},
        )

        try:
            # 打开 HTML 文件
            file_url = html_path.resolve().as_uri()
            logger.debug("[Step 6] 打开: {}", file_url)
            await page.goto(file_url, wait_until="networkidle")

            # 等待字体加载
            await page.wait_for_timeout(1500)

            # 导出 PDF
            await page.pdf(
                path=str(pdf_path),
                format="A4",
                print_background=True,
                margin={
                    "top": "15mm",
                    "bottom": "15mm",
                    "left": "15mm",
                    "right": "15mm",
                },
            )

            logger.info("[Step 6] PDF 报告已生成: {}", pdf_path)

        finally:
            await page.close()
            await browser.close()

    return pdf_path


def export_pdf(
    html_path: Path,
    pdf_path: Path | None = None,
    *,
    headless: bool | None = None,
) -> Path:
    """export_pdf_async 的同步封装

    Args:
        html_path: HTML 文件路径
        pdf_path: 目标 PDF 文件路径，None 则自动生成
        headless: 是否无头模式

    Returns:
        生成的 PDF 文件路径
    """
    if pdf_path is None:
        output_dir = get_output_dir()
        html_name = html_path.stem  # 去掉扩展名
        pdf_path = output_dir / f"{html_name}.pdf"

    return asyncio.run(
        _export_pdf_async(html_path, pdf_path, headless=headless)
    )


# ============================================================
# 统一入口（支持多种格式）
# ============================================================

def generate_all_reports(
    company,
    keywords,
    engine_scores: list,
    summary: str,
    formats: list[str] | None = None,
    headless: bool | None = None,
    mode: str = "mock",
) -> dict[str, Path]:
    """生成所有格式的报告

    Args:
        company: 企业信息
        keywords: 关键词组
        engine_scores: 引擎评分列表
        summary: 分析总结
        formats: 输出格式列表，支持 ["md", "html", "pdf", "all"]
                 None 等同于 ["md", "html", "pdf"]
        headless: PDF 导出时是否无头模式
        mode: 搜索模式 "mock" 或 "real"

    Returns:
        {format: path} 字典，包含所有生成的文件路径
    """
    if formats is None:
        formats = ["md", "html", "pdf"]
    elif "all" in formats:
        formats = ["md", "html", "pdf"]

    results: dict[str, Path] = {}

    # Markdown
    if "md" in formats:
        results["md"] = generate_report(
            company, keywords, engine_scores, summary, mode=mode,
        )

    # HTML（仅当用户要求 html 或 pdf 时才生成，因为 pdf 依赖 html）
    need_html = "html" in formats or "pdf" in formats
    html_path = None
    if need_html:
        html_path = generate_html_report(
            company, keywords, engine_scores, summary, mode=mode,
        )
        results["html"] = html_path

    # PDF
    if "pdf" in formats and html_path is not None:
        results["pdf"] = export_pdf(html_path, headless=headless)

    return results


# ============================================================
# 辅助函数
# ============================================================

def _safe_filename(name: str) -> str:
    """将企业名称转换为安全的文件名"""
    # 替换各种危险字符
    name = re.sub(r"[/\\:*?\"<>|]", "-", name)
    name = name.strip()
    return name if name else "未知企业"
