<!-- coderabbit-ai-generated:v1 -->

# V1 local operations

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:9c859523eb06158d2eea2d2f32a95acde0b5be6ea8307bc3a059c1fc912d2cce -->

These commands operate on the current workspace and local NotX state. Supply paths and digests for artifacts you have reviewed.

Before importing a local model, run `notx model-file inspect PATH.gguf`. It reads the header and reports the file size, CPU architecture, logical CPUs, destination free space and available host RAM where known. The RAM comparison excludes runtime overhead and can exceed container or process limits. Verify actual inference separately with your local endpoint; this inspection never starts one.

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:7ece72a4d327f09c793704b8315cc4393723260cde41d4d657d42f01422ca688 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:d1a0a905707814962faec89a5282e1dc1344c6f39ec41d9cf97a2bb3b5e5997f -->

| Command | Behavior |
|---|---|
| `notx policy suggest` | Return suggestions; do not dispatch objective tools. |
| `notx policy ask` | Prompt for objective tool actions, including reads. |
| `notx policy trusted --root /absolute/workspace` | Already-permitted reads/listing can run without a prompt in that workspace. Writes, system actions and other protected operations retain their checks. |
| `notx project-install PATH.whl --sha256 DIGEST` | Show the target and risk, require approval, verify the artifact and install offline in the workspace .venv. Check the installed distribution, version and declared project requirements. An unsuccessful check does not undo an installation. Dependencies must already be supplied separately. |
| `notx project-verify DISTRIBUTION VERSION` | After supplying any missing wheels, repeat the project-local version probe and pip requirement check without reinstalling or re-running the objective. Requires confirmation because starting a project interpreter may execute package startup code. |
| `notx skills install https://github.com/OWNER/REPO --revision FULL_COMMIT_SHA --subdir skills/demo` | Install only the manifest from the exact Git revision after approval. An unpinned install does not authenticate a revision. |
| `notx skills inspect PATH_TO_SKILL_DIRECTORY` | Print the SHA-256 and manifest text, including its metadata header if present. Legacy manifests without metadata remain usable. |
| `notx model-file import PATH.gguf --sha256 DIGEST --license REFERENCE` | Verify GGUF v2/v3 header, digest and space for an explicit local copy. This does not check hardware suitability, download a model or start inference. |
| `notx model-file remove DIGEST` | Delete only the managed copy after approval. |
| `notx-conversations cleanup-candidates` | List up to 25 conversations inactive for at least 30 days when storage has less than 256 MiB free. Does not delete anything. |

<!-- /coderabbit-ai-generated:v1 -->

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

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:5888ee1612bec52d320a273b86d2ddbf060977dee73a926b166c4fbc27bc56cd -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:0c813f2a785e8d1e439d611c8f5f785069523e9cd274b8854844c225a30a3b7b -->

The bounded CLI objective loop records planned tool names before the round starts and verifies saved outcomes before reporting. A loopback model can receive one read-only correction when a named file fails and the operator already named an alternative. Arbitrary failed commands are never replayed. Gateway requests previously had no journal. After authentication and validation, each accepted objective now gets a local run ID returned in the `X-NotX-Run-ID` response header. The conversation store saves a fixed acceptance marker, planned tool names and outcomes, and a terminal status. It does not save API messages, arguments, model answers or tool output. A crash can leave an accepted run without a terminal status; that is not a successful completion. Inspect it with `notx-conversations steps RUN_ID` and use normal conversation deletion to remove it. The client still supplies any conversation history on each request.

<!-- /coderabbit-ai-generated:v1 -->

For a single objective with a testable outcome, use `notx run --objective "Check the receipt" --expect-text receipt.txt EXPECTED_SHA256`. Supply the digest of the expected UTF-8 text with LF line endings. The final authorized read counts against the tool budget. A mismatch, failed read, missing permission, or expired deadline prevents a successful answer. A match verifies this file condition only. Objectives supplied on the command line may be visible in shell history or the process list; use interactive input for private prompts.

<!-- /coderabbit-ai-generated:v1 -->
