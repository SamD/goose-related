#!/usr/bin/env python3
import argparse
import json
import os
import random
import re
import sys
import urllib.request


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--out", required=True)
    # Params may come as flags (preferred: no heredoc, no hand-written JSON)
    # or as a JSON object on stdin (legacy).
    ap.add_argument("--checkpoint")
    ap.add_argument("--prompt")
    ap.add_argument("--positive-prompt")
    ap.add_argument("--negative-prompt")
    ap.add_argument("--width")
    ap.add_argument("--height")
    ap.add_argument("--cfg")
    ap.add_argument("--steps")
    ap.add_argument("--sampler")
    ap.add_argument("--scheduler")
    ap.add_argument("--seed")
    ap.add_argument("--filename-prefix")
    ap.add_argument("--loras")
    args = ap.parse_args()

    flag_params = {
        "checkpoint": args.checkpoint,
        "prompt": args.prompt,
        "positive_prompt": args.positive_prompt,
        "negative_prompt": args.negative_prompt,
        "width": args.width,
        "height": args.height,
        "cfg": args.cfg,
        "steps": args.steps,
        "sampler": args.sampler,
        "scheduler": args.scheduler,
        "seed": args.seed,
        "filename_prefix": args.filename_prefix,
        "loras": args.loras,
    }

    if any(v is not None for v in flag_params.values()):
        params = {k: v for k, v in flag_params.items() if v is not None}
    else:
        raw = sys.stdin.read()
        try:
            params = json.loads(raw)
        except Exception as e:
            print(f"BAD PARAMS JSON: {e}", file=sys.stderr)
            sys.exit(1)

    # Coerce / default the numeric and string fields the template needs.
    checkpoint = params.get("checkpoint") or ""
    if not checkpoint:
        print("BAD PARAMS: checkpoint is empty", file=sys.stderr)
        sys.exit(1)

    positive = params.get("positive_prompt") or ""
    free = params.get("prompt") or ""
    if free:
        positive = (positive + ", " + free).strip(", ")

    negative = params.get("negative_prompt") or ""

    width = int(params.get("width", 1248))
    height = int(params.get("height", 1824))
    cfg = float(params.get("cfg", 5.5))
    steps = int(params.get("steps", 35))
    sampler = params.get("sampler") or "euler_ancestral"
    scheduler = params.get("scheduler") or "normal"
    seed = int(params.get("seed", 0))
    if seed <= 0:
        seed = random.randint(1, 2**31 - 1)
    filename_prefix = params.get("filename_prefix") or "goose"

    # Parse the lora list: "path:strength, path2:strength2" (strength optional).
    # A filename may itself contain a colon, so split on the LAST colon and only
    # treat the tail as a strength when it parses as a float.
    loras = []
    for item in (params.get("loras") or "").split(","):
        item = item.strip()
        if not item:
            continue
        name, strength = item, 1.0
        head, sep, tail = item.rpartition(":")
        if sep:
            try:
                strength = float(tail)
                name = head.strip()
            except ValueError:
                pass
        if name:
            loras.append((name, strength))

    # Drop loras the server does not actually have, with a loud warning: one bad
    # filename in the manifest otherwise fails the whole run at validation time.
    if loras:
        try:
            base = (os.environ.get("COMFYUI_URL")
                    or os.environ.get("COMFY_LOCAL_URL")
                    or "http://127.0.0.1:8188").rstrip("/")
            with urllib.request.urlopen(base + "/object_info/LoraLoader", timeout=15) as r:
                available = set(
                    json.load(r)["LoraLoader"]["input"]["required"]["lora_name"][0])
            missing = [n for n, _ in loras if n not in available]
            for n in missing:
                print(f"WARN: lora not on server, skipped: {n}", file=sys.stderr)
            if missing:
                loras = [(n, s) for n, s in loras if n in available]
        except Exception as e:
            print(f"WARN: could not verify loras against the server ({e}); "
                  "using them as-is", file=sys.stderr)

    subst = {
        "ckpt_name": checkpoint,
        "positive_prompt": positive,
        "negative_prompt": negative,
        "width": width,
        "height": height,
        "cfg": cfg,
        "steps": steps,
        "sampler": sampler,
        "scheduler": scheduler,
        "seed": seed,
        "filename_prefix": filename_prefix,
    }

    with open(args.template) as f:
        tpl_text = f.read()

    # Replace {{key}} with a JSON-encoded value. For numbers, encode the
    # number (no quotes); for strings, encode a quoted, escaped string.
    def repl(m):
        key = m.group(1).strip()
        if key not in subst:
            print(f"WARN: template placeholder {{{{ {key} }}}} has no value",
                  file=sys.stderr)
            return m.group(0)
        v = subst[key]
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, (int, float)):
            return repr(v)
        return json.dumps(v)  # returns a quoted, escaped string

    filled_text = re.sub(r"\{\{\s*(\w+)\s*\}\}", repl, tpl_text)

    try:
        graph = json.loads(filled_text)
    except Exception as e:
        print(f"FILLED JSON INVALID: {e}", file=sys.stderr)
        print(filled_text[:2000], file=sys.stderr)
        sys.exit(1)

    # The template has no LoraLoader nodes, so splice a chain in between the
    # checkpoint loader and its consumers whenever the caller asks for loras.
    if loras:
        prev_model, prev_clip = ["1", 0], ["1", 1]
        next_id = 100
        for name, strength in loras:
            nid = str(next_id)
            next_id += 1
            graph[nid] = {
                "class_type": "LoraLoader",
                "inputs": {
                    "lora_name": name,
                    "strength_model": strength,
                    "strength_clip": strength,
                    "model": prev_model,
                    "clip": prev_clip,
                },
            }
            prev_model, prev_clip = [nid, 0], [nid, 1]
        graph["7"]["inputs"]["model"] = prev_model
        for nid in ("4", "5"):
            graph[nid]["inputs"]["clip"] = prev_clip

    # `comfy run --workflow` wants the BARE API graph
    # (node id -> {class_type, inputs}), not the {"prompt": ...} body that a
    # raw POST /prompt takes.
    with open(args.out, "w") as f:
        json.dump(graph, f)

    # Sanity check the fields ComfyUI will validate.
    problems = []
    node1 = graph.get("1", {})
    if node1.get("inputs", {}).get("ckpt_name", "") == "":
        problems.append("node 1 ckpt_name is empty")
    node7 = graph.get("7", {})
    for k in ("sampler_name", "scheduler"):
        if node7.get("inputs", {}).get(k, "") == "":
            problems.append(f"node 7 {k} is empty")
    if problems:
        print("VALIDATION FAILED: " + "; ".join(problems), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
