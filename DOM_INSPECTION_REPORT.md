# DOM 选择器验证报告

**探测时间**: 2025-05-12
**浏览器**: Playwright Chromium (headless)
**探测数量**: 7 个 Batch 2 引擎

---

## 探测结果总览

| 引擎 | URL | 状态 | 输入选择器 | 发送方式 | 登录需求 |
|------|-----|------|-----------|---------|---------|
| **qianwen** | qianwen.ai.com | ✅ 完全可用 | `[contenteditable='true'][role='textbox']` | `[aria-label='发送消息']` 或 Enter | 无 |
| **yiyan** | yiyan.baidu.com | ⚠️ 需登录 | `[contenteditable='true'][role='textbox']` | `class*='send__'` | 百度账号 + QR码 |
| **xinghuo** | xinghuo.xfyun.cn | ⚠️ 需登录 | 需登录后才可见 | - | 手机号/微信 |
| **baidu_ai** | baidu.com/s?ai=1 | ❌ captcha | - | - | 百度安全验证 |
| **douyin** | douyin.com | ❌ captcha | - | - | 人机验证码 |
| **quark** | quark.cn | ⚠️ SPA难渲染 | SPA内动态渲染 | - | 需等待JS |
| **nami** | ~~nami.sensetime.com~~ | ❌ URL失效 | `https://so.n.cn/` | 待实测 | 待实测 |

---

## 详细结果

### 1. qianwen（千问）✅ — 完全可用

**实测选择器**:
```python
INPUT_SELECTOR = "[contenteditable='true'][role='textbox']"
SEND_BUTTON_SELECTOR = "[aria-label='发送消息']"
RESPONSE_SELECTORS = [
    "[class*='messageItem']",
    "[class*='message']",
    "[class*='response']",
    "[class*='answer']",
]
```

**实测验证**:
- 2025-05-12 实测：输入"可口可乐公司的主营业务是什么？" ✅
- 响应质量高，包含详细的业务分类（碳酸饮料、水/运动饮料、果汁等）✅
- 发送按钮 `[aria-label='发送消息']` 实测可见可点击 ✅
- 无需任何登录或 captcha ✅

**Tailwind CSS 特征**:
```
输入框 class: "relative min-h-[24px] w-full whitespace-pre-wrap break-words text-left"
发送按钮 class: "inline-flex size-8 shrink-0 items-center justify-c"
```

---

### 2. yiyan（文心一言）⚠️ — 需登录

**实测选择器**:
```python
INPUT_SELECTOR = "[contenteditable='true'][role='textbox']"  # w=760, h=60
SEND_BTN_SELECTOR = "button[class*='send__']"  # class='send__slzHSuja'
CHAT_VIEWER = "div[class*='chatViewer__']"  # class='chatViewer__rQkFFejd'
QR_MODAL = "div[class*='tang-content']"  # 百度登录弹层
BYPASS_BTN = "button:has-text('立即体验')"
```

**实测问题**:
- 点击"立即体验"后出现 QR 码登录弹层（`class='tang-content'`，800x442）
- 登录弹层遮挡输入框，无法直接交互
- 登录弹层关闭按钮: `button[class*='tang-close']`

**绕过方案**:
1. 用户在浏览器中预先登录百度账号
2. 使用 `--no-headless` 模式，让 Playwright 使用已有 session 的浏览器

**CSS Module 哈希后缀示例**:
```
editable__T7WAW4uW  (输入框)
send__slzHSuja      (发送按钮)
chatViewer__rQkFFejd (聊天视图)
content__D3k1PLb9   (内容区)
```

---

### 3. xinghuo（讯飞星火）⚠️ — 需登录

**实测选择器**:
```python
EXP_BTN_SELECTOR = "button:has-text('立即体验')"  # class='assistant_experience_right_btn__7eGO7'
CHAT_BTN_SELECTOR = "button:has-text('开始对话')"  # class='' type=submit w=133 h=48
PAGE_CONTAINER = "hm-content-v2"  # SECTION class='hm-content-v2'
```

