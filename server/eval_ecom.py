import json
from difflib import SequenceMatcher
from llamafactory.chat import ChatModel
from llamafactory.hparams import get_infer_args
H = "/HOME/airecruitas_qding/airecruitas_qding_3/HDD_POOL/home/pengxinyu"
args = get_infer_args(H + "/configs/infer_ecom_v2.yaml")   # 直接吃 yaml
m = ChatModel(args)
items = json.load(open(H + "/LLaMA-Factory/data/ecom_test.json", encoding="utf-8"))[:20]
e = 0
for i, it in enumerate(items, 1):
    msgs = ([{"role": "system", "content": it["system"]}] if it.get("system") else []) + [{"role": "user", "content": it["instruction"] + (it.get("input") or "")}]
    p = m.chat(msgs)[0].response_text.strip()
    r = it["output"]
    e += (p == r)
    print(f"[{i}] 标准:{r} | 预测:{p} | sim={SequenceMatcher(None, r, p).ratio():.2f}", flush=True)
print(f"\n完全匹配 {e}/{len(items)} = {e/len(items):.0%}", flush=True)
