# Provider configuration

NotX stores provider settings in the local configuration directory. API keys are never displayed by `notx status`.

## OpenAI

```sh
notx model --provider openai --name MODEL_NAME
```

## Anthropic

```sh
notx model --provider anthropic --name MODEL_NAME
```

## xAI

```sh
notx model --provider xai --name MODEL_NAME
```

## Custom OpenAI-compatible endpoint

```sh
notx model --provider custom --name MODEL_NAME --base-url https://YOUR-ENDPOINT/v1
```

## Local OpenAI-compatible endpoint

The default local endpoint is `http://127.0.0.1:8080/v1`.

```sh
notx model --provider local --name MODEL_NAME
```

To use a different local endpoint:

```sh
notx model --provider local --name MODEL_NAME --base-url http://127.0.0.1:PORT/v1
```

For hosted providers, the CLI prompts for the API key using hidden input. Do not paste keys into public issue reports, source files, screenshots, or shell history.

Provider model names and endpoint requirements can change. Use the exact model identifier and API endpoint supplied by your provider. A ChatGPT subscription is separate from API billing.
