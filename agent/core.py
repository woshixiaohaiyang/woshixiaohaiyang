"""
ReAct 风格的 Agent 循环。

模型被要求输出 JSON:
  {"thought": "...", "action": "tool_name", "args": {...}}
或最终回答:
  {"thought": "...", "final_answer": "..."}

我们解析 JSON,执行工具,把结果喂回模型,直到拿到 final_answer
或达到最大步数。
"""
import json
import re
from .llm import LLM
from .tools import render_tools_prompt, call_tool


SYSTEM_PROMPT = """你是一个自主执行任务的 AI Agent。

{tools}

每一步只输出**一个 JSON 对象**,不要有其他文字、不要用 markdown 代码块包裹。

调用工具时:
{{"thought": "我要做什么以及为什么", "action": "工具名", "args": {{"参数名": "参数值"}}}}

当任务完成、可以回答用户时:
{{"thought": "总结", "final_answer": "给用户的最终回答"}}

规则:
1. 一次只调用一个工具
2. 遇到错误先分析再重试,不要无限循环
3. 不确定时先用 list_dir / read_file 探查
4. 最终回答要简洁、可读
"""


def _extract_json(text: str) -> dict:
    """从模型输出中尽可能鲁棒地抽取一个 JSON 对象。"""
    text = text.strip()
    # 去掉可能的 markdown fence
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.MULTILINE).strip()
    # 直接尝试
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # 找第一个 { ... } 块
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
    raise ValueError(f"Cannot parse JSON from model output:\n{text}")


class Agent:
    def __init__(self, max_steps: int = 15, verbose: bool = True):
        self.llm = LLM()
        self.max_steps = max_steps
        self.verbose = verbose

    def run(self, user_task: str) -> str:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT.format(tools=render_tools_prompt())},
            {"role": "user", "content": user_task},
        ]

        for step in range(1, self.max_steps + 1):
            if self.verbose:
                print(f"\n── Step {step} ──")

            raw = self.llm.chat(messages)
            try:
                decision = _extract_json(raw)
            except ValueError as e:
                if self.verbose:
                    print(f"[parse error] {e}")
                # 让模型修正
                messages.append({"role": "assistant", "content": raw})
                messages.append({
                    "role": "user",
                    "content": "你的输出不是合法 JSON,请只输出一个 JSON 对象,不要别的内容。",
                })
                continue

            if self.verbose:
                print(f"thought: {decision.get('thought', '')}")

            if "final_answer" in decision:
                return decision["final_answer"]

            action = decision.get("action")
            args = decision.get("args", {}) or {}
            if self.verbose:
                print(f"action:  {action}({args})")

            observation = call_tool(action, args)
            if self.verbose:
                preview = observation if len(observation) < 300 else observation[:300] + "..."
                print(f"result:  {preview}")

            # 把这一步的思考 + 观察结果加入上下文
            messages.append({"role": "assistant", "content": json.dumps(decision, ensure_ascii=False)})
            messages.append({"role": "user", "content": f"工具执行结果:\n{observation}"})

        return "[Agent] 达到最大步数仍未完成任务。"
