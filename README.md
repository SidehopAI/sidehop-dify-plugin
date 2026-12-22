# Sidehop Model Provider Plugin for Dify

Dify model provider plugin for [Sidehop](https://sidehop.com/). One OpenAI-compatible API key gives Dify access to GLM, DeepSeek, Kimi, MiniMax, Qwen, Gemma, GPT OSS and uncensored (abliterated) models, with tool calling, streaming and JSON Schema output.

## Setup

1. Sign up at [sidehop.com/signup](https://sidehop.com/signup/) and create an API key at [sidehop.com/dashboard/keys](https://sidehop.com/dashboard/keys/).
2. Install the **Sidehop** plugin from the Dify Marketplace.
3. Open **Settings > Model Providers > Sidehop** and enter your Sidehop API key.
4. Credential validation sends one 5-token chat completion to `gpt-oss-20b` (a fraction of a cent) to confirm the key.

## Usage

- **Predefined models:** every chat model Sidehop serves, with context size and prices taken from `GET https://api.sidehop.com/v1/models`. `glm-5.3` is listed first. Models whose catalog entry reports tool calling get Dify's tool-call features; `gemma-4-26b-a4b-uncensored`, `venice-uncensored-1.2` and `venice-uncensored-role-play` do not support tools.
- **Structured output:** set **Response Format** to `json_schema` and paste a schema into **JSON Schema** on models that support it.
- **Custom models:** click **Add Model** and enter any model ID from [sidehop.com/models](https://sidehop.com/models/).

Prices: [sidehop.com/pricing](https://sidehop.com/pricing/). API docs: [sidehop.com/docs](https://sidehop.com/docs/).

## Requirements & Network Connections

- Requires a Sidehop API key with credit.
- Connects only over HTTPS to `https://api.sidehop.com/v1`.
- See [PRIVACY.md](PRIVACY.md) for data handling.

## Source Repository

Source code: [https://github.com/SidehopAI/sidehop-dify-plugin](https://github.com/SidehopAI/sidehop-dify-plugin)
