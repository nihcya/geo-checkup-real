# GEO-Checkup 技术链梳理与测试报告

> 测试日期：2026-05-12
> 测试企业：思捷翼航科技（宁夏）有限公司
> 版本：v0.2.0

---

## 一、技术链总览

### 1.1 项目定位

GEO-Checkup 是一个 **生成式引擎优化（GEO）企业体检工具**，给定企业名称，自动在 11 个主流 AI 搜索引擎中搜索，分析该企业的"曝光度"，生成结构化体检报告。

### 1.2 技术栈

| 层面 | 技术选型 | 说明 |
|:----:|:--------:|:----:|
| 语言 | Python 3.11+ | 已安装 3.12 |
| 构建 | hatchling | pyproject.toml 管理 |
| LLM | DeepSeek API (OpenAI SDK) | Step 2/3/5 使用 |
| 数据模型 | Pydantic v2 | 类型安全 + 序列化 |
| 配置管理 | pydantic-settings + .env | `GEO_` 前缀 |
| 浏览器自动化 | Playwright (async) | Step 4 真实搜索 + Step 6 PDF 导出 |
| HTML 解析 | BeautifulSoup4 | 提取 AI 回答文本 |
| 报告模板 | Jinja2 | MD + HTML 双模板 |
| 日志 | loguru | 彩色结构化日志 |

### 1.3 六步管道流程

```
企业名称
  │
  ▼
┌─────────────────────────────────────┐
│ Step 1: 名称标准化（本地处理）       │
│ 去空白、去书名号、合并连续空格       │
│ 输出: CompanyInfo(name)             │
└────────────────┬────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────┐
│ Step 2: 获取经营范围（DeepSeek API） │
│ 通过 LLM 联网搜索获取经营范围       │
│ 输出: CompanyInfo(+business_scope)  │
└────────────────┬────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────┐
│ Step 3: 生成搜索关键词（DeepSeek API）│
│ 三类意图：强目的/弱需求/专业领域     │
│ 输出: KeywordGroup(15个关键词)       │
└────────────────┬────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────┐
│ Step 4: 多引擎搜索                   │
│ mock: 模拟数据                      │
│ real: Playwright 浏览器自动化        │
│ 输出: list[SearchResult]            │
└────────────────┬────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────┐
│ Step 5: 多维度分析评分（DeepSeek API）│
│ 6维度评分：曝光度/质量/排名/覆盖/   │
│ 竞品/引用（加权满分100）            │
│ 输出: list[EngineScore] + summary   │
└────────────────┬────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────┐
│ Step 6: 生成报告                     │
│ MD（Jinja2）→ HTML（Jinja2）→ PDF   │
│ 输出: {format: Path} 字典           │
└─────────────────────────────────────┘
```

### 1.4 搜索引擎适配器

| ID | 引擎 | URL | 登录需求 | Headless 可用 |
|:--|:-----|:---|:--------:|:------------:|
| doubao | 豆包 | doubao.com | 无需 | ✅ |
| kimi | Kimi | kimi.moonshot.cn | 无需 | ✅ |
| deepseek | DeepSeek | chat.deepseek.com | 需要 | ❌ |
| yuanbao | 元宝 | yuanbao.tencent.com | 需要 | ❌ |
| yiyan | 文心一言 | yiyan.baidu.com | 百度账号 | ❌ |
| qianwen | 千问大模型 | tongyi.aliyun.com | 无需 | ✅ |
| nami | 纳米AI | nami.ai | 未知 | ❌ |
| xinghuo | 讯飞星火 | xinghuo.xfyun.cn | 手机号/微信 | ❌ |
| baidu_ai | 百度AI | baidu.com | Captcha | ❌ |
| douyin | 抖音AI | douyin.com | 验证码 | ❌ |
| quark | 夸克AI | quark.cn | 未知 | ❌ |

### 1.5 CLI 命令

