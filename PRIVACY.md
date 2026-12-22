# Sidehop Dify Plugin Privacy Policy

This policy explains how the Sidehop model provider plugin for Dify handles credentials and request data.

## Data sent by this plugin

When you save your API key, the plugin sends one chat completion request (5 output tokens, the prompt "ping", model `gpt-oss-20b`) with your Bearer API key to `https://api.sidehop.com/v1/chat/completions` to confirm the key.

During inference, the plugin sends requests only over HTTPS to `https://api.sidehop.com/v1/chat/completions`. Requests contain the selected model ID, generation parameters, prompt messages (and images or tool schemas when used), and any Dify end-user identifier forwarded by the SDK.

## Data stored by this plugin

The plugin has no analytics, telemetry or database of its own, and does not log API keys, prompts or model outputs. Dify stores your saved credentials and conversation history inside your Dify workspace.

## Processing by Sidehop

Sidehop receives the requests above to authenticate the key, run the selected model and bill token usage. See the [Sidehop privacy policy](https://sidehop.com/privacy/) for how Sidehop processes and retains request data.
