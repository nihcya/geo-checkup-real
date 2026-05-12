"""Playwright 搜索引擎自动化模块

提供 11 个 AI 搜索引擎的浏览器自动化适配器。
"""

from geo_checkup.engines.base import BaseSearchEngine, SearchOrchestrator, SearchMode

# 引擎注册表（引擎 ID → 类）
from geo_checkup.engines.deepseek import DeepSeekEngine
from geo_checkup.engines.doubao import DoubaoEngine
from geo_checkup.engines.yuanbao import YuanbaoEngine
from geo_checkup.engines.yiyan import YiyanEngine
from geo_checkup.engines.qianwen import QianwenEngine
from geo_checkup.engines.nami import NamiEngine
from geo_checkup.engines.kimi import KimiEngine
from geo_checkup.engines.xinghuo import XinghuoEngine
from geo_checkup.engines.baidu_ai import BaiduAIEngine
from geo_checkup.engines.douyin import DouyinEngine
from geo_checkup.engines.quark import QuarkEngine

ENGINE_REGISTRY: dict[str, type[BaseSearchEngine]] = {
    "deepseek": DeepSeekEngine,
    "doubao": DoubaoEngine,
    "yuanbao": YuanbaoEngine,
    "yiyan": YiyanEngine,
    "qianwen": QianwenEngine,
    "nami": NamiEngine,
    "kimi": KimiEngine,
    "xinghuo": XinghuoEngine,
    "baidu_ai": BaiduAIEngine,
    "douyin": DouyinEngine,
    "quark": QuarkEngine,
}

# 引擎中文名映射
ENGINE_NAMES: dict[str, str] = {
    "deepseek": "DeepSeek",
    "doubao": "豆包",
    "yuanbao": "元宝",
    "yiyan": "文心一言",
    "qianwen": "千问大模型",
    "nami": "纳米AI",
    "kimi": "Kimi",
    "xinghuo": "讯飞星火",
    "baidu_ai": "百度AI",
    "douyin": "抖音AI",
    "quark": "夸克AI",
}

# 引擎 URL 映射
ENGINE_URLS: dict[str, str] = {
    "deepseek": "https://chat.deepseek.com",
    "doubao": "https://www.doubao.com",
    "yuanbao": "https://yuanbao.tencent.com/chat",
    "yiyan": "https://yiyan.baidu.com",
    "qianwen": "https://tongyi.aliyun.com/qianwen",
    "nami": "https://so.n.cn/",
    "kimi": "https://kimi.moonshot.cn",
    "xinghuo": "https://xinghuo.xfyun.cn",
    "baidu_ai": "https://www.baidu.com",
    "douyin": "https://www.douyin.com",
    "quark": "https://quark.cn",
}

# ============================================================
# 引擎可用性分类（2025-05-12 Playwright Chromium headless 实测）
# ============================================================

# 免登录引擎：headless 下可直接使用
FREE_ENGINES = ["doubao", "kimi", "qianwen"]

# 需登录引擎：需要用户在 --no-headless 模式下手动登录
LOGIN_REQUIRED = ["deepseek", "yuanbao", "yiyan", "xinghuo"]

# 有反爬机制引擎：触发 Captcha/验证码，暂不可自动化
CAPTCHA_BLOCKED = ["baidu_ai", "douyin"]

# 待验证引擎：尚未充分测试
UNVERIFIED = ["nami", "quark"]

# Real 模式默认使用的引擎（免登录 + 可用）
DEFAULT_REAL_ENGINES = FREE_ENGINES

# 历史批次分类（保留兼容）
BATCH1_ENGINES = ["doubao", "kimi", "deepseek", "yuanbao"]
BATCH2_ENGINES = [
    "yiyan",
    "qianwen",
    "nami",
    "xinghuo",
    "baidu_ai",
    "douyin",
    "quark",
]
# 全部已实现引擎
ALL_IMPLEMENTED = BATCH1_ENGINES + BATCH2_ENGINES

__all__ = [
    "BaseSearchEngine",
    "SearchOrchestrator",
    "SearchMode",
    "ENGINE_REGISTRY",
    "ENGINE_NAMES",
    "ENGINE_URLS",
    "FREE_ENGINES",
    "LOGIN_REQUIRED",
    "CAPTCHA_BLOCKED",
    "UNVERIFIED",
    "DEFAULT_REAL_ENGINES",
    "BATCH1_ENGINES",
    "BATCH2_ENGINES",
    "ALL_IMPLEMENTED",
]