```bash
geo-checkup "企业名称"                          # 默认 mock 模式
geo-checkup "企业名称" --mode real              # 真实搜索
geo-checkup "企业名称" --mode real --engines doubao kimi  # 指定引擎
geo-checkup "企业名称" --mode real --no-headless          # 显示浏览器
geo-checkup "企业名称" --format md html pdf    # 指定输出格式
```

---

## 二、测试记录

### 2.1 测试企业

**思捷翼航科技（宁夏）有限公司** — 一家宁夏的无人机系统研发公司。

### 2.2 测试结果（Mock 模式）

| 步骤 | 状态 | 耗时 | 说明 |
|:----:|:----:|:----:|:-----|
| Step 1 | ✅ 通过 | <1s | 名称标准化正常（括号保留） |
| Step 2 | ✅ 通过 | ~10s | DeepSeek API 成功获取经营范围（无人机航拍/测绘/植保） |
| Step 3 | ✅ 通过 | ~10s | 生成 15 个关键词（强目的5+弱需求5+专业5） |
| Step 4 | ✅ 通过 | <1s | Mock 模式，11引擎×15关键词=165条结果，提及率69.7% |
| Step 5 | ✅ 通过 | ~16s | DeepSeek API 成功分析，11个引擎评分，总结293字 |
| Step 6 | ✅ 通过 | <1s | MD + HTML 报告均成功生成 |

**总耗时**：约 37 秒（mock 模式）

### 2.3 生成的报告文件

```
output/
├── 思捷翼航科技（宁夏）有限公司_体检报告.md      (6.64 KB)
└── 思捷翼航科技（宁夏）有限公司_体检报告.html    (38.23 KB)
```

---

## 三、发现的问题清单

### P0 — 阻断性问题

#### 问题 1：.env 环境变量缺少 `GEO_` 前缀

| 项目 | 详情 |
|:----:|:-----|
| **现象** | `DEEPSEEK_API_KEY` 未被读取，Step 2 报 `Authentication Fails` |
| **根因** | `config.py` 配置了 `env_prefix="GEO_"`，但 `.env` 和 `.env.example` 中均无前缀 |
| **影响** | 所有依赖 DeepSeek API 的步骤（Step 2/3/5）完全不可用 |
| **已修复** | ✅ 已将 `.env` 中所有变量名加 `GEO_` 前缀 |
| **待办** | `.env.example` 也需同步修改，并更新 README |

### P1 — 功能性问题

#### 问题 2：`--format md` 仍然生成 HTML 文件

| 项目 | 详情 |
|:----:|:-----|
| **现象** | 用户指定 `--format md`，但仍生成了 HTML 报告 |
| **根因** | `generate_all_reports()` 中 HTML 始终生成（因为 PDF 导出依赖 HTML） |
| **影响** | 用户意图与实际行为不一致 |
| **建议** | 当用户只要求 `md` 时，跳过 HTML 生成；或文档明确说明 |

#### 问题 3：Mock 模式报告标注"Phase 2 (真实 Playwright 搜索)"

| 项目 | 详情 |
|:----:|:-----|
| **现象** | Mock 模式生成的报告中仍写 "报告版本：Phase 2 (真实 Playwright 搜索)" |
| **根因** | `report.md.j2` 模板中报告版本文案硬编码 |
| **影响** | 报告内容与实际数据来源不一致，可能误导客户 |
| **建议** | 报告版本应根据 `mode` 动态显示 |

#### 问题 4：DeepSeek API 速率限制（mock 模式 3 次调用正常）

| 项目 | 详情 |
|:----:|:-----|
| **现象** | Real 模式下每次搜索都需要调用 DeepSeek API（Step 2/3/5），加上大量引擎搜索 |
| **风险** | DeepSeek 免费额度有限，高频调用可能触发限流 |
| **建议** | 添加速率控制（Rate Limiter），或在 real 模式下增加 API 调用的间隔 |

### P2 — 体验/代码质量问题

