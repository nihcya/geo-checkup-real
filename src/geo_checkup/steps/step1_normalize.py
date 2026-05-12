"""Step 1: 企业名称标准化"""

from __future__ import annotations

import re

from loguru import logger

from geo_checkup.models import CompanyInfo


def normalize_company_name(raw_name: str) -> CompanyInfo:
    """标准化企业名称，返回 CompanyInfo（经营范围待后续填充）

    处理规则：
    - 去除首尾空白
    - 全角空格/制表符 → 半角空格
    - 连续空白合并为单个
    - 移除常见干扰字符

    Args:
        raw_name: 原始企业名称输入

    Returns:
        CompanyInfo 对象（business_scope 为空）
    """
    # 全角空白 → 半角
    name = raw_name.replace("\u3000", " ").replace("\t", " ")
    # 移除首尾空白
    name = name.strip()
    # 合并连续空白
    name = re.sub(r"\s+", " ", name)
    # 移除常见干扰：书名号、引号
    name = name.replace("\u300a", "").replace("\u300b", "")
    name = name.replace("\u201c", "").replace("\u201d", "")
    name = name.replace("\u2018", "").replace("\u2019", "")

    logger.info("[Step 1] 企业名称标准化: '{}' -> '{}'", raw_name, name)
    return CompanyInfo(name=name)
