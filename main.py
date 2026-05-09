"""
CLI 入口。
用法:
  python main.py "帮我在 ./demo 目录下创建一个 hello.py,打印 Hello World"
  python main.py           # 进入交互模式
"""
import sys
from dotenv import load_dotenv
from agent.core import Agent

load_dotenv()


def main():
    agent = Agent(max_steps=15, verbose=True)

    if len(sys.argv) > 1:
        task = " ".join(sys.argv[1:])
        answer = agent.run(task)
        print("\n=== Final Answer ===")
        print(answer)
        return

    print("AI Agent (输入 exit 退出)")
    while True:
        try:
            task = input("\n>>> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not task:
            continue
        if task.lower() in {"exit", "quit"}:
            break
        answer = agent.run(task)
        print("\n=== Final Answer ===")
        print(answer)


if __name__ == "__main__":
    main()
