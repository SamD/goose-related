# Proxmox Upgrade Recipes — Documentation Review Summary

## Overview

Three goose recipes for upgrading Proxmox VE hosts and their guests:

1. **proxmox-upgrade.yaml** — Parent orchestrator recipe
2. **proxmox-upgrade-host.yaml** — Subrecipe for single host upgrade
3. **proxmox-upgrade-guest.yaml** — Subrecipe for single guest (LXC/VM) upgrade

## Best Practices Applied (from goose-docs.ai)

### Recipe Structure
✅ **Required fields present**: `version`, `title`, `description`, `instructions`, `prompt`  
✅ **Parameters properly defined**: All template variables have corresponding parameter definitions  
✅ **Parameter types correct**: Using `string` and `select` with proper `options` arrays  
✅ **No unused parameters**: Every defined parameter is used in instructions/prompt

### Subrecipes
✅ **Single responsibility**: Each subrecipe has one clear purpose (host upgrade OR guest upgrade)  
✅ **Clear parameters**: Descriptive names and descriptions  
✅ **`sequential_when_repeated: true`**: Added to parent's sub_recipes to force sequential execution  
✅ **`settings.max_turns`**: Each subrecipe has appropriate turn limits (host: 200, guest: 100)  
✅ **Context-based parameters**: Parent passes guest inventory from host subrecipe results to guest subrecipes

### Extensions
✅ **`summon` auto-injected**: Recipes with `sub_recipes` automatically get the `summon` platform extension  
✅ **`developer` extension**: Added for shell access (timeout: 300, bundled: true)  
✅ **No redundant `summon`**: Removed explicit `summon` from parent (auto-injected)

### Settings
✅ **Temperature**: Low (0.2) for deterministic orchestration  
✅ **max_turns**: Parent gets 500 (orchestrates many hosts/guests), host subrecipe 200, guest subrecipe 100

## Key Learnings from Documentation

### Parameter Handling
- **Pre-set values** (`values` field): Fixed parameter values in parent's `sub_recipes` config
- **Context-based parameters**: AI agent extracts values from conversation context (e.g., guest inventory from host subrecipe results)
- **Precedence**: `values` field takes precedence over context-based parameters

### Subrecipe Execution
- **Isolation**: Subrecipe sessions run in isolation — no shared conversation history
- **No nesting**: Subrecipes cannot define their own subrecipes
- **Parallel execution**: Independent subrecipes can run in parallel (but we use `sequential_when_repeated: true` for hosts)

### Template Syntax
- **Jinja-style**: `{{ parameter_name }}` for substitution
- **`indent()` filter**: For multi-line parameter values (not needed here)
- **`recipe_dir`**: Built-in parameter for referencing companion files

### Validation Rules
- All template variables must have parameter definitions
- All defined parameters must be used (no unused parameters)
- Optional parameters must have default values
- Select parameters must have `options` field

## Recipe Usage

### Run the full cluster upgrade:
```bash
goose run --recipe proxmox-upgrade.yaml \
  --params hosts="pve1 pve2 pve3 pve4"
```

### Run a single host upgrade (standalone):
```bash
goose run --recipe proxmox-upgrade-host.yaml \
  --params host="pve1"
```

### Run a single guest upgrade (standalone):
```bash
goose run --recipe proxmox-upgrade-guest.yaml \
  --params host="pve1" guest_id="101" guest_type="lxc"
```

## Workflow

### Phase 1: Host Upgrades (Sequential)
For each host in the list:
1. Call `upgrade_proxmox_host` subrecipe
2. Collect result + guest inventory
3. If failed: log and continue to next host
4. If succeeded: keep guest inventory for Phase 2

### Phase 2: Guest Upgrades (Sequential per host)
For each successfully upgraded host:
1. For each guest in inventory: call `upgrade_guest` subrecipe
2. Collect results
3. Log failures, continue with remaining guests

### Final Report
Summary table with:
- Host | Upgrade | Reboot | Cleanup | Health | Guests upgraded | Failures/notes

## Safety Features

1. **No destructive action without consent** (except sanctioned 60s-then-force shutdown)
2. **One host at a time** — prevents resource contention
3. **Failed host doesn't block others** — fault tolerance
4. **Guest state preservation** — stopped guests stay stopped
5. **Health verification** — network, services, logs checked after reboot
6. **Cleanup** — `apt autoclean`, `apt autoremove --purge` after upgrade

## Files

- `proxmox-upgrade.yaml` — Parent orchestrator (125 lines)
- `proxmox-upgrade-host.yaml` — Host upgrade subrecipe (132 lines)
- `proxmox-upgrade-guest.yaml` — Guest upgrade subrecipe (113 lines)

All files live alongside this document (same directory as the recipe YAMLs).