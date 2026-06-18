# 🎓 AI-PaperFormatter (智能论文排版助手)

## 📖 项目简介
AI-PaperFormatter 是一个基于大语言模型（LLM）的自动化学术论文排版系统。它能够理解用户的自然语言排版指令（如“正文用楷体，英文用 Arial”），或者根据预设的学校论文规范，将纯文本草稿自动转换为格式完美的 Word 文档。

本项目解决了传统排版中“中西文字体分离设置”、“复杂格式调整繁琐”等痛点，实现了从规则解析到文档生成的全链路自动化。

---

## 🚀 快速开始

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 配置环境变量
项目通过 `.env` 文件读取智谱 AI 的密钥。复制示例文件并填入你自己的 Key：
```bash
cp .env.example .env
# 然后编辑 .env，把 ZHIPUAI_API_KEY 改成你在 https://open.bigmodel.cn 申请的真实 Key
```
其中 `ZHIPUAI_API_KEY` 为必填项，其余变量可使用默认值。

### 3. 启动后端服务
```bash
uvicorn app.main:app --reload
```
默认监听 `http://127.0.0.1:8000`，可访问 `/docs` 查看交互式 API 文档。

### 4. 启动前端 (可选)
```bash
streamlit run web_demo.py
```

### 5. 学校规则预设
`data/rules/` 下放置各学校的静态格式规范 JSON，文件名即 `school_id`。
内置示例：
* `default.json`：通用中文论文兜底规范。
* `shenyang_aero.json`：沈阳航空航天大学本科毕业设计(论文)格式规范（标题黑体三号/四号、正文宋体小四、1.5 倍行距）。

调用 `/generate` 接口时把 `school_id` 设为 `shenyang_aero` 即可套用该规范。

---

## ✨ 核心功能

### 1. 🤖 双模型智能引擎 (Dual-Model Engine)
* **C-Model (Config Engine)**: 负责解析排版规则。支持从自然语言指令中提取字体、字号、行距、对齐方式等参数。
    * *亮点*: 内置强大的**字体映射系统**，能自动将口语化的“楷体”、“小四”转换为系统可识别的 `KaiTi` 和 `12.0pt`。
* **B-Model (Block Engine)**: 负责内容结构化。自动识别文章中的标题、正文、图片说明，并进行结构化切分，同时具备 JSON 格式容错和符号转义能力。

### 2. 🔠 中西文双字体独立控制 (Smart Dual-Font Rendering)
突破了普通 Word 库的限制，实现了**中英文字体分离渲染**：
* 支持“双通道”指定：例如中文使用 **宋体**，英文/数字使用 **Times New Roman**。
* 支持智能回退策略：如果用户未指定英文字体，系统会根据中文字体类型（衬线/无衬线）自动匹配最合适的英文字体（如黑体配 Arial，宋体配 Times）。

### 3. ⚙️ 配置驱动架构 (Config-Driven Architecture)
* **外部化配置**: 字体映射表（`font_config.json`）与代码逻辑分离，无需修改代码即可扩展支持新字体（如“方正小篆”）。
* **动态加载**: 系统启动时自动加载最新的字体和字号配置，具备极强的扩展性。

### 4. 📄 所见即所得的文档生成
* 基于 `python-docx` 深度定制的渲染器，直接操作 Word底层 XML (`w:eastAsia`)，确保格式在任何设备上打开都标准统一。

---

## 🛠 技术栈 (Tech Stack)

### 核心语言
* **Python 3.10+**: 项目开发语言。

### Web 框架 & API
* **FastAPI**: 高性能后端 API 框架，提供 RESTful 接口。
* **Uvicorn**: ASGI 服务器，负责承载后端服务。
* **Streamlit**: 前端交互界面，提供文件上传、指令输入和实时反馈。

### AI & LLM 生态
* **LangChain**: 大模型应用开发框架，管理 Prompt Template 和 Chain。
* **ZhipuAI (GLM-4)**: 智谱 AI 大模型，提供强大的语义理解和 JSON 格式化输出能力。
* **Pydantic**: 数据结构定义与校验，确保排版参数的类型安全。

### 文档处理
* **python-docx**: 用于生成 `.docx` 文件。
* **lxml / OpenXML**: 用于处理 Word 文档底层的 XML 命名空间，实现中西文分体设置。

### 工具与规范
* **JSON**: 数据交换格式。
* **Requests**: 前后端通信。

---

## 📂 项目结构概览

```text
AI-PaperFormatter/
├── app/
│   ├── api/            # API 路由定义
│   ├── core/           # 核心配置与合并逻辑
│   ├── engine/         # AI 引擎核心
│   │   ├── llm_engine.py   # 大模型交互 (C-Model & B-Model)
│   │   └── renderer.py     # Word 渲染器 (含双字体逻辑)
│   ├── models/         # Pydantic 数据模型 (Schema)
│   └── main.py         # 后端启动入口
├── data/
│   ├── font_config.json    # 字体/字号映射配置文件
│   └── rules/              # 学校预设规则库
├── web_demo.py         # Streamlit 前端页面
├── requirements.txt    # 项目依赖列表
└── README.md           # 项目说明文档





![2442a7cb9a298fc16efd923771856b8e](https://github.com/user-attachments/assets/f5a5da7d-2665-4b36-8162-e9704fc65878)
作者微信：liuliangka985211
