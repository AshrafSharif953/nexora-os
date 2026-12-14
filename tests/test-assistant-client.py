#!/usr/bin/env python3
"""Headless test for the NEXORA Assistant provider client.

Runs a fake Ollama server and a fake OpenAI-compatible server in-process, then
drives the real client functions from nexora-assistant.py against them. No GTK,
no network, no model.

    python3 tests/test-assistant-client.py
"""
import http.server
import importlib.util
import json
import os
import stat
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(HERE, "..", "ai", "nexora-assistant", "nexora-assistant.py")


class FakeProvider(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, *args):
        pass

    def _json(self, obj, status=200):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/tags":
            self._json({"models": [{"name": "test-model:latest"}]})
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        payload = json.loads(self.rfile.read(length) or b"{}")
        if self.path == "/api/chat":
            if payload.get("model") != "test-model:latest":
                self._json({"error": "model not found"}, 404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson")
            self.end_headers()
            for piece in ["مرحبا", " بالعالم"]:
                self.wfile.write((json.dumps(
                    {"message": {"content": piece}, "done": False}) + "\n").encode("utf-8"))
                self.wfile.flush()
            self.wfile.write((json.dumps(
                {"message": {"content": ""}, "done": True}) + "\n").encode("utf-8"))
        elif self.path == "/v1/chat/completions":
            if not (self.headers.get("Authorization") or "").startswith("Bearer "):
                self._json({"error": "missing key"}, 401)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for piece in ["أهلا", " بك"]:
                self.wfile.write(("data: " + json.dumps(
                    {"choices": [{"delta": {"content": piece}}]}) + "\n\n").encode("utf-8"))
                self.wfile.flush()
            self.wfile.write(b"data: [DONE]\n\n")
        else:
            self._json({"error": "not found"}, 404)


def load_module():
    home = tempfile.mkdtemp(prefix="nexora-test-home-")
    os.environ["HOME"] = home
    spec = importlib.util.spec_from_file_location("nexora_assistant", APP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, home


def main():
    mod, home = load_module()
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeProvider)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % port
    failures = []

    def check(name, condition, detail=""):
        if condition:
            print("ok:   %s" % name)
        else:
            print("FAIL: %s %s" % (name, detail))
            failures.append(name)

    # 1. model discovery
    try:
        models = mod.ollama_models(base)
        check("ollama_models lists the model", models == ["test-model:latest"], str(models))
    except Exception as exc:  # noqa: BLE001
        check("ollama_models lists the model", False, repr(exc))

    # 2. streaming chat, token by token
    tokens = []
    try:
        text = mod.ollama_chat(base, "test-model:latest",
                               [{"role": "user", "content": "hi"}], tokens.append)
        check("ollama_chat streams tokens", tokens == ["مرحبا", " بالعالم"], str(tokens))
        check("ollama_chat returns the full text", text == "مرحبا بالعالم", repr(text))
    except Exception as exc:  # noqa: BLE001
        check("ollama_chat streams tokens", False, repr(exc))

    # 3. a model Ollama does not have produces a readable error, not a crash
    try:
        mod.ollama_chat(base, "missing-model", [{"role": "user", "content": "hi"}], lambda _t: None)
        check("missing model raises ProviderError", False, "no error raised")
    except mod.ProviderError as exc:
        check("missing model raises ProviderError", "missing-model" in str(exc), str(exc))

    # 4. cloud provider streaming
    cloud_tokens = []
    try:
        text = mod.openai_chat(base + "/v1", "gpt-test", "sk-test",
                               [{"role": "user", "content": "hi"}], cloud_tokens.append)
        check("openai_chat streams tokens", cloud_tokens == ["أهلا", " بك"], str(cloud_tokens))
        check("openai_chat returns the full text", text == "أهلا بك", repr(text))
    except Exception as exc:  # noqa: BLE001
        check("openai_chat streams tokens", False, repr(exc))

    # 5. cloud without a key is refused with a message the user can act on
    try:
        mod.openai_chat(base + "/v1", "gpt-test", "", [{"role": "user", "content": "hi"}],
                        lambda _t: None)
        check("openai_chat without a key raises ProviderError", False, "no error raised")
    except mod.ProviderError as exc:
        check("openai_chat without a key raises ProviderError", bool(str(exc)), str(exc))

    # 6. probe: nothing running, no key -> "none" plus a reason
    dead = "http://127.0.0.1:9"  # discard port, nothing listens
    provider, detail, _ = mod.probe({"provider": "auto", "ollama_url": dead,
                                     "cloud_url": "", "cloud_model": ""})
    check("probe with nothing available returns none", provider == "none", provider)
    check("probe explains why in words", len(detail) > 10, detail)

    # 7. probe: fake Ollama running -> "ollama"
    provider, detail, models = mod.probe({"provider": "auto", "ollama_url": base,
                                          "cloud_url": "", "cloud_model": ""})
    check("probe finds Ollama", provider == "ollama", provider)

    # 8. config file is private
    mod.save_config({"provider": "auto", "api_key": "sk-secret"})
    mode = stat.S_IMODE(os.stat(os.path.join(home, ".config", "nexora", "assistant.json")).st_mode)
    check("config file is 0600", mode == 0o600, oct(mode))

    # 9. conversation history: save, list, load, delete
    mod.save_chat("20260101-000001", [{"role": "system", "content": "sys"},
                                      {"role": "user", "content": "أول سؤال"}])
    mod.save_chat("20260101-000002", [{"role": "system", "content": "sys"},
                                      {"role": "user", "content": "سؤال أحدث"}])
    chats = mod.list_chats()
    check("history lists saved conversations", len(chats) == 2, str(chats))
    check("history is newest first", chats and chats[0][0] == "20260101-000002", str(chats))
    check("history title comes from the first user message",
          chats and chats[0][1] == "سؤال أحدث", str(chats))
    loaded = mod.load_chat("20260101-000001")
    check("history loads the messages back", loaded and loaded[1]["content"] == "أول سؤال",
          str(loaded))
    mode = stat.S_IMODE(os.stat(mod.chat_path("20260101-000001")).st_mode)
    check("chat file is 0600", mode == 0o600, oct(mode))
    check("history deletes a conversation", mod.delete_chat("20260101-000001") is True)
    check("deleted conversation is gone", len(mod.list_chats()) == 1, str(mod.list_chats()))

    # 10. context trimming
    long_messages = [{"role": "system", "content": "sys"}]
    for index in range(10):
        long_messages.append({"role": "user", "content": "x" * 100 + str(index)})
    trimmed, dropped = mod.trim_context(long_messages, 500)
    check("trimming drops older messages", dropped > 0, str(dropped))
    check("trimming keeps the system prompt", trimmed[0]["role"] == "system", str(trimmed[0]))
    check("trimming keeps the newest message", trimmed[-1]["content"].endswith("9"),
          str(trimmed[-1]))
    check("trimming respects the budget",
          sum(len(m["content"]) for m in trimmed) <= 500 + 3,
          str(sum(len(m["content"]) for m in trimmed)))
    huge = [{"role": "system", "content": "s"}, {"role": "user", "content": "y" * 5000}]
    trimmed, dropped = mod.trim_context(huge, 200)
    check("trimming always keeps the last message even if it is over budget",
          len(trimmed) == 2 and trimmed[-1]["content"].startswith("y"), str(len(trimmed)))

    server.shutdown()
    if failures:
        print("test-assistant-client: FAILED (%d)" % len(failures))
        return 1
    print("test-assistant-client: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
