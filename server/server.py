import json
from flask_cors import CORS
from flask import Flask, Response, jsonify, request, stream_with_context
from openai import OpenAI

MODEL = "Qwen2.5-7B-ecom-v2"
UPSTREAM = "http://127.0.0.1:24222/v1"
client = OpenAI(api_key="EMPTY", base_url=UPSTREAM)
app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}}, supports_credentials=False)

@app.get("/health")
def health():
    return jsonify({"status": "ok", "upstream": UPSTREAM, "model": MODEL})

@app.post("/chat")
def chat():
    data = request.get_json(silent=True) or {}
    request_id = data.get("request_id")
    phone_number = data.get("phone_number")
    query = data.get("query")
    if not request_id or not phone_number or not query:
        return jsonify({"error": "Missing required fields"}), 400

    def generate():
        try:
            stream = client.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content": query}],
                temperature=0.1,
                max_tokens=128,
                stream=True,
            )
            for chunk in stream:
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta.content
                if not delta:
                    continue
                yield json.dumps(
                    {"request_id": request_id, "phone_number": phone_number, "response": delta},
                    ensure_ascii=False,
                ) + "\n"
        except Exception as e:
            yield json.dumps({"request_id": request_id, "error": str(e)}, ensure_ascii=False) + "\n"

    return Response(stream_with_context(generate()), content_type="application/json")


@app.post("/chat_all")
def chat_all():
    data = request.get_json(silent=True) or {}
    request_id = data.get("request_id") or data.get("id") or "0"
    phone_number = data.get("phone_number") or data.get("phone") or ""
    query = data.get("query") or data.get("question") or data.get("message") or ""
    if not query:
        if isinstance(data.get("messages"), list) and data["messages"]:
            query = data["messages"][-1].get("content", "")
    if not query:
        return jsonify({"code": 1, "error": "empty query"}), 400
    try:
        resp = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": query}],
            temperature=0.1, max_tokens=128,
        )
        text = resp.choices[0].message.content
        return jsonify({
            "code": 0,
            "request_id": request_id,
            "phone_number": phone_number,
            "response": text,
            "answer": text,
            "content": text,
            "data": {"answer": text, "content": text, "response": text},
            "choices": [{"index": 0, "message": {"role": "assistant", "content": text},
                         "finish_reason": "stop"}],
        })
    except Exception as e:
        return jsonify({"code": 1, "request_id": request_id, "error": str(e)})


@app.post("/chat_sse")
def chat_sse():
    data = request.get_json(silent=True) or {}
    query = data.get("query") or data.get("question") or ""
    if not query and isinstance(data.get("messages"), list) and data["messages"]:
        query = data["messages"][-1].get("content", "")
    if not query:
        return jsonify({"error": "empty query"}), 400

    def sse():
        try:
            stream = client.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content": query}],
                temperature=0.1, max_tokens=128, stream=True,
            )
            for chunk in stream:
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta.content
                if not delta:
                    continue
                obj = {"choices": [{"index": 0, "delta": {"content": delta},
                                    "finish_reason": None}]}
                yield "data: " + json.dumps(obj, ensure_ascii=False) + "\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield "data: " + json.dumps({"error": str(e)}, ensure_ascii=False) + "\n\n"

    return Response(sse(), content_type="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=20003, threaded=True)
