<!-- coderabbit-ai-generated:v1 -->

# V1 local operations

These commands operate on the current workspace and local NotX state. Supply paths and digests for artifacts you have reviewed.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:7ece72a4d327f09c793704b8315cc4393723260cde41d4d657d42f01422ca688 -->

| Command | Behavior |
|---|---|
| `notx policy suggest` | Return suggestions; do not dispatch objective tools. |
| `notx policy ask` | Prompt for objective tool actions, including reads. |
| `notx policy trusted --root /absolute/workspace` | Already-permitted reads/listing can run without a prompt in that workspace. Writes, system actions and other protected operations retain their checks. |
| `notx project-install PATH.whl --sha256 DIGEST` | Show the target and risk, require approval, verify the artifact and install offline in the workspace .venv. Check the installed distribution and version inside that environment. Dependencies must already be supplied separately. |
| `notx skills install https://github.com/OWNER/REPO --revision FULL_COMMIT_SHA --subdir skills/demo` | Install only the manifest from the exact Git revision after approval. An unpinned install does not authenticate a revision. |
| `notx skills inspect PATH_TO_SKILL_DIRECTORY` | Print the SHA-256 and manifest text, including its metadata header if present. Legacy manifests without metadata remain usable. |
| `notx model-file import PATH.gguf --sha256 DIGEST --license REFERENCE` | Verify GGUF v2/v3 header, digest and space for an explicit local copy. This does not check hardware suitability, download a model or start inference. |
| `notx model-file remove DIGEST` | Delete only the managed copy after approval. |
| `notx-conversations cleanup-candidates` | List up to 25 conversations inactive for at least 30 days when storage has less than 256 MiB free. Does not delete anything. |

<!-- /coderabbit-ai-generated:v1 -->

Optional skill metadata starts at the beginning of SKILL.md. The name must match the skill directory. Use lowercase host system names and a minimum Python version; the instruction body is required.

```text
+++
name = "demo"
platforms = ["linux", "darwin", "windows"]
python_min = "3.11"
+++
Inspect the files named by the operator and report which ones were readable.
```

The bounded CLI objective loop records planned tool names before the round starts and verifies saved outcomes before reporting. A loopback model can receive one read-only correction when a named file fails and the operator already named an alternative. Arbitrary failed commands are never replayed. Gateway requests currently have no durable conversation association.
