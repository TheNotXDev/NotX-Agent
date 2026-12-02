<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:4f98c55131285ff12be01557c91d3fed0ff05687bc9a692410240fe83256474a -->

# Termux setup and testing

Install prerequisites:

```sh
pkg update && pkg upgrade -y
pkg install -y python git gh
```

Clone the repository (the private repository requires GitHub authentication):

```sh
cd ~
gh auth login
gh repo clone TheNotXDev/NotX-Agent
cd NotX-Agent
```

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:74dc5693550ecc60b69258dcfadec9e98e881ec85bea991645c25784b8d3e643 -->

Install:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
# python -m pip install -e ".[discord]"
```

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:5acef6e62a0da9b485d16f3b71a009043cbb1ea58ebe1451d1ea98ddda3666b5 -->

For a recorded PR acceptance run, use the [device checklist](ACCEPTANCE.md). The commands below are a quick smoke test.

<!-- /coderabbit-ai-generated:v1 -->

```sh
python -m compileall -q src
pytest -q
notx --help
notx status
notx doctor
notx setup
notx acc
notx acc custom
notx acc --allow-tool terminal
notx terminal -- pwd
notx memory add "NotX is running in Termux"
notx memory list
notx memory search Termux
notx memory delete 1
```

Configure your own provider API key:

```sh
notx model --provider openai --name YOUR_MODEL_NAME
```

Supported provider names: `openai`, `anthropic`, `xai`, `custom`, `local`. Custom requires `--base-url`; local uses an OpenAI-compatible local endpoint. Hosted provider usage may be billed separately.

Run the foreground terminal agent or local API:

```sh
notx run
notx gateway
```

The gateway listens on localhost only and prints a bearer token at startup. Keep it private. Stop it with Ctrl+C.

Emergency stop:

```sh
notx stop
notx status
notx resume
```

Resuming requires two separate confirmations. Do not run NotX as root. Full System does not bypass Android/Linux permission boundaries.


## Device acceptance

Use a private directory on the device, record `termux-info`, `uname -m`, `python -VV`, and `git rev-parse HEAD`. Run `notx env --verify`, `notx doctor`, the full test suite, and the real model, instruction skill, attachment, and two-session STOP procedures in the [operator checklist](OPERATOR_ACCEPTANCE.md). Keep credentials, prompts with personal data and private config out of transcripts. Linux and hosted matrix results do not establish Termux compatibility.

<!-- /coderabbit-ai-generated:v1 -->


<!-- /coderabbit-ai-generated:v1 -->