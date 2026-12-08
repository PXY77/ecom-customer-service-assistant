"""本地离线调用微调模型（不依赖任何服务器/网络）。

用法：
  python chat.py              交互对话
  python chat.py 今天还发货不   单次提问
"""
import json
import sys
import time
import urllib.request

URL = "http://127.0.0.1:8080/v1/chat/completions"
MODEL = "Qwen2.5-7B-ecom-v2"


def ask(q: str) -> str:
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "user", "content": q}],
        "temperature": 0.1,
        "top_p": 0.9,
        "repeat_penalty": 1.1,
        "max_tokens": 96,
    }).encode()
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            d = json.loads(r.read().decode())
    except Exception as e:
        return f"[请求失败] {e}   （先运行 启动演示.bat）"
    txt = d["choices"][0]["message"]["content"].strip()
    n = d.get("usage", {}).get("completion_tokens", 0)
    dt = time.time() - t0
    return f"{txt}\n    （{n} tokens / {dt:.1f}s ≈ {n / dt:.1f} tok/s）" if dt else txt


def main():
    if len(sys.argv) > 1:
        print(ask(" ".join(sys.argv[1:])))
        return
    print("本地电商客服模型已就绪（Qwen2.5-7B-Instruct + LoRA 微调，Q4_K_M）。")
    print("输入问题回车，直接回车退出。\n")
    while True:
        try:
            q = input("顾客：").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not q:
            break
        print("客服：" + ask(q) + "\n")


if __name__ == "__main__":
    main()
