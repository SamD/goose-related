# goose

Goose recipes for automating infrastructure tasks. Each subproject is
self-contained; see its README for usage, prerequisites, and limitations.

## Subprojects

| Project | Description | Documentation |
|---------|-------------|---------------|
| [comfyui](comfyui/) | Batch image generation with goose + ComfyUI — one prompt across multiple checkpoints via manifest-driven sweeps | [comfyui/recipes/README.md](comfyui/recipes/README.md) |
| [proxmox](proxmox/) | Upgrade Proxmox VE hosts and their guests (LXC/VM) end-to-end: packages, reboots, snapshots, health checks | [proxmox/README.md](proxmox/README.md) |

## Getting started

1. Install [goose](https://github.com/block/goose) and configure an LLM provider.
2. Pick a subproject above and follow its README's quickstart section.
