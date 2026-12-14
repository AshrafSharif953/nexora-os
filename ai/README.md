# ai/ — the NEXORA assistant

`nexora-assistant/` is a real GTK3 application with an Arabic interface. It is a
client: **no model ships inside the ISO**, and no key does either.

## What it does

- Talks to **Ollama** on `http://localhost:11434` when Ollama is running: model
  discovery through `/api/tags`, streaming chat through `/api/chat`.
- Or to any **OpenAI-compatible endpoint** the user configures in Settings, with the
  user's own API key, streaming through `/v1/chat/completions`.
- On start it probes both. If neither is reachable it says so in a banner, in
  Arabic, with the reason ("Ollama is not running: ollama serve"), and the send
  button stays disabled. It never fails silently and never pretends to answer.
- The key is stored in the system keyring when `secret-tool` exists; otherwise in
  `~/.config/nexora/assistant.json` with mode 0600, and the settings dialog says so
  before saving.

## What is verified, and what is not

`tests/test-assistant-client.py` runs the real client functions against a fake
Ollama and a fake OpenAI-compatible server: model discovery, token-by-token
streaming, full text assembly, a readable error for a missing model, a readable
error for a missing key, `probe()` returning `none` with a reason, and the 0600
config file. 11 checks.

Not verified: the GTK window itself. No test opens it, and it has not been run on a
desktop yet. That is stated in `docs/STATUS.md` too.

## Config file

```json
{
  "provider": "auto",
  "ollama_url": "http://localhost:11434",
  "ollama_model": "",
  "cloud_url": "https://api.openai.com/v1",
  "cloud_model": "gpt-4o-mini"
}
```

`provider` is `auto`, `ollama` or `cloud`. Everything is editable from the Settings
button; hand-editing is not required.
