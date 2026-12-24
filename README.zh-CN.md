# GEO-Radar ｜ AI 品牌可见度诊断

本地双语工作台。从购买者角度提出 10 个问题，按回答原文统计目标品牌与 3–5 家竞品的出现和推荐顺序。报告包含竞品矩阵、声量图、可点击热图、原文卡片和 10 条行动建议。

## 开始使用

- 建议安装 Python 3.11 或更高版本。应用仅使用标准库，无须安装服务端依赖。Windows 双击「启动工作台.bat」，macOS 在项目目录运行 `sh 启动工作台.command`，也可直接运行 `python app.py`。浏览器未自动打开时，复制终端显示的回环地址。在终端按 Ctrl+C 退出。
- 右上角切换中文和英文。默认样例会随语言切换，自定义问题和报告中的原始回答保留输入语言。切换会清空密钥。
- 输入品牌、品类、市场和 3–5 家以逗号分隔的竞品。自动生成 10 问，编辑后进入自定义状态。点击「重新生成」会按当前市场、品类和语言重置问题。为减少提示偏差，默认不会在问题中附加品牌名单。
- 点击「运行离线演示」检查界面。模拟回答由固定情境与填写的品牌名称组合生成，与真实品牌表现无关。演示没有外部请求，不产生 API 成本。可直接打开 [中文示例](examples/report_zh.html) 和 [English demo](examples/report_en.html)。
- 点击「真实 API 检测」，选择供应商，填入有权限的模型 ID、当次密钥和每百万 Token 输入、输出价格，确认后运行。模型 ID 与价格由使用者按账号填写。跨供应商比较前请统一币种，工具不做换汇。可把并发设为 1–6，每平台每秒 1–5 次，单次连接或读取超时 5–120 秒，重试 0–3 次。
- 结果页点击热图可定位对应回答。按首选、缺席或负面筛选，展开查看原文、摘录和排在我方前面的品牌。点「导出 HTML」下载含所有回答的独立文件，之后用浏览器离线打开。打印会展开所有问题，包含当前筛选隐藏的内容，可选择另存为 A4 PDF。需启用 JavaScript。
- 服务只监听本机。每次允许一个批次，最多 5 个模型。应用只在进程中保留最近 8 批结果，完成 30 分钟后在下一次访问时清理。刷新页面不恢复上次界面，请及时下载。关闭网页不会撤回已经提交的请求。

## 真实调用与计费

按每个问题和模型独立请求，共 10 × 模型数。除用户输入的问题和模型参数外，不附加品牌或竞品信息。下列链接用于核对请求格式，实际可用模型和费率以对应账户为准。

| 供应商 | 当前内置目的主机 | 接口说明 |
| --- | --- | --- |
| DeepSeek | api.deepseek.com | [Chat Completions](https://api-docs.deepseek.com/) |
| 豆包 / 火山方舟 | ark.cn-beijing.volces.com | [北京区对话接口](https://docs.volcengine.com/docs/ark/chat-api?lang=en) |
| Kimi | api.moonshot.cn | [国内对话接口](https://platform.kimi.com/docs/get-api-key) |
| OpenAI | api.openai.com | [Chat Completions](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create) 或 Responses |
| Grok | api.x.ai | 默认 [Responses](https://docs.x.ai/developers/rest-api-reference/inference/responses)，另有 Chat 兼容选项 |

providers.py 中的 ENDPOINTS 定义可信地址。可在代码里为兼容接口新增「显示名、主机、路径」，重启后会出现在控制台。其他协议需同时适配 request、unpack 和 billing。前端无法直接指定任意转发地址。

已知费用为各条已返回用量的（输入 Token × 输入单价 + 输出 Token × 输出单价）÷ 1,000,000 之和。逐条更新。缺失用量、超时后重试、供应商缓存折扣及其他计费特性可能造成差异，最终核对供应商账单。HTTP 408、429、500、502、503、504 和网络超时有限重试。整数秒 Retry-After 超过 60 秒时停止重试。401 等权限错误不重试。

密钥仅用于当次请求，不加入报告、不写应用日志或本地配置。真实模式会发送所填问题到所选服务商，请先脱敏。报告内含问题、品牌、模型与回答原文，分发前请审核。不要将服务端口转发到公网或在多人共享的设备上运行。交付范围限本地工具，不含上线、收费或发布。

## 指标解释

| 每个品牌每条成功回答的最佳匹配 | 得分 |
| --- | ---: |
| 首选 | 100 |
| 第二、第三 | 75 |
| 第四或以后 | 45 |
| 提及但未明确排序 | 20 |
| 负面提及 | 5 |
| 未提及 | 0 |

可见度取成功回答得分的算术平均。提及率、首选率、前三率分别按命中条件的回答数除以成功回答数。声量分母为所有跟踪品牌的命中回答数之和，同一品牌每条回答最多计一次。一条回答可有多个品牌，声量和提及率不能混算。全部失败时不生成分数。

按规范化名称、英文字母数字边界和较长名称优先匹配。用列表顺序、数字标记和明确首选词判断位置。局部关键词推定情感，混合评价仅保留最高分匹配作展示。简称、同名品牌、非排序列表、否定、复杂比较和讽刺可能引起误判，原文供人工复核。竞品排位领先只描述同一条回答中的位置关系。没有开启外部搜索，结果不能替代市场调查。

## English quick start

Run `python app.py` with Python 3.11 and select **English**. Enter one brand, 3–5 competitors, a category and a market. Edit the ten prompts or regenerate them. Offline demo uses fictional outputs. Live mode sends only the configured prompts and model parameters to selected providers. Set rates per million tokens in a single currency. Check usage against your provider bills. Click a heatmap cell for verbatim evidence. Export HTML for an independent interactive report or print all ten questions to A4 PDF. Keep reports private until reviewed.

See [验收报告](README_自测报告.md) for offline coverage and known limits.
