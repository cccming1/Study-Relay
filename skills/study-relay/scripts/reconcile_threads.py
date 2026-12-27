"""Classify observed project chats without creating or changing conversations."""
import argparse
import json
from pathlib import Path
import re


def reconcile(payload):
    project = payload["project_id"]
    previous = payload.get("registrations", {})
    observations = [chat for chat in payload["observations"] if chat.get("project_id") == project]
    if payload.get("saved_project_id", project) != project:
        raise ValueError("saved registrations belong to another project")
    by_id = {chat["id"]: chat for chat in observations}
    output = {}
    prompt_owners = {role["prompt"]: role["key"] for role in payload["roles"]}
    for role in payload["roles"]:
        key = role["key"]
        record = dict(previous.get(key, {}))
        identity = record.get("id")
        expected = {prompt for prompt in (role["prompt"], record.get("initial_prompt"))
                    if prompt and prompt_owners.get(prompt, key) == key}
        if identity:
            candidate = by_id.get(identity)
        else:
            matches = [chat for chat in observations if chat.get("initial_prompt") in expected]
            if len(matches) > 1:
                output[key] = {**record, "action": "resolve-ambiguous-match"}
                continue
            candidate = matches[0] if matches else None
        if candidate:
            prompt = candidate.get("initial_prompt")
            observed_role = candidate.get("verified_role_key")
            known_binding = identity == candidate["id"] and record.get("verified_role_key") == key
            conflict = bool((prompt and prompt not in expected) or (observed_role and observed_role != key)
                            or (record.get("verified_role_key") not in (None, key)))
            role_verified = prompt in expected or known_binding or observed_role == key
            receipt = candidate.get("assistant_reply") or ""
            acknowledged = re.match(re.escape(role["receipt"]) + r"(?=$|[\s:.,;])", receipt)
            if conflict or not role_verified:
                action = "verify-role-binding"
            elif candidate.get("workspace_verified") and acknowledged:
                action = "reuse-verified"
            else:
                action = "read-acknowledgment"
            output[key] = {**record, "id": candidate["id"], "title": candidate["title"], "action": action}
        elif identity or record.get("pending") or not payload.get("inventory_complete"):
            output[key] = {**record, "action": "recover-before-create"}
        else:
            output[key] = {"title": role["title"], "action": "ready-to-create"}
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observations", type=Path)
    args = parser.parse_args()
    print(json.dumps(reconcile(json.loads(args.observations.read_text(encoding="utf-8"))), ensure_ascii=False, indent=2))
