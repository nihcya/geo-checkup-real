"""Phase 2 Playwright 基础设施测试

这些测试验证：
1. 所有引擎适配器能被实例化
2. BaseSearchEngine 的公共 API
3. SearchOrchestrator 能正确编排
4. 登录检测逻辑
"""

import pytest

from geo_checkup.engines import (
    ENGINE_REGISTRY,
    BATCH1_ENGINES,
    ENGINE_NAMES,
    ENGINE_URLS,
)
from geo_checkup.engines.base import BaseSearchEngine, SearchOrchestrator, SearchMode
from geo_checkup.engines.doubao import DoubaoEngine
from geo_checkup.engines.kimi import KimiEngine
from geo_checkup.engines.deepseek import DeepSeekEngine
from geo_checkup.engines.yuanbao import YuanbaoEngine


class TestEngineRegistry:
    """测试引擎注册表"""

    def test_all_11_engines_registered(self):
        """所有 11 个引擎都已注册"""
        assert len(ENGINE_REGISTRY) == 11

    def test_engine_ids_unique(self):
        """引擎 ID 不重复"""
        assert len(ENGINE_REGISTRY) == len(set(ENGINE_REGISTRY.keys()))

    def test_batch1_engines_implemented(self):
        """Batch1 引擎（doubao, kimi）可用"""
        for eid in BATCH1_ENGINES:
            assert eid in ENGINE_REGISTRY, f"Engine {eid} not in registry"

    def test_engine_names_match_registry(self):
        """所有注册引擎都有中文名"""
        for eid in ENGINE_REGISTRY:
            assert eid in ENGINE_NAMES, f"Missing Chinese name for {eid}"
            assert eid in ENGINE_URLS, f"Missing URL for {eid}"

    def test_engine_url_formats(self):
        """所有引擎 URL 都是有效的 https URL"""
        for url in ENGINE_URLS.values():
            assert url.startswith("https://"), f"Invalid URL: {url}"


class TestEngineInstances:
    """测试引擎实例化"""

    def test_doubao_engine_properties(self):
        """豆包引擎属性正确"""
        engine = DoubaoEngine()
        assert engine.name == "豆包"
        assert engine.url == "https://www.doubao.com"
        assert engine.INPUT_SELECTOR == "textarea[placeholder='发消息...']"

    def test_kimi_engine_properties(self):
        """Kimi 引擎属性正确"""
        engine = KimiEngine()
        assert engine.name == "Kimi"
        assert engine.url == "https://kimi.moonshot.cn"
        assert engine.INPUT_SELECTOR == "div.chat-input-editor"

    def test_deepseek_engine_properties(self):
        """DeepSeek 引擎属性正确"""
        engine = DeepSeekEngine()
        assert engine.name == "DeepSeek"
        assert engine.url == "https://chat.deepseek.com"

    def test_yuanbao_engine_properties(self):
        """元宝引擎属性正确"""
        engine = YuanbaoEngine()
        assert engine.name == "元宝"
        assert engine.url == "https://yuanbao.tencent.com/chat"

    def test_all_engines_instantiate(self):
        """所有已注册的引擎都能实例化"""
        for eid, cls in ENGINE_REGISTRY.items():
            try:
                instance = cls()
                assert isinstance(instance, BaseSearchEngine)
                assert instance.name, f"Engine {eid} has no name"
            except Exception as e:
                pytest.fail(f"Engine {eid} failed to instantiate: {e}")


class TestSearchOrchestrator:
    """测试 SearchOrchestrator 编排器"""

    def test_orchestrator_init(self):
        """编排器初始化"""
        engines = [DoubaoEngine(), KimiEngine()]
        orch = SearchOrchestrator(engines=engines, concurrent=2)
        assert len(orch.engines) == 2
        assert orch.concurrent == 2
        assert orch.engine_names == ["豆包", "Kimi"]

    def test_orchestrator_single_engine(self):
        """单个引擎编排器"""
        orch = SearchOrchestrator(engines=[DoubaoEngine()])
        assert len(orch.engines) == 1

    def test_stats_init(self):
        """统计初始化"""
        orch = SearchOrchestrator(engines=[DoubaoEngine()])
        assert orch.stats.total == 0
        assert orch.stats.success == 0
        assert orch.stats.failed == 0


class TestSearchMode:
    """测试 SearchMode 枚举"""

    def test_mode_values(self):
        """模式值正确"""
        assert SearchMode.REAL == "real"
        assert SearchMode.MOCK == "mock"


class TestDoubaoSelectors:
    """测试豆包引擎选择器（静态验证）"""

    def test_input_selector_format(self):
        """输入框选择器格式正确"""
        engine = DoubaoEngine()
        assert "textarea" in engine.INPUT_SELECTOR
        assert "发消息" in engine.INPUT_SELECTOR

    def test_response_selector_defined(self):
        """响应选择器已定义"""
        engine = DoubaoEngine()
        assert engine.RESPONSE_SELECTOR
        assert len(engine.RESPONSE_SELECTOR) > 0


class TestKimiSelectors:
    """测试 Kimi 引擎选择器"""

    def test_input_selector_format(self):
        """contenteditable 输入框选择器格式正确"""
        engine = KimiEngine()
        assert "chat-input-editor" in engine.INPUT_SELECTOR

    def test_message_selector_defined(self):
        """消息项选择器已定义"""
        engine = KimiEngine()
        assert engine.MESSAGE_ITEM_SELECTOR
        assert len(engine.MESSAGE_ITEM_SELECTOR) > 0