**实测问题**:
- 主页（xinghuo.xfyun.cn/ai）显示产品介绍页
- 点击"开始对话"或"立即体验"后需要登录（手机号/微信）
- AI 对话界面需要登录后才能访问

---

### 4. baidu_ai（百度AI搜索）❌ — captcha

**实测问题**:
- `https://www.baidu.com/s?wd=...&ai=1` 触发了"百度安全验证"
- captcha 页面 URL: `https://wappass.baidu.com/static/captcha/tuxing_v2.html`
- 无法通过自动化绕过 captcha

**建议方案**:
1. 使用 `--no-headless` 模式，用户预先登录百度账号
2. 携带百度登录 cookie 访问

---

### 5. douyin（抖音搜索）❌ — captcha

**实测问题**:
- douyin.com 触发了"验证码中间页"
- captcha 页面 DOM: `div.middle_page_loading` (150x15)
- 抖音有严格的 anti-bot 保护

**建议方案**:
1. 使用 `--no-headless` 模式，用户预先登录抖音
2. 考虑使用头条搜索替代

---

### 6. quark（夸克AI）⚠️ — SPA 渲染困难

**实测选择器**:
```python
AI_TAB_SELECTOR = "button:has-text('AI 助手')"  # 导航栏入口
SEARCH_INPUT_SELECTOR = "input[type='search']"  # 超级搜索输入框
```

**实测问题**:
- React SPA，`#root` 初始 div 尺寸 1400x171（空白）
- 等待 3-5 秒后仍无法完整渲染
- `https://quark.cn/l/10002` 返回 404 搜索页

**建议方案**:
1. 使用 `--no-headless` 模式，等待 SPA 完全渲染
2. 增加等待时间（`wait_until='networkidle'` + `asyncio.sleep(10)`）

---

### 7. nami（纳米AI）⚠️ — URL 错误

**重要更正**:
- 原 URL `nami.sensetime.com` 已失效 ❌
- **正确归属**: 纳米AI属于 **360（奇虎科技）**，不是商汤科技 ✅
- **正确 URL**: `https://so.n.cn/` 或 `https://nami.qingmo.net/`

**产品信息**:
- 360 纳米AI: "没有套路，直接给答案"
- 多模型集成（10+ 大模型）
- 功能: AI 搜索、视频分析、PPT 生成等

**新选择器**:
```python
URL_CANDIDATES = [
    "https://so.n.cn/",
    "https://nami.qingmo.net/",
    "https://bot.360.com/square",
]
SEARCH_INPUT_SELECTORS = [
    "input[type='search']",
    "input[placeholder*='搜索']",
]
```

---

## 关键发现与建议

### 核心结论
**7 个 Batch 2 引擎中，仅 qianwen 在 headless 模式下完全可用**。其余 6 个均存在登录/captcha/SPA 渲染问题。

### 解决方案

#### 方案 A: 用户配合 --no-headless
用户预先在浏览器中登录各平台账号，然后使用 `--no-headless` 模式运行。Playwright 会复用已登录的浏览器 session。

```bash
# 示例：用户预先登录后运行
geo-checkup "测试公司" --mode real --engines qianwen yiyan xinghuo --no-headless
```

#### 方案 B: Cookie 持久化
将登录后的 cookie 导出并保存，后续运行时自动注入。

#### 方案 C: 区分处理
在代码中区分"无需登录"和"需登录"的引擎，自动降级：
- 优先使用 qianwen、doubao、kimi（无需登录或登录友好）
- 对 yiyan/xinghuo/quark 提示用户使用 `--no-headless`

---

## 截图证据

| 引擎 | 截图 |
|------|------|
| qianwen | `screenshots/verify_qianwen_3.png` - 响应正常提取 |
| yiyan | `screenshots/yiyan_final.png` - QR 码登录弹层 |
| quark | `screenshots/quark_final.png` - 主页 AI 助手入口 |
| xinghuo | `screenshots/xinghuo_final.png` - 讯飞星火主页 |
