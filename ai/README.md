# ai/ — the NEXORA assistant

**Status: not started.** No code, no placeholder screens. This directory holds the
design only, so the next milestone starts from a decision instead of a blank page.

Planned shape:

- A local-first assistant: the desktop talks to a provider the user configures
  (a local model through Ollama, or a hosted API with the user's own key).
- Nothing leaves the machine without the user choosing a hosted provider.
- No API keys in the ISO; keys are stored per user in the system keyring.
- Arabic-first prompts and answers; RTL text in every surface it touches.

Why it is not in milestone 1: an assistant that ships half-wired is worse than
none. It lands after the base system, the installer and the app store are real.
