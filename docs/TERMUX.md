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

Install:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Test:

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

Run chat or the local API:

```sh
notx chat
notx gateway
```

The gateway listens on localhost only and does not print its bearer token at startup. To view the token, run `notx gateway --show-token` in a second private interactive Termux session. Do not share or record that screen. Stop the gateway with Ctrl+C in the original session.

Emergency stop:

```sh
notx stop
notx status
notx resume
```

Resuming requires two separate confirmations. Do not run NotX as root. Full System does not bypass Android/Linux permission boundaries.
