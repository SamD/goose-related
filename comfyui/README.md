# Batch image generation with goose + ComfyUI

## The tools
- **[goose](https://github.com/block/goose)** is an open-source AI agent from Block that runs on your machine. It uses a language model and extensions to carry out tasks, and its [recipes](https://block.github.io/goose/docs/guides/recipes/) package a task as a reusable YAML file. A recipe can hand work to subrecipes, which is how this demo runs one generation per checkpoint.
- **[ComfyUI](https://www.comfy.org)** is an open-source, node-based tool for generating images, video and audio with diffusion models. A workflow is a graph of nodes, and a ComfyUI server can be driven over HTTP, which is how goose controls it here. See the [ComfyUI docs](https://docs.comfy.org).

Outputs from a sample run for 10 in the batch can be found under [outputs](outputs)

Give goose a small YAML file listing checkpoints, one prompt and one set of LoRAs. It generates one image per checkpoint on a ComfyUI server and reports the results in a table.

```yaml
images:
  checkpoint:
    - Illustrious/anime/toon3dmix_v1.safetensors
    - Illustrious/realistic/PureCartoonXL.safetensors
    - Illustrious/disney/Bubbli_3D_Cartoon_IL.safetensors
  loras: Illustrious/concept/Barista.safetensors:0.5
  prompt: 1girl, cowboy shot, robot girl, cafe, serving coffee, apron, smile
```

Same prompt, same LoRAs, different checkpoint each time. The only thing that changes is the model.

## How it works

```
manifest YAML
     |
     v
demo-text-to-image-sweep.yaml   (goose recipe: reads the manifest, expands the checkpoint list)
     |  one delegate call per checkpoint
     v
demo-text-to-image.yaml         (goose subrecipe: builds the workflow, runs it, downloads the image)
     |
     v
build_wf_manifest.py + workflow-template.json   (fills the template, splices in the LoRA chain, validates)
     |
     v
comfy CLI  ->  ComfyUI server  ->  outputs/
```

The agent decides what to run and in what order. The exact parts, filling the workflow template and splicing the LoRAs into the graph, are done by a script because they have to be exact.

## Requirements

- **A ComfyUI server** reachable over HTTP, with an NVIDIA GPU. Roughly 8 GB of VRAM or more is a reasonable minimum for SDXL-class models, and 12 GB is comfortable. The default size is 1280x1280, so lower `width` and `height` if you run out of memory. The server can be local, remote or rented.
  - Not set up yet? Community Docker images exist, for example [YanWenKun/ComfyUI-Docker](https://github.com/YanWenKun/ComfyUI-Docker).
- **goose**, with a model provider configured. The sweep relies on subagent delegation and tool calling, so use a model that handles tool calls reliably. Results vary by model.
- **[comfy-cli](https://github.com/Comfy-Org/comfy-cli)** (the `comfy` command). The subrecipe uses it to submit the workflow and download the image, with `comfy --json run --workflow ... --wait` piped into `comfy --json download`. It needs Python 3.10 or newer.

  ```bash
  pip install comfy-cli
  ```

  Point it at your ComfyUI server with the `COMFY_LOCAL_URL` environment variable (the scheme is optional, and the port defaults to 8188):

  ```bash
  export COMFY_LOCAL_URL=http://<host>:8188
  ```

  comfy-cli routes commands to Comfy Cloud if you are signed in to it, and otherwise to your own server. If your images are going somewhere unexpected, check that you are not signed in to the cloud.
- **Python 3** for `build_wf_manifest.py` (standard library only).
- **The models below**, placed in the matching ComfyUI folders.

## Models used in the demo

Place each file under your ComfyUI `models/` directory, keeping the sub-folder from the path shown. The path in the manifest is relative to `models/checkpoints/` or `models/loras/`.

### Checkpoints (`ComfyUI/models/checkpoints/`)

| Model | Path in manifest |
|---|---|
| [toon3dmix v1](https://civitai.com/models/3007689/toon3dmix-xl-3d-cartoon-feature-film-merge-illustrious) | `Illustrious/anime/toon3dmix_v1.safetensors` |
| [PureCartoonXL](https://civitai.com/models/2951575/pure-cartoon-xl-or-pixar-or-3d-or-illustrious-or) | `Illustrious/realistic/PureCartoonXL.safetensors` |
| [Bubbli 3D Cartoon IL](https://civitai.com/models/1331249/bubbli-cartoon-il) | `Illustrious/disney/Bubbli_3D_Cartoon_IL.safetensors` |
| [Prefect Semireal Mix v2](https://civitai.com/models/2620139/prefect-semi-real) | `Illustrious/anime/Prefect_Semireal_Mix_v2.fp16.safetensors` |
| [VeloriaMix V2](https://civitai.com/models/1963017/veloriamix-illustrious-anime-cartoon) | `Illustrious/anime/VeloriaMix_V2.safetensors` |
| [makeArtNotGoon v9](https://civitai.com/models/1378329/animaginexl-realistic-stylistic) | `Illustrious/realistic/makeArtNotGoon_v9.safetensors` |
| [Illustrious Realism](https://civitai.com/models/1412827/illustrious-realism-by-klaabu) | `Illustrious/realistic/illustrious_realism_experiment_v6_baked.safetensors` |
| [Soft Cinematic 2.0](https://civitai.com/models/2299421/gs-or-realistic-and-semi-realistic-series-or-20?modelVersionId=2587373) | `Illustrious/realistic/Soft Cinematic 2.0.safetensors` |
| [ULTRA V6](https://civitai.com/models/1731411/nexusdreamultra?modelVersionId=2725978) | `Illustrious/style/ULTRA V6.safetensors` |
| [Something Simple v30 (Illustrious v2)](https://civitai.com/models/1695240/something-simple?modelVersionId=2196539) | `Illustrious/no tags/something_simple_v30_illv2.safetensors` |

### LoRAs (`ComfyUI/models/loras/`)

| Model | Path in manifest |
|---|---|
| [Eyes for Illustrious: Perfect Anime Eyes](https://civitai.com/models/1826240/eyes-for-illustrious-lora-perfect-anime-eyes) | `Illustrious/concept/Eyes_for_Illustrious_Lora_Perfect_anime_eyes.safetensors` |
| [ARobotGirls Concept](https://civitai.com/models/2030402/better-robot-girlmale-robot-joints-and-metal-skin-concept-or-illustrious-xl-or-commission-by-yeiyeiart?modelVersionId=2297888) | `Illustrious/character/ARobotGirls_Concept-12.safetensors` |
| [Barista](https://civitai.com/models/2589610/barista?modelVersionId=2909117) | `Illustrious/concept/Barista.safetensors` |

You can use any checkpoints and LoRAs you like. Just make the paths in your manifest match what is installed on the server.

## Quick start

1. **Clone this repo** and put the models in place (see above).
2. **Point everything at your server.** Export `COMFY_LOCAL_URL` so comfy-cli and `build_wf_manifest.py` (which uses it to check that your LoRAs exist) both reach the server. Also set the `comfyui_url` default in `demo-text-to-image.yaml` to the same address, for example `http://127.0.0.1:8188`, or pass it as a parameter.
3. **Set your goose provider.** In `demo-text-to-image.yaml`, the `settings:` block names a provider and model. Change them to yours, or remove those two lines to use your goose default. For a self-hosted model, see "Using a custom provider" below.
4. **Edit `demo_batch.yaml`** or write your own manifest.
5. **Run it:**

`
*NOTE*: checkpoints and LoRAs out there can potentially lean toward NSFW output no matter what you ask for. I set SFW defaults in the prompts, but prompts are guidance, not a guarantee, so review results before sharing, and use at your own discretion.
`


   ```bash
   goose run --interactive \
     --provider <your-provider> \
     --recipe ./demo-text-to-image-sweep.yaml \
     --params manifest_file=./demo_batch.yaml
   ```

   - `--provider` is the name of a provider you have already configured in goose (`goose configure`), such as a built-in one or a custom provider. Add `--model <model>` to override the model too. You can also set `GOOSE_PROVIDER` and `GOOSE_MODEL` as environment variables instead.
   - `--interactive` keeps the session open after the run so you can follow up. Drop it for a one-shot run.
   - The subrecipe has its own `goose_provider` and `goose_model` in its `settings:` block (step 3), so set those to match.

6. **Find the images** in `outputs/` next to the recipe. goose prints a results table when it finishes.

## Using a custom provider (OpenAI-compatible endpoint)

If you run your own model server (llama.cpp, Ollama, vLLM, LM Studio and so on) that speaks the OpenAI API, define it as a custom provider by creating `~/.config/goose/custom_providers/<name>.json`:

```json
{
  "name": "my-local-llm",
  "engine": "openai",
  "display_name": "My local LLM",
  "description": "Local OpenAI-compatible server",
  "api_key_env": "",
  "base_url": "http://<host>:<port>/v1",
  "models": [
    {
      "name": "<model-name>",
      "context_limit": 200000,
      "input_token_cost": null,
      "output_token_cost": null,
      "currency": null,
      "supports_cache_control": null,
      "reasoning": true
    }
  ],
  "headers": null,
  "timeout_seconds": null,
  "supports_streaming": true,
  "requires_auth": false,
  "catalog_provider_id": null,
  "base_path": null,
  "env_vars": null,
  "auth": null,
  "dynamic_models": null,
  "skip_canonical_filtering": false,
  "model_doc_link": null,
  "setup_steps": [],
  "preserves_thinking": true,
  "emit_clear_thinking": false,
  "setup": null
}
```

- The `name` value is what you pass to `--provider` and what goes in `goose_provider` in the subrecipe. In this example that is `my-local-llm`.
- Replace `base_url` and the model `name` with your server's address and the model it serves. Set `context_limit` to the model's real context window.
- `reasoning` and `preserves_thinking` describe the model, so set them to match yours.

Models differ a lot in how well they handle tool calls and delegation. If the sweep stalls or skips steps, try a stronger model before changing the recipes.

## Manifest format

The manifest is a YAML file with a top-level `images:` key. It takes one of two shapes.

### Shape A: one map, shared settings, many checkpoints

`images:` is a single map. Every checkpoint in the list gets the same prompt and LoRAs, which makes it a model comparison.

```yaml
images:
  checkpoint:
    - Illustrious/anime/toon3dmix_v1.safetensors
    - Illustrious/realistic/PureCartoonXL.safetensors
  loras: Illustrious/concept/Barista.safetensors:0.5
  prompt: 1girl, cafe, serving coffee
```

### Shape B: a list of entries, each processed on its own

Each entry has its own checkpoint, prompt and LoRAs. An entry's `checkpoint` can itself be a list.

```yaml
images:
  - checkpoint: Illustrious/anime/toon3dmix_v1.safetensors
    prompt: 1girl, cafe, serving coffee
    loras: Illustrious/concept/Barista.safetensors:0.5
  - checkpoint:
      - Illustrious/anime/VeloriaMix_V2.safetensors
      - Illustrious/realistic/PureCartoonXL.safetensors
    prompt: 1boy, library, reading
```

### Keys

Only `checkpoint` is required. Everything else is optional, and anything you leave out uses the default.

| Key | Meaning | Default |
|---|---|---|
| `checkpoint` | Checkpoint path, or a list of paths | required |
| `prompt` | Free text, added after `positive_prompt` | empty |
| `positive_prompt` | Base positive prompt | `masterpiece, best quality, very aesthetic, absurdres, hires, 8k` |
| `negative_prompt` | Negative prompt | `worst quality, low quality, lowres, bad anatomy, bad hands, jpeg artifacts, signature, watermark, text` |
| `loras` | Comma-separated `path:strength` list | none |
| `width`, `height` | Image size | 1280 x 1280 |
| `cfg` | Guidance scale | 2.0 |
| `steps` | Sampling steps | 20 |
| `sampler`, `scheduler` | Sampler and scheduler names | `dpmpp_sde_gpu`, `karras` |
| `seed` | Seed. `0` or negative picks a random one | 0 |
| `filename_prefix` | Output filename prefix | `goose` |

Set the same `seed` in a manifest if you want every checkpoint to start from the same noise, so differences in the results come from the model.

### LoRAs

`loras` is a comma-separated list of `path:strength` entries. The strength is optional and defaults to 1.0. LoRAs are chained in the order listed. If a LoRA is not found on the server, it is skipped with a warning and the image is still generated.

## Notes and limits

- **Quotes:** prompts are passed through a shell command inside single quotes, so avoid apostrophes in prompts and paths.
- **Prompt syntax:** the prompt goes to a standard CLIP Text Encode node. A1111-style `BREAK` is not interpreted and would be read as a literal word, so leave it out. Weights like `(robot joints:1.2)` work.
- **Order:** the sweep runs entries one at a time, top to bottom, and retries a failed call once before recording it as failed.
- **Turn limit:** `max_turns` in the recipes caps runaway agent loops. Raise it in `demo-text-to-image-sweep.yaml` if you have a very long list of checkpoints.
- **Timeouts:** a single generation has a 15-minute limit in the subrecipe. Subagents in goose also have their own time limits, so very slow models or large images may need adjusting.
- **Text in images:** SDXL-class models do not spell reliably, so signs and menu boards will contain gibberish.

## Troubleshooting

| Problem | What to check |
|---|---|
| `VALIDATION FAILED: node 1 ckpt_name is empty` | The `checkpoint` value was empty or malformed. Check the manifest. |
| ComfyUI returns a validation error naming a checkpoint | The path does not match the server's list exactly, including case and spaces. |
| `WARN: lora not on server, skipped` | The LoRA path does not match a file under `models/loras/`. |
| `comfy: command not found` | Run `pip install comfy-cli` and make sure `comfy` is on the `PATH` of the shell goose uses. If you installed it in a virtual environment, activate that before starting goose. |
| Run stops without finishing | Check `max_turns`, then the provider and model. A weaker model may stop calling tools mid-run. |
| Eyes, hands or text look wrong | This is the model, not the pipeline. Try a different checkpoint, adjust LoRA strengths, or edit the negative prompt. |

## Files

| File | Purpose |
|---|---|
| `demo-text-to-image-sweep.yaml` | Parent recipe: reads the manifest and delegates one generation per checkpoint |
| `demo-text-to-image.yaml` | Subrecipe: builds the workflow, runs it on ComfyUI, downloads the image |
| `build_wf_manifest.py` | Fills the template, splices in LoRAs and validates the result |
| `workflow-template.json` | ComfyUI API-format workflow with placeholders |
| `demo_batch.yaml` | Example manifest |
