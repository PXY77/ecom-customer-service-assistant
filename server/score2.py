import json, sys, statistics
from difflib import SequenceMatcher
path = sys.argv[1] if len(sys.argv) > 1 else \
  "/HOME/airecruitas_qding/airecruitas_qding_3/HDD_POOL/home/pengxinyu/outputs/predict_ecom_test/generated_predictions.jsonl"
rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]

def g(d, ks):
    for k in ks:
        if d.get(k): return str(d[k])
    return ""

def chars(s):
    return set(s.replace(" ", ""))

n = 0; f1s = []; ref_len = []; pred_len = []
for r in rows:
    ref, pred = g(r, ["label", "output"]), g(r, ["predict", "prediction"])
    if not ref: continue
    n += 1
    ref_len.append(len(ref)); pred_len.append(len(pred))
    A, B = chars(ref), chars(pred)
    if not A or not B:
        f1s.append(0.0); continue
    inter = len(A & B)
    p = inter / len(B); rcl = inter / len(A)
    f1s.append(0 if p + rcl == 0 else 2 * p * rcl / (p + rcl))

print(f"样本数: {n}")
print(f"字符级 F1 均值: {statistics.mean(f1s):.3f}")
print(f"F1 >= 0.3 的比例: {sum(1 for x in f1s if x >= 0.3)/n:.1%}")
print(f"F1 >= 0.5 的比例: {sum(1 for x in f1s if x >= 0.5)/n:.1%}")
print(f"标准答案平均长度: {statistics.mean(ref_len):.1f} 字")
print(f"预测平均长度: {statistics.mean(pred_len):.1f} 字   ← 明显偏短说明模型退化成通用话术")
