"""Build and pilot chosen templates in a temporary workspace, without writing anything in this repository.

    python scripts/try_template.py <template-id> [<template-id> ...] [--model <model id>] [--first]

Packs every package in sources/ into the temporary workspace, saves and publishes each chosen template's
configuration, and runs a pilot of every condition with the free test model, printing each run's status and
measures. --model runs the pilots with that model instead (every "default" model reference is replaced), and
--first pilots only each template's first condition. Use it while writing a template; scripts/build.py and scripts/verify.py remain the release steps.
"""

import json
import sys
import tempfile
from pathlib import Path

from build import API, ROOT, install, load, workspace
from verify import wait


def with_model(value, model):
    if isinstance(value, dict):
        return {key: model if key == "model_ref" and item == "default" else with_model(item, model)
                for key, item in value.items()}
    return [with_model(item, model) for item in value] if isinstance(value, list) else value


def main(arguments):
    model = arguments[arguments.index("--model") + 1] if "--model" in arguments else None
    chosen = [item for index, item in enumerate(arguments)
              if not item.startswith("--") and not (index and arguments[index - 1] == "--model")]
    pack = load(__import__("build").APP / "human_not_found_build_pack/sdk/pack_python.py", "pack_python")
    templates = {item["id"]: item for item in load(ROOT / "sources/templates.py", "templates").TEMPLATES}
    missing = [name for name in chosen if name not in templates]
    if missing or not chosen:
        print("Unknown template IDs:", ", ".join(missing) or "(none given)", "\nKnown:", ", ".join(templates))
        return 2
    failures = 0
    with tempfile.TemporaryDirectory() as folder, workspace(folder) as client:
        bundles = []
        for source in sorted(path for path in (ROOT / "sources").iterdir() if (path / "manifest.json").exists()):
            out = Path(folder) / f"{source.name}.hnf.json"
            out.write_text(json.dumps(pack.package(source / "component.py", source / "manifest.json")))
            bundles.append(out)
        install(client, bundles)
        study = client.post(API + "/studies", json={"name": "Try", "description": ""}).json()
        task = client.post(f"{API}/studies/{study['id']}/tasks", json={"name": "Try", "description": ""}).json()
        for name in chosen:
            spec = with_model(templates[name]["spec"], model) if model else templates[name]["spec"]
            draft = client.post(API + "/experiments", params={"task_id": task["id"]}, json=spec,
                                headers={"Idempotency-Key": "try-" + name})
            if draft.status_code != 201 or draft.json()["field_errors"]:
                print(f"FAIL {name}: the configuration does not save: {draft.text}")
                failures += 1
                continue
            record = draft.json()
            version = client.post(f"{API}/experiments/{record['id']}/versions", json={"revision": record["revision"]})
            if version.status_code != 201:
                print(f"FAIL {name}: the configuration does not publish: {version.text}")
                failures += 1
                continue
            for condition in spec["conditions"][:1 if "--first" in arguments else None]:
                started = client.post(f"{API}/experiment-versions/{version.json()['id']}/pilot",
                                      json={"condition_id": condition["id"]},
                                      headers={"Idempotency-Key": f"try-{name}-{condition['id']}"})
                if started.status_code != 202:
                    print(f"FAIL {name} / {condition['id']}: pilot not started: {started.text}")
                    failures += 1
                    continue
                run = wait(client, started.json()["run_ids"][0], seconds=3600)
                metrics = run.get("metrics") or []
                ok = run["status"] == "COMPLETED" and metrics and all(item["status"] == "ok" for item in metrics)
                failures += not ok
                print(f"{'PASS' if ok else 'FAIL'} {name} / {condition['id']}: {run['status']}; "
                      + "; ".join(f"{item['id']}={item['value']} ({item['status']}) {json.dumps(item.get('details'))[:300]}"
                                  for item in metrics)
                      + ("" if ok else f"; error: {run.get('error')}"), flush=True)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
