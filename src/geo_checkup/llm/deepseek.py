"""DeepSeek API 封装 - 基于 OpenAI SDK 兼容接口"""

from __future__ import annotations

import json
import time
from typing import Any

from openai import OpenAI
from loguru import logger

from geo_checkup.config import get_settings


class DeepSeekClient:
    """DeepSeek API 客户端封装（带速率控制）"""

    # 类级别最后调用时间，所有实例共享
    _last_call_time: float = 0.0

    def __init__(self) -> None:
        settings = get_settings()
        self._client = OpenAI(
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
        )
        self._model = settings.deepseek_model
        self._max_retries = 2
        self._retry_delay = 3
        self._rate_limit = settings.api_rate_limit  # 最小调用间隔（秒）

    def _wait_for_rate_limit(self) -> None:
        """等待速率限制间隔，防止 API 限流"""
        now = time.monotonic()
        elapsed = now - DeepSeekClient._last_call_time
        if elapsed < self._rate_limit:
            wait = self._rate_limit - elapsed
            logger.debug("[DeepSeek] 速率限制: 等待 {:.1f}s", wait)
            time.sleep(wait)
        DeepSeekClient._last_call_time = time.monotonic()

    def call(
        self,
        prompt: str,
        system: str = "你是一个专业的商业分析助手。",
        json_mode: bool = False,
        temperature: float = 0.7,
    ) -> str:
        """调用 DeepSeek API，返回文本结果

        Args:
            prompt: 用户消息
            system: 系统提示词
            json_mode: 是否启用 JSON 模式
            temperature: 温度参数

        Returns:
            模型返回的文本内容
        """
        kwargs: dict[str, Any] = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "temperature": temperature,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        for attempt in range(1, self._max_retries + 1):
            try:
                self._wait_for_rate_limit()
                logger.debug(
                    "[DeepSeek] 调用 attempt={}/{}, model={}, json_mode={}, "
                    "prompt_len={}",
                    attempt, self._max_retries, self._model, json_mode, len(prompt),
                )
                response = self._client.chat.completions.create(**kwargs)
                content = response.choices[0].message.content or ""
                usage = response.usage
                logger.info(
                    "[DeepSeek] 完成 model={}, prompt_tokens={}, "
                    "completion_tokens={}, total_tokens={}",
                    self._model,
                    usage.prompt_tokens if usage else "?",
                    usage.completion_tokens if usage else "?",
                    usage.total_tokens if usage else "?",
                )
                return content
            except Exception as e:
                logger.warning(
                    "[DeepSeek] 第 {} 次调用失败: {}", attempt, e
                )
                if attempt < self._max_retries:
                    time.sleep(self._retry_delay)
                else:
                    logger.error("[DeepSeek] 所有重试已耗尽")
                    raise

    def call_json(
        self,
        prompt: str,
        system: str = "你是一个专业的商业分析助手。请始终以 JSON 格式返回结果。",
        temperature: float = 0.7,
    ) -> dict[str, Any]:
        """调用 DeepSeek API 并解析为 JSON

        Args:
            prompt: 用户消息（建议在 prompt 中明确 JSON 输出格式要求）
            system: 系统提示词
            temperature: 温度参数

        Returns:
            解析后的字典
        """
        raw = self.call(prompt, system=system, json_mode=True, temperature=temperature)
        try:
            return json.loads(raw)
        except json.JSONDecodeError as e:
            logger.error("[DeepSeek] JSON 解析失败: {}\n原始内容: {}", e, raw[:500])
            raise ValueError(f"DeepSeek 返回的内容不是有效 JSON: {e}") from e
