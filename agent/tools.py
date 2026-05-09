"""
Agent 可用的工具集。每个工具是一个普通 Python 函数,
并在 TOOLS 中声明其 schema(供 LLM 理解调用方式)。
"""
import os
import subprocess
from pathlib import Path


def read_file(path: str) -> str:
    p = Path(path).expanduser()
    if not p.exists():
        return f"[ERROR] File not found: {path}"
    if p.stat().st_size > 200_000:
        return f"[ERROR] File too large (>200KB): {path}"
    return p.read_text(encoding="utf-8", errors="replace")


def write_file(path: str, content: str) -> str:
    p = Path(path).expanduser()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return f"[OK] Wrote {len(content)} chars to {path}"


def list_dir(path: str = ".") -> str:
    p = Path(path).expanduser()
    if not p.exists():
        return f"[ERROR] Not found: {path}"
    entries = []
    for item in sorted(p.iterdir()):
        kind = "DIR " if item.is_dir() else "FILE"
        entries.append(f"{kind} {item.name}")
    return "\n".join(entries) if entries else "(empty)"


def run_shell(command: str) -> str:
    """在当前工作目录执行 shell 命令。生产环境请加白名单/沙箱。"""
    try:
        result = subprocess.run(
            command, shell=True, capture_output=True, text=True, timeout=30
        )
        out = (result.stdout or "") + (result.stderr or "")
        return out.strip()[:4000] or "(no output)"
    except subprocess.TimeoutExpired:
        return "[ERROR] Command timed out (30s)"


# 工具注册表:名字 -> (函数, 描述)
TOOLS = {
    "read_file": {
        "func": read_file,
        "desc": "读取文本文件。参数: path(文件路径)",
    },
    "write_file": {
        "func": write_file,
        "desc": "写入文本文件(覆盖)。参数: path(路径), content(内容)",
    },
    "list_dir": {
        "func": list_dir,
        "desc": "列出目录内容。参数: path(目录路径,默认当前)",
    },
    "run_shell": {
        "func": run_shell,
        "desc": "执行 shell 命令。参数: command(命令字符串)",
    },
}


def render_tools_prompt() -> str:
    lines = ["你可以调用以下工具:"]
    for name, meta in TOOLS.items():
        lines.append(f"- {name}: {meta['desc']}")
    return "\n".join(lines)


def call_tool(name: str, args: dict) -> str:
    if name not in TOOLS:
        return f"[ERROR] Unknown tool: {name}"
    try:
        return str(TOOLS[name]["func"](**args))
    except TypeError as e:
        return f"[ERROR] Bad arguments for {name}: {e}"
    except Exception as e:
        return f"[ERROR] {type(e).__name__}: {e}"
