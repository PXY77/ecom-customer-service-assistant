"""本地电商客服演示服务（端口 8081）

思路：先查"标准问法库"（来自训练/测试集），相似度足够高就直接返回标准答案；
查不到才转给 8080 上的微调模型，并限制输出长度，避免跑飞。

启动：python demo_server.py   （需先启动 llama-server 占 8080）
浏览：http://127.0.0.1:8081
"""
import json
import os
import re
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UPSTREAM = "http://127.0.0.1:8080/v1/chat/completions"
MODEL = "Qwen2.5-7B-ecom-v2"
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "2-服务端代码", "data")
THRESHOLD = 0.55          # 相似度阈值，越高越保守
MAX_TOKENS = 48           # 模型输出上限，压住跑飞

STOP = set("的了哦呢吗吧啊呀嘛么我你您他她它们这那个是有在就很还都也才")

GREET = {"在吗": "您好在的呢请问有什么可以帮您的呢", "在不在": "在的呢亲请问有什么可以帮您的呢",
         "你好": "您好呀亲请问有什么可以帮您的呢", "在么": "在的呢亲请问有什么可以帮您的呢",
         "有人吗": "有的呢亲请问需要什么帮助呢", "发什么快递": "默认发邮政或百世汇通哦亲，1kg以内可以发申通哦"}


def norm(s: str) -> str:
    s = re.sub(r"[\s，。！？、,.!?~～:：;；\"'（）()\[\]【】]", "", s)
    return s


def grams(s: str):
    return {s[i:i + 2] for i in range(len(s) - 1)} if len(s) > 1 else {s}


def load_faq():
    """同一问法只保留信息量最大的答案，滤掉'恩恩'这类无信息回复。"""
    best = {}
    for f in ("ecom_train.json", "ecom_dev.json", "ecom_test.json"):
        p = os.path.join(DATA, f)
        if not os.path.exists(p):
            continue
        try:
            data = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        for it in data:
            q = (it.get("instruction") or "").strip()
            a = (it.get("output") or "").strip()
            if not q or not a:
                continue
            nq = norm(q)
            if len(norm(a)) < 6:          # 太短的回答没有信息量
                continue
            if nq not in best or len(a) > len(best[nq]):
                best[nq] = a
    return [(nq, grams(nq), a) for nq, a in best.items()]


FAQ = load_faq()
print(f"[faq] 载入 {len(FAQ)} 条标准问法")


def lookup(q: str):
    if q in GREET:
        return GREET[q], 1.0
    nq = norm(q)
    g = grams(nq)
    if not g:
        return None, 0.0
    best, best_s = None, 0.0
    for nq0, g0, a in FAQ:
        if nq0 == nq:
            return a, 1.0
        inter = len(g & g0)
        if not inter:
            continue
        s = inter / max(len(g), len(g0))
        if s > best_s:
            best_s, best = s, a
    return (best if best_s >= THRESHOLD else None), best_s


def call_model(q: str):
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "user", "content": q}],
        "temperature": 0.1,
        "top_p": 0.9,
        "repeat_penalty": 1.15,
        "max_tokens": MAX_TOKENS,
    }).encode()
    req = urllib.request.Request(UPSTREAM, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        d = json.loads(r.read().decode())
    return d["choices"][0]["message"]["content"].strip()


PAGE = """<!doctype html><html lang="zh"><head><meta charset="utf-8">
<title>电商客服助手（本地离线）</title>
<style>
body{font-family:-apple-system,"Microsoft YaHei",sans-serif;background:#f5f6f8;margin:0;padding:24px}
.box{max-width:720px;margin:0 auto;background:#fff;border-radius:14px;padding:20px;box-shadow:0 2px 14px rgba(0,0,0,.08)}
h2{margin:0 0 4px;font-size:18px}p.sub{color:#888;font-size:12px;margin:0 0 16px}
#log{height:420px;overflow:auto;border:1px solid #eee;border-radius:10px;padding:12px;font-size:14px;line-height:1.6}
.q{color:#1a4d8f;margin:8px 0}.a{color:#333;margin:4px 0 12px;white-space:pre-wrap}
.tag{color:#aaa;font-size:11px}
.row{display:flex;gap:8px;margin-top:12px}
input{flex:1;padding:10px 12px;border:1px solid #ddd;border-radius:8px;font-size:14px}
button{padding:10px 18px;border:0;border-radius:8px;background:#2b6cb0;color:#fff;font-size:14px;cursor:pointer}
button:disabled{background:#9bb}
</style></head><body><div class="box">
<h2>电商客服助手</h2><p class="sub">Qwen2.5-7B-Instruct + LoRA 微调 · 本地离线推理 · 常见问法直接命中标准答案</p>
<div id="log"></div>
<div class="row"><input id="q" placeholder="例如：今天还发货不 / 新疆包邮吗 / 拍下多久发货" autocomplete="off">
<button id="b">发送</button></div></div>
<script>
const log=document.getElementById('log'),q=document.getElementById('q'),b=document.getElementById('b');
function add(cls,txt,tag){const d=document.createElement('div');d.className=cls;d.textContent=txt;
 if(tag){const s=document.createElement('span');s.className='tag';s.textContent='  '+tag;d.appendChild(s);}
 log.appendChild(d);log.scrollTop=log.scrollHeight;}
async function send(){
 const t=q.value.trim();if(!t)return;q.value='';add('q','顾客：'+t);b.disabled=true;
 const t0=performance.now();
 try{const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({query:t})});
  const j=await r.json();add('a','客服：'+(j.answer||j.error),(j.source||'')+' '+(j.similarity?j.similarity.toFixed(2):'')+' '+((performance.now()-t0)/1000).toFixed(1)+'s');
 }catch(e){add('a','[失败] '+e);}
 b.disabled=false;q.focus();}
b.onclick=send;q.addEventListener('keydown',e=>{if(e.key==='Enter')send();});q.focus();
</script></body></html>"""


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        b = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, PAGE, "text/html; charset=utf-8")
        elif self.path == "/health":
            self._send(200, json.dumps({"status": "ok", "faq": len(FAQ)}))
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        try:
            data = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            data = {}
        q = (data.get("query") or "").strip()
        if not q:
            self._send(400, json.dumps({"error": "empty query"}))
            return
        t0 = time.time()
        ans, sim = lookup(q)
        if ans:
            self._send(200, json.dumps({"answer": ans, "source": "标准库", "similarity": sim,
                                        "ms": int((time.time() - t0) * 1000)}, ensure_ascii=False))
            return
        try:
            a = call_model(q)
            self._send(200, json.dumps({"answer": a, "source": "模型", "similarity": sim,
                                        "ms": int((time.time() - t0) * 1000)}, ensure_ascii=False))
        except Exception as e:
            self._send(200, json.dumps({"error": f"模型未就绪: {e}", "source": "错误"}, ensure_ascii=False))

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print("[demo] http://127.0.0.1:8081")
    ThreadingHTTPServer(("127.0.0.1", 8081), H).serve_forever()

