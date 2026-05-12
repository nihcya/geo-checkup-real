"""配置管理 - Pydantic Settings 统一读取 .env 环境变量"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict
from loguru import logger


# ============================================================
# Settings
# ============================================================

class Settings(BaseSettings):
    """全局配置"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="GEO_",
        extra="ignore",
    )

    # --- LLM ---
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"

    # --- API ---
    api_rate_limit: float = 2.0    # DeepSeek API 最小调用间隔（秒）

    # --- 搜索 ---
    search_delay_min: float = 3.0   # 搜索间隔最小秒数（反爬）
    search_delay_max: float = 8.0   # 搜索间隔最大秒数
    search_retry: int = 1           # 搜索失败重试次数

    # --- Playwright ---
    playwright_headless: bool = True   # 浏览器是否无头模式
    playwright_timeout: int = 30      # 单次操作超时秒数

    # --- 报告 ---
    output_dir: str = "output"   # 报告输出目录（相对于项目根目录）
    report_timezone: str = "Asia/Shanghai"
    markdown_extension: str = ".md"
    html_extension: str = ".html"   # Phase 2: HTML 报告

    # --- 应用 ---
    log_level: str = "INFO"

    def model_post_init(self, __context: object) -> None:
        """初始化后回调"""
        if not self.deepseek_api_key:
            logger.warning("未设置 DEEPSEEK_API_KEY，Step 2/3/5 可能不可用")


# ============================================================
# 全局单例（@lru_cache 保证进程内唯一实例）
# ============================================================

@lru_cache
def get_settings() -> Settings:
    """获取全局配置单例"""
    settings = Settings()
    logger.info(
        "配置加载: model={}, delay={}-{}s, headless={}",
        settings.deepseek_model,
        settings.search_delay_min,
        settings.search_delay_max,
        settings.playwright_headless,
    )
    return settings


def get_output_dir() -> Path:
    """获取报告输出目录"""
    from geo_checkup import __version__  # noqa: F401

    settings = get_settings()
    # output_dir 相对于项目根目录
    root = Path(__file__).parent.parent.parent
    path = root / settings.output_dir
    path.mkdir(parents=True, exist_ok=True)
    return path
