# GEO 企业体检工作流

自动分析企业在 AI 搜索引擎中的曝光情况，帮助 GEO 从业者快速完成客户企业体检。

## 工作流

```
企业名称 → 经营范围获取 → 搜索关键词生成 → 多引擎搜索 → 多维度分析 → 诊断报告
```

## 快速开始

```bash
# 1. 安装依赖
pip install -e ".[dev]"

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env，填入 DeepSeek API Key（注意变量名需 GEO_ 前缀）
```

`.env` 关键配置：
```bash
GEO_DEEPSEEK_API_KEY=sk-your-key-here    # 必填，Step 2/3/5 使用
GEO_PLAYWRIGHT_HEADLESS=true              # 浏览器无头模式
```

```bash
# 3. 运行体检
geo-checkup "宁夏摘星人工智能科技有限公司"

# 4. Real 模式（需 Playwright + 浏览器）
geo-checkup "企业名称" --mode real --engines doubao kimi qianwen

# 5. 指定输出格式
geo-checkup "企业名称" --format md        # 仅 Markdown
geo-checkup "企业名称" --format pdf       # HTML + PDF
geo-checkup "企业名称" --format all       # 全部格式
```

## 搜索引擎覆盖

| 引擎 | ID | 登录需求 | Headless 可用 |
|:----:|:--:|:--------:|:------------:|
| 豆包 | doubao | 无需 | ✅ |
| Kimi | kimi | 无需 | ✅ |
| 千问大模型 | qianwen | 无需 | ✅ |
| DeepSeek | deepseek | 需要 | ❌ |
| 元宝 | yuanbao | 需要 | ❌ |
| 文心一言 | yiyan | 百度账号 | ❌ |
| 纳米AI | nami | 未知 | ❌ |
| 讯飞星火 | xinghuo | 手机号/微信 | ❌ |
| 百度AI | baidu_ai | Captcha | ❌ |
| 抖音AI | douyin | 验证码 | ❌ |
| 夸克AI | quark | 未知 | ❌ |

> Real 模式下，`--engines` 默认只使用免登录引擎（doubao/kimi/qianwen）。需登录引擎可手动指定并配合 `--no-headless`。

## 技术栈

- Python 3.11+
- DeepSeek API（OpenAI SDK 兼容）
- Pydantic v2 数据校验
- Jinja2 报告模板
- Playwright 浏览器自动化
- Loguru 日志
