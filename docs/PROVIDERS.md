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

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:b5508e8c9c55cbe7050cdc430411676a67c297eaf956ea8f6d2f92db51bcd8e7 -->

For hosted providers, enter the credential at the hidden prompt in a private terminal. Do not put it in argv, history or a transcript. Configuration saves the selected settings before optional verification; a failed verification does not restore the previous settings.

Use `notx model --provider PROVIDER --name MODEL --verify` (add `--base-url` for a custom endpoint). The command sends a small text request with a 20-second deadline. `notx model --verify` repeats it using saved settings. A success confirms a response to the requested identifier; it cannot establish which physical model a proxy used. Objectives use a 90-second default per provider turn. STOP closes the local pending request; remote processing may continue. See [acceptance checks](ACCEPTANCE.md) for live tool and interruption checks.

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:702598e4fcc8eea2bf0148f744acc4df183a0fc761215fb3f51bde3b51830b7e -->

Provider model names and endpoint requirements can change. Use the exact model identifier and API endpoint supplied by your provider. A ChatGPT subscription is separate from API billing. NotX does not include hosted API credits.

## Save and switch profiles

Configure a model with `notx model --provider PROVIDER --name MODEL`, then run `notx profile save work` to snapshot those settings, including the credential, in the private local config. Saving the same name explicitly replaces that snapshot. Configure a second endpoint and save it under a different name. Use `notx profile list`, `notx profile use work` or `notx profile remove work`. Removal forgets the snapshot; it does not revoke a provider credential or clear the separate active configuration.

Saving, listing and switching make no provider requests. `notx model --verify` explicitly sends one request using the active model and may cost credits. There is no automatic provider switch, account fallback, authentication/quota retry, or replay of failed side-effecting commands. A stopped request may still be billed by the provider. Model binaries and inference servers are installed separately by the operator. `notx model --verify` verifies a response from the selected endpoint; it does not establish hardware compatibility, provider-side model identity, or reliable recovery from arbitrary model failures.

<!-- /coderabbit-ai-generated:v1 -->