#### 问题 5：`.env.example` 与实际配置不匹配

| 项目 | 详情 |
|:----:|:-----|
| **现象** | `.env.example` 使用无前缀变量名（`DEEPSEEK_API_KEY`），与 `env_prefix="GEO_"` 不一致 |
| **影响** | 新用户按文档配置时会遇到和 P0 相同的问题 |
| **建议** | 同步更新 `.env.example` 和 `README.md` |

#### 问题 6：lru_cache 导致配置不可热更新

| 项目 | 详情 |
|:----:|:-----|
| **现象** | `get_settings()` 使用 `@lru_cache`，进程内配置只加载一次 |
| **影响** | 修改 `.env` 后需要重启进程才能生效 |
| **建议** | 开发模式下可考虑支持 `--reload` 参数清除缓存 |

#### 问题 7：Real 模式搜索引擎可用性差

| 项目 | 详情 |
|:----:|:-----|
| **现象** | 11 个引擎中，仅 3 个（doubao/kimi/qianwen）可在 headless 下直接使用 |
| **根因** | 其余引擎需登录或有反爬机制（Captcha/验证码中间页） |
| **影响** | Real 模式完整 11 引擎扫描基本不可行 |
| **建议** | 分层处理：(1) 免登录引擎自动跑 (2) 需登录引擎提供 `--no-headless` 手动模式 (3) 增加 cookie 导入支持 |

#### 问题 8：Nami 引擎 URL 已失效

| 项目 | 详情 |
|:----:|:-----|
| **现象** | `nami.ai` 已不是正确的 360 纳米搜索入口 |
| **正确 URL** | `https://so.n.cn/` |
| **影响** | Nami 适配器访问的是错误地址 |
| **已记录** | MEMORY.md 中已有记录，代码尚未修改 |

#### 问题 9：报告 HTML 模板中包含注释标记

| 项目 | 详情 |
|:----:|:-----|
| **现象** | `report.md.j2` 中包含 `<!-- section:header -->` 等 HTML 注释 |
| **影响** | 这些注释在 MD 渲染中不可见，但在纯文本阅读时不美观 |
| **建议** | MD 模板中应移除 HTML 注释，或改为 Jinja 注释 `{# section:header #}` |

#### 问题 10：`_create_page()` 上下文管理器生命周期问题

| 项目 | 详情 |
|:----:|:-----|
| **现象** | `_create_page()` 使用 `async with bw.managed_browser()` + `bw.new_context()`，但返回 page 后上下文已退出 |
| **风险** | Page 的生命周期可能超出 Context 的生命周期，导致运行时错误 |
| **建议** | 重新设计 Page 创建逻辑，确保 Context 生命周期覆盖 Page 的整个使用周期 |

---

## 四、测试命令汇总

```bash
# Mock 模式测试（通过 ✅）
python -m geo_checkup.main "思捷翼航科技（宁夏）有限公司" --mode mock --format md

# Real 模式单引擎测试（需验证）
python -m geo_checkup.main "思捷翼航科技（宁夏）有限公司" --mode real --engines qianwen --no-headless

# Real 模式全引擎测试（预期大部分失败）
python -m geo_checkup.main "思捷翼航科技（宁夏）有限公司" --mode real --no-headless
```

---

## 五、下一步建议（按优先级）

1. **修复 `.env.example`** — 加 `GEO_` 前缀，更新 README 文档
2. **修复报告版本文案** — 根据 mode 动态显示"模拟数据"或"真实搜索"
3. **优化 `--format` 行为** — 仅 md 时跳过 HTML 生成
4. **Nami URL 更新** — 修改为 `https://so.n.cn/`
5. **Real 模式分引擎处理** — 区分免登录/需登录/Captcha 引擎
6. **Page/Context 生命周期** — 修复 `_create_page()` 的资源管理
7. **添加 API 速率控制** — 防止 DeepSeek 限流
