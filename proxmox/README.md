# Proxmox Upgrade Recipes

Goose recipes that upgrade [Proxmox VE](https://www.proxmox.com/) hosts and their
guests (LXC containers and VMs) end-to-end — packages, reboots, health checks,
snapshots for rollback, and an audit log of every action.

## What it does

The orchestrator (`proxmox-upgrade.yaml`) works in two phases:

- **Phase 1 — Host upgrades:** one host at a time, in order. Each host gets a
  full `apt full-upgrade` (this carries PVE version bumps too), graceful
  shutdown of all guests (60 s grace period, then force), reboot, connectivity
  wait, package cleanup, health verification, and guest auto-start checks. A
  failed host does not block the rest of the fleet.
- **Phase 2 — Guest upgrades:** for each successfully upgraded host, every
  guest is snapshotted first (rollback point), then its packages are upgraded,
  cleaned up, and health-checked. Guests keep their original run-state
  (stopped stays stopped).

Every command and outcome is appended to `./proxmox-upgrade.log`, and you get a
final summary table plus a list of anything needing human attention.

### Files

| File | Purpose |
|------|---------|
| `proxmox-upgrade.yaml` | Orchestrator — upgrade many hosts + all their guests |
| `proxmox-upgrade-host.yaml` | Subrecipe — upgrade ONE Proxmox host |
| `proxmox-upgrade-guest.yaml` | Subrecipe — upgrade ONE LXC or VM |

## Prerequisites

1. **[goose](https://github.com/aaif/goose)** installed, with an LLM provider
   configured (e.g. Anthropic API key, or a local Ollama model).
2. **Root SSH access** from the machine running goose to every Proxmox host:
   - Key-based auth must already work (`ssh root@<host>` with no password).
   - The recipes do not set it up for you; if SSH fails outright they stop.
3. The three YAML files in this directory (the orchestrator loads its two
   subrecipes by relative path — keep them together).

## Quickstart

All examples assume you are in the directory containing the recipe files.

### Upgrade multiple hosts and all their guests

```bash
goose run --recipe proxmox-upgrade.yaml \
  --params hosts="pve1 pve2" \
  --provider anthropic --model claude-sonnet-4-5
```

### Interactive mode (watch and approve each step)

```bash
goose run --recipe proxmox-upgrade.yaml --params hosts="pve1" --interactive
```

### Upgrade a single host only (no guest upgrades)

```bash
goose run --recipe proxmox-upgrade-host.yaml \
  --params host="pve1" \
  --provider anthropic --model claude-sonnet-4-5
```

> Note: the standalone host subrecipe still returns a guest inventory, but
> does **not** upgrade the guests themselves. Use the parent recipe for that.

### Upgrade one specific VM or LXC

```bash
# A VM
goose run --recipe proxmox-upgrade-guest.yaml \
  --params host=pve1 --params guest_id=101 --params guest_type=vm \
  --provider anthropic --model claude-sonnet-4-5

# An LXC container
goose run --recipe proxmox-upgrade-guest.yaml \
  --params host=pve1 --params guest_id=203 --params guest_type=lxc \
  --provider ollama --model llama3.3
```

Using a local Ollama model instead of Anthropic works the same way — just swap
`--provider`/`--model`:

```bash
goose run --recipe proxmox-upgrade.yaml --params hosts="pve1" \
  --provider ollama --model llama3.3
```

## Assumptions

- **Guest OS:** Debian or Ubuntu is assumed and tested (apt). The recipes do
  detect other package managers (dnf/yum for RHEL-family, apk for Alpine,
  zypper for SUSE) and adapt, but these paths are less exercised.
- **Host access:** root SSH with key auth; no password prompts expected.
- **Proxmox VE** on Debian (standard PVE install), reachable by hostname or IP.
- Hosts are upgraded **sequentially**, so plan downtime accordingly: each host
  reboots mid-run and its guests go down until it comes back.

## Current limitations

### Snapshots / rollback points

The guest subrecipe takes a snapshot before upgrading (`pre-upgrade-<id>`) as
a rollback point. Important caveats:

- **Snapshots live on the storage that backs each disk** — there is no separate
  "snapshot datastore". PBS/vzdump backups are not used as the rollback
  mechanism; they're just another backup layer.
- **LXC snapshots require snapshot-capable storage**: ZFS, LVM-thin, or Btrfs.
  On plain directory storage (`dir`), `pct snapshot` fails with *"snapshot
  feature is not available"* and the upgrade proceeds without a rollback point.
- **VM snapshots** work via QEMU snapshots; on raw-file/dir storage support can
  vary. If the snapshot fails, the recipe asks whether to proceed anyway rather
  than silently continuing.
- **Hosts get no pre-upgrade snapshot** — only guests do. Host rollback relies
  on apt history / PVE's own tooling.
- Snapshots are **kept after a successful upgrade** (not auto-deleted). Delete
  them once you've confirmed health, e.g.:
  ```bash
  ssh root@pve1 'qm delsnapshot <vmid> pre-upgrade-<vmid>'
  ssh root@pve1 'pct delsnapshot <vmid>/pre-upgrade-<vmid>'    # LXCs
  ```

To make snapshots reliably available for all guests, put guest disks on
snapshot-capable storage (e.g. a ZFS pool or LVM-thin) before running upgrades.

### Other limitations

- No parallel host upgrades — strictly one at a time by design.
- The recipes verify *lightweight* health (network, failed units, logs), not
  application-level correctness inside each guest.
- Config-file prompts during `apt full-upgrade` default to keeping the current
  file; consequential ambiguities are reported, not guessed.
- A single log file (`./proxmox-upgrade.log`) accumulates across runs; it is
  append-only and never rotated automatically.

## What success looks like

Each run ends with:

```
Host | Upgrade | Reboot | Cleanup | Health | Guests upgraded | Failures/notes
```

plus a per-failure section (exact error text + what was tried) and any items
left in a degraded state needing human action. The full audit trail is always
in `./proxmox-upgrade.log`.
