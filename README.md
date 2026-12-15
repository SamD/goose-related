# goose-related

Example [goose](https://github.com/block/goose) recipes. A recipe packages
a task as a reusable YAML file that goose can run, and it can hand work to
subrecipes. Each subproject here is self-contained; see its README for usage,
prerequisites, and limitations.

## Subprojects

| Project | Description | Documentation |
|---------|-------------|---------------|
| [proxmox](proxmox/) | Upgrade Proxmox VE hosts and their guests (LXC/VM) end-to-end: packages, reboots, snapshots, health checks, with diagnostics when something fails. Start here for the infra example; the README has screenshots of real runs. | [proxmox/README.md](proxmox/README.md) |
| [comfyui](comfyui/) | Batch image generation with goose + ComfyUI: one prompt across multiple checkpoints via manifest-driven sweeps | [comfyui/README.md](comfyui/README.md) |

## Getting started

1. Install [goose](https://github.com/block/goose) and configure an LLM provider.
2. Pick a subproject above and follow its README's quickstart section.

The recipes don't hardcode a provider or model. Pass your own with
`--provider <provider> --model <model>` when you run them.