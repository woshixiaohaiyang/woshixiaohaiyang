# Minimal Local AI Agent

一个最小、可本地运行、可切换任意 LLM 的代码 Agent 脚手架。
无重型框架依赖,核心代码约 300 行,适合作为你自己 Agent 的起点。

## 特性

- **本地优先**: 默认配合 [Ollama](https://ollama.com/) 使用,全程离线
- **一键切换**: OpenAI / DeepSeek / 智谱 / 通义 / Kimi / 硅基流动等 OpenAI 兼容服务全部支持
- **ReAct 循环**: 模型自主规划 → 调用工具 → 观察结果 → 继续或回答
- **内置工具**: 读文件、写文件、列目录、执行 shell

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 LLM

```bash
cp .env.example .env
```

**方式 A: 本地 Ollama(推荐,零成本)**

```bash
# 先安装 Ollama: https://ollama.com/download
ollama pull qwen2.5-coder:7b
ollama serve
```

保持 `.env` 里 `LLM_PROVIDER=ollama` 即可。

**方式 B: DeepSeek(便宜,效果好)**

编辑 `.env`:
```
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=你的key
```

**方式 C: 任意 OpenAI 兼容服务**

```
LLM_PROVIDER=custom
CUSTOM_BASE_URL=https://api.xxx.com/v1
CUSTOM_API_KEY=sk-xxx
CUSTOM_MODEL=your-model
```

### 3. 运行

```bash
# 单条任务
python main.py "在 ./demo 下创建 hello.py 打印 Hello World,然后运行它"

# 交互模式
python main.py
```

## 目录结构

```
.
├── main.py              CLI 入口
├── agent/
│   ├── llm.py           统一 LLM 客户端(OpenAI 兼容协议)
│   ├── tools.py         工具定义 + 注册表
│   └── core.py          ReAct 循环
├── requirements.txt
└── .env.example
```

## 如何扩展

### 加一个新工具

编辑 `agent/tools.py`:

```python
def fetch_url(url: str) -> str:
    import requests
    return requests.get(url, timeout=10).text[:2000]

TOOLS["fetch_url"] = {
    "func": fetch_url,
    "desc": "抓取 URL 内容。参数: url",
}
```

模型下一轮就能自动使用它。

### 换成 Function Calling

当前用的是 prompt 里嵌 JSON 的老派做法,好处是**所有模型都能跑**。
如果你只用 GPT-4 / Claude / Qwen-Max 这类原生支持 tool_calls 的模型,
可以把 `agent/core.py` 里的 JSON 解析换成 `response.choices[0].message.tool_calls`,更稳定。

## 安全提醒

`run_shell` 会直接执行命令。生产环境请:
- 加命令白名单
- 跑在 Docker / Firecracker 沙箱里
- 或者直接删掉这个工具
