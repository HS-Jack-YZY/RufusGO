[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-blue.svg)](https://www.python.org/downloads/)

# RufusGO

**批量与 Amazon RUFUS AI 对话并自动采集结果的命令行工具。**

RufusGO 通过 Playwright 驱动真实浏览器，自动向 Amazon RUFUS 提问一系列预设问题，抓取文字回答、推荐商品信息及截图，最终汇总到一份带内嵌图片的 Excel 报告中。

## 功能特性

- 从 CSV/Excel 文件批量读取问题并逐条提问
- 自动等待 RUFUS 流式回答完成，提取完整文字响应
- 识别并提取推荐商品卡片（标题、链接、图片）
- 对聊天面板和商品卡片分别截图
- 生成带内嵌截图的 Excel 报告（每次运行独立目录）
- 支持断点续跑（`--start-from`）
- 模拟真人输入节奏，可配置延迟范围
- 自动重试机制，应对网络波动

## 架构流程

```
┌─────────────┐     ┌──────────────┐     ┌──────────────────┐
│  questions   │────▶│   CLI 入口    │────▶│  BrowserManager  │
│  .csv/.xlsx  │     │  (click)     │     │  (Playwright)    │
└─────────────┘     └──────┬───────┘     └────────┬─────────┘
                           │                      │
                    加载配置 & 问题            启动浏览器
                           │                      │
                           ▼                      ▼
                    ┌──────────────┐     ┌──────────────────┐
                    │ LoginManager │────▶│    Amazon 页面     │
                    │  (登录检测)   │     │                  │
                    └──────────────┘     └────────┬─────────┘
                                                  │
                           ┌──────────────────────┘
                           ▼
                    ┌──────────────┐
                    │   RufusChat  │  逐条发送问题
                    │  (对话交互)   │  等待流式回答
                    └──────┬───────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
       ┌────────────┐ ┌─────────┐ ┌──────────┐
       │ Screenshot │ │ Product │ │ Response │
       │  Capture   │ │Extractor│ │  Parser  │
       │  (截图)    │ │(商品提取)│ │(文本解析) │
       └─────┬──────┘ └────┬────┘ └────┬─────┘
             │             │           │
             └─────────────┼───────────┘
                           ▼
                    ┌──────────────┐
                    │ ExcelWriter  │
                    │ (报告生成)    │
                    └──────────────┘
                           │
                           ▼
                    data/output/run_<时间戳>/
                    ├── rufus_results.xlsx
                    └── screenshots/
```

## 环境要求

| 依赖 | 版本 |
|------|------|
| Python | 3.12+ |
| Chrome / Chromium | 最新版 |
| Amazon 账号 | 需登录（首次运行时手动登录） |

## 安装

```bash
# 1. 克隆仓库
git clone https://github.com/HS-Jack-YZY/RufusGO.git
cd RufusGO

# 2. 创建虚拟环境
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3. 安装项目（可编辑模式）
pip install -e .

# 4. 安装 Playwright 浏览器
playwright install chromium
```

## 使用方法

```bash
# 基本运行（使用默认配置和默认问题文件）
rufusgo

# 无头模式运行
rufusgo --headless

# 从第 3 个问题开始（断点续跑，0-based 索引）
rufusgo --start-from 2

# 指定自定义问题文件
rufusgo --input my_questions.csv

# 使用自定义配置文件
rufusgo --config path/to/settings.yaml

# 组合使用
rufusgo --headless --input data/input/questions.csv --start-from 1
```

### CLI 参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--config` | 配置文件路径 | `config/settings.yaml` |
| `--input` | 输入问题文件路径（覆盖配置） | 配置文件中的路径 |
| `--headless` | 无头模式（不显示浏览器窗口） | `false` |
| `--start-from` | 从第 N 个问题开始（0-based） | `0` |

## 配置说明

所有配置集中在 `config/settings.yaml`，分为以下区块：

| 区块 | 说明 | 关键字段 |
|------|------|----------|
| `browser` | 浏览器设置 | `headless`、`channel`、`viewport`、`locale` |
| `amazon` | Amazon 页面选择器 | RUFUS 按钮、输入框、响应容器等 CSS 选择器 |
| `delays` | 延迟与超时 | 打字速度、轮询间隔、流式超时、问题间隔 |
| `retry` | 重试策略 | `max_attempts`、`backoff_base_s` |
| `input` | 输入配置 | `file_path`、`question_column` |
| `output` | 输出配置 | 输出目录、截图子目录、Excel 文件名前缀 |

## 输入文件格式

CSV 文件需包含 `question` 列（也支持 `.xlsx`）：

```csv
question
What kind of customers typically look for this product?
What is this product mainly for?
Why do people like most about this product?
```

## 输出目录结构

每次运行生成独立的时间戳目录：

```
data/output/
└── run_20260226_173440/
    ├── rufus_results.xlsx      # 结果报告（含内嵌截图）
    └── screenshots/            # 原始截图文件
        ├── q1_chat.png
        ├── q1_product_1.png
        ├── q1_product_2.png
        ├── q2_chat.png
        └── ...
```

## 项目结构

```
RufusGO/
├── config/
│   └── settings.yaml           # 全局配置文件
├── data/
│   ├── input/
│   │   └── questions.csv       # 默认问题列表
│   └── output/                 # 运行结果输出目录
├── rufusgo/
│   ├── __init__.py             # 包入口，版本号
│   ├── __main__.py             # python -m rufusgo 支持
│   ├── cli.py                  # CLI 入口（click 命令定义）
│   ├── amazon/
│   │   ├── login.py            # Amazon 登录检测与引导
│   │   └── rufus.py            # RUFUS 对话交互逻辑
│   ├── browser/
│   │   ├── context.py          # Playwright 浏览器生命周期管理
│   │   └── stealth.py          # 反检测 / 指纹伪装
│   ├── capture/
│   │   └── screenshot.py       # 聊天面板与商品卡片截图
│   ├── extraction/
│   │   ├── product_extractor.py  # 商品卡片数据提取
│   │   └── response_parser.py    # RUFUS 文字响应解析
│   ├── output/
│   │   ├── excel_writer.py     # Excel 报告生成（含内嵌图片）
│   │   └── models.py           # 数据模型（RufusResult, ProductCard）
│   └── utils/
│       ├── config_loader.py    # YAML 配置加载与校验
│       ├── delays.py           # 随机延迟工具
│       ├── logger.py           # 日志配置
│       └── retry.py            # 自动重试装饰器
├── pyproject.toml              # 项目元数据与依赖
├── requirements.txt            # pip 依赖（兼容旧工作流）
├── LICENSE                     # MIT 许可证
└── README.md                   # 本文件
```

## 许可证

本项目基于 [MIT 许可证](LICENSE) 开源。
