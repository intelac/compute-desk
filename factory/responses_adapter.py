#!/usr/bin/env python3
"""Chat Completions -> OpenAI Responses API adapter, for Tantalum's OpenAI route.

OpenAI's newest models (gpt-6.x, gpt-5.5-pro) only do tool calls with reasoning
on the Responses API. Tantalum speaks Chat Completions. This adapter listens on
127.0.0.1, accepts a streaming /v1/chat/completions request, sends the
equivalent /v1/responses request, and streams the answer back as
chat.completion.chunk events: text, reasoning summary, tool calls, usage.

    OPENAI_API_KEY=... python3 factory/responses_adapter.py      # :18300
    tantalum route base-url = http://127.0.0.1:18300/v1

Env: ADAPTER_PORT (18300), REASONING_EFFORT (high), UPSTREAM (https://api.openai.com/v1).
Stateless: nothing is stored upstream (store=false) or on disk.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UPSTREAM = os.environ.get("UPSTREAM", "https://api.openai.com/v1")
EFFORT = os.environ.get("REASONING_EFFORT", "high")
PORT = int(os.environ.get("ADAPTER_PORT", "18300"))


def parts(content, role):
    """Chat content (string or parts) -> Responses content parts."""
    kind = "output_text" if role == "assistant" else "input_text"
    if content is None:
        return []
    if isinstance(content, str):
        return [{"type": kind, "text": content}]
    out = []
    for p in content:
        if p.get("type") == "text":
            out.append({"type": kind, "text": p.get("text", "")})
        elif p.get("type") == "image_url":
            url = p["image_url"]["url"] if isinstance(p.get("image_url"), dict) else p.get("image_url")
            out.append({"type": "input_image", "image_url": url})
    return out


def text_of(content):
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    return "\n".join(p.get("text", "") for p in content if p.get("type") == "text")


def translate(chat: dict) -> dict:
    instructions = []
    items = []
    for m in chat.get("messages", []):
        role = m.get("role")
        if role in ("system", "developer"):
            instructions.append(text_of(m.get("content")))
        elif role == "tool":
            items.append({"type": "function_call_output", "call_id": m.get("tool_call_id"),
                          "output": text_of(m.get("content"))})
        elif role == "assistant":
            c = parts(m.get("content"), "assistant")
            if c:
                items.append({"role": "assistant", "content": c})
            for call in m.get("tool_calls") or []:
                items.append({"type": "function_call", "call_id": call.get("id"),
                              "name": call["function"]["name"],
                              "arguments": call["function"].get("arguments") or "{}"})
        else:
            items.append({"role": "user", "content": parts(m.get("content"), "user") or [{"type": "input_text", "text": ""}]})
    body = {"model": chat["model"], "input": items, "stream": True, "store": False,
            "reasoning": {"effort": chat.get("reasoning_effort") or EFFORT, "summary": "auto"}}
    if instructions:
        body["instructions"] = "\n\n".join(instructions)
    tools = [{"type": "function", "name": t["function"]["name"],
              "description": t["function"].get("description", ""),
              "parameters": t["function"].get("parameters") or {"type": "object", "properties": {}},
              "strict": False}
             for t in chat.get("tools") or [] if t.get("type") == "function"]
    if tools:
        body["tools"] = tools
        if chat.get("tool_choice") in ("none", "auto", "required"):
            body["tool_choice"] = chat["tool_choice"]
    limit = chat.get("max_completion_tokens") or chat.get("max_tokens")
    if limit:
        # Reasoning tokens count against the output limit on this API.
        body["max_output_tokens"] = min(int(limit) * 4, 128000)
    return body


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (time.strftime("%H:%M:%S"), fmt % args))

    def do_GET(self):
        if self.path.rstrip("/").endswith("/models"):
            req = urllib.request.Request(UPSTREAM + "/models", headers={"Authorization": self.headers.get("Authorization", "")})
            with urllib.request.urlopen(req, timeout=30) as r:
                data = r.read()
            self.send_response(200)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        self.send_error(404)

    def chunk(self, model, delta=None, finish=None, usage=None):
        payload = {"id": "adapter", "object": "chat.completion.chunk", "model": model,
                   "choices": [] if delta is None and finish is None else
                   [{"index": 0, "delta": delta or {}, "finish_reason": finish}]}
        if usage is not None:
            payload["usage"] = usage
        self.send_line("data: " + json.dumps(payload))

    def send_line(self, line):
        data = (line + "\n\n").encode()
        self.wfile.write(b"%x\r\n%s\r\n" % (len(data), data))
        self.wfile.flush()

    def do_POST(self):
        chat = json.loads(self.rfile.read(int(self.headers.get("content-length", "0"))))
        body = translate(chat)
        req = urllib.request.Request(UPSTREAM + "/responses", data=json.dumps(body).encode(), method="POST",
                                     headers={"Authorization": self.headers.get("Authorization", ""),
                                              "content-type": "application/json", "accept": "text/event-stream"})
        try:
            upstream = urllib.request.urlopen(req, timeout=600)
        except urllib.error.HTTPError as e:
            data = e.read()
            self.send_response(e.code)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.send_header("transfer-encoding", "chunked")
        self.end_headers()
        model = chat["model"]
        calls = {}          # item id -> tool index
        saw_call = False
        try:
            for raw in upstream:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                ev = json.loads(line[5:].strip())
                t = ev.get("type", "")
                if t == "response.output_text.delta":
                    self.chunk(model, {"content": ev.get("delta", "")})
                elif t == "response.reasoning_summary_text.delta":
                    self.chunk(model, {"reasoning_content": ev.get("delta", "")})
                elif t == "response.reasoning_summary_part.done":
                    self.chunk(model, {"reasoning_content": "\n\n"})
                elif t == "response.output_item.added" and ev.get("item", {}).get("type") == "function_call":
                    item = ev["item"]
                    calls[item["id"]] = len(calls)
                    saw_call = True
                    self.chunk(model, {"tool_calls": [{"index": calls[item["id"]], "id": item.get("call_id"),
                                                       "type": "function",
                                                       "function": {"name": item.get("name"), "arguments": ""}}]})
                elif t == "response.function_call_arguments.delta":
                    i = calls.get(ev.get("item_id"), 0)
                    self.chunk(model, {"tool_calls": [{"index": i, "function": {"arguments": ev.get("delta", "")}}]})
                elif t in ("response.completed", "response.incomplete"):
                    r = ev.get("response", {})
                    u = r.get("usage") or {}
                    usage = {"prompt_tokens": u.get("input_tokens", 0),
                             "completion_tokens": u.get("output_tokens", 0),
                             "prompt_tokens_details": {"cached_tokens": (u.get("input_tokens_details") or {}).get("cached_tokens", 0)}}
                    if t == "response.incomplete":
                        finish = "length"
                    else:
                        finish = "tool_calls" if saw_call else "stop"
                    self.chunk(r.get("model", model), finish=finish)
                    self.chunk(r.get("model", model), usage=usage)
                elif t in ("response.failed", "error"):
                    err = ev.get("response", {}).get("error") or ev.get("error") or {"message": json.dumps(ev)[:500]}
                    self.send_line("data: " + json.dumps({"error": err}))
            self.send_line("data: [DONE]")
        finally:
            self.wfile.write(b"0\r\n\r\n")
            self.wfile.flush()
            upstream.close()


if __name__ == "__main__":
    print(f"responses adapter on 127.0.0.1:{PORT} -> {UPSTREAM} (reasoning effort {EFFORT})", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
