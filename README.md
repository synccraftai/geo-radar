# GEO-Radar — AI Brand Visibility Diagnostics

![GEO-Radar compares a sample brand with four competitors across 30 simulated answers and prepares a printable report.](./docs/media/geo-radar-demo.gif)

This offline demo uses synthetic responses from three simulated models. The scores illustrate the workflow.


[![CI](https://github.com/synccraftai/geo-radar/actions/workflows/ci.yml/badge.svg)](https://github.com/synccraftai/geo-radar/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A local, bilingual (English / 中文） workbench that measures how AI assistants talk about your brand. It asks 10 buyer-intent questions, then scores your brand against 3–5 competitors from the verbatim answers: who gets recommended first, who is missing, and what evidence backs each score.

![GEO-Radar report preview](preview_geo_report.png)

## What it does

- Generates 10 editable buyer questions from a brand, category, and market — brand names are deliberately kept out of the prompts to reduce bias.
- Runs the questions against up to 5 models (DeepSeek, Doubao/Volcengine Ark, Kimi, OpenAI, Grok) with per-provider rate limits, timeouts, and bounded retries.
- Scores every answer per brand (first pick 100, 2nd–3rd 75, 4th+ 45, mentioned 20, negative 5, absent 0) and reports visibility, mention rate, first-pick rate, top-3 rate, and share of voice.
- Clickable heatmap cells jump to the verbatim answer and the brands ranked ahead of you.
- Exports a standalone interactive HTML report, or prints all 10 questions to A4 PDF.
- Tracks token usage and estimated cost per run from the rates you enter.

## Offline demo (no API key, no cost)

Requires Python 3.11+. Standard library only — nothing to install.

```sh
python app.py
```

Open the loopback address printed in the terminal, switch to **English** (top right), and click **Run offline demo**. The demo uses fictional fixed-scenario answers, makes no external requests, and costs nothing. Sample reports are also in [`examples/`](examples/) (`report_en.html`, `report_zh.html`).

On Windows you can double-click `启动工作台.bat`; on macOS run `sh 启动工作台.command`. Press Ctrl+C in the terminal to stop.

## Live mode

Click **Live API check**, pick providers, and enter a model ID you have access to, a one-time API key, and per-million-token input/output prices in a single currency. Keys are used only for the current run — never written to reports, logs, or config, and cleared when you switch page or language. The server listens on loopback only; do not port-forward it to the public internet or run it on a shared machine.

## Tests

```sh
python selftest.py
```

10 offline tests cover scoring, provider protocol handling, concurrency/billing math, and report generation. CI runs the same suite on every push.

## Notes & limits

- Scores come from normalized name matching and ranking cues in the answer text; abbreviations, same-name brands, and sarcasm can mislead — verbatim answers are kept for human review.
- No web search is enabled; results describe model answers, not market research.
- Review reports before sharing: they contain your questions, brand names, models, and full answer text.

中文说明见 [README.zh-CN.md](README.zh-CN.md)，离线覆盖与已知限制见 [README_自测报告.md](README_自测报告.md)。

## License

[MIT](LICENSE)
