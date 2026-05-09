"""
统一 LLM 客户端。所有 provider 都通过 OpenAI 兼容协议调用。
- Ollama: 本地,无需 key
- OpenAI / DeepSeek / 任意 OpenAI 兼容服务
"""
import os
import json
import requests
from typing import Iterator


class LLM:
    def __init__(self):
        provider = os.getenv("LLM_PROVIDER", "ollama").lower()

        if provider == "ollama":
            self.base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
            self.api_key = "ollama"  # Ollama 不校验 key
            self.model = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")
        elif provider == "openai":
            self.base_url = "https://api.openai.com/v1"
            self.api_key = os.getenv("OPENAI_API_KEY", "")
            self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        elif provider == "deepseek":
            self.base_url = "https://api.deepseek.com/v1"
            self.api_key = os.getenv("DEEPSEEK_API_KEY", "")
            self.model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
        elif provider == "custom":
            self.base_url = os.getenv("CUSTOM_BASE_URL", "")
            self.api_key = os.getenv("CUSTOM_API_KEY", "")
            self.model = os.getenv("CUSTOM_MODEL", "")
        else:
            raise ValueError(f"Unknown LLM_PROVIDER: {provider}")

        self.provider = provider

    def chat(self, messages: list, stream: bool = False) -> str:
        """调用 chat completions 接口,返回完整回复文本。"""
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.2,
            "stream": stream,
        }

        if not stream:
            resp = requests.post(url, headers=headers, json=payload, timeout=120)
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]

        # 流式输出
        chunks = []
        with requests.post(url, headers=headers, json=payload, stream=True, timeout=300) as resp:
            resp.raise_for_status()
            for line in resp.iter_lines():
                if not line or not line.startswith(b"data: "):
                    continue
                data = line[6:].decode("utf-8")
                if data.strip() == "[DONE]":
                    break
                try:
                    delta = json.loads(data)["choices"][0]["delta"].get("content", "")
                except (KeyError, json.JSONDecodeError):
                    continue
                if delta:
                    print(delta, end="", flush=True)
                    chunks.append(delta)
            print()
        return "".join(chunks)
