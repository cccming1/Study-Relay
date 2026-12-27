"""Create study files and a resumable role plan from a course list."""

import argparse
import json
import os
import re
import tempfile
from copy import deepcopy
from datetime import datetime
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

PLAN = "Study Plan.md"
OVERVIEW = "Study Overview.md"
LOG = "Study Log.md"
INDEX = "Materials Index.md"
RULES = "Study System Rules.md"
MANIFEST = ".study-system/roles.json"
ARCHIVE_STATE = ".study-system/archive-state.json"
DEFAULTS = {
    "directory_style": "nested",
    "coordinator": "new",
    "mistake_book": "markdown",
    "notes": "reference",
    "index": "standard",
    "archive": {"enabled": False, "time": None},
    "notifications": {},
}


def atomic_write(path, content):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as out:
        staged = Path(out.name)
        try:
            out.write(content)
            out.close()
            os.replace(staged, path)
        finally:
            staged.unlink(missing_ok=True)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def single_line(value):
    value = value.strip()
    if not value or any(ord(char) < 32 for char in value):
        raise ValueError("expected a nonempty single line")
    return value


def read_spec(path, preset_path=None):
    spec = load(path)
    preset = load(preset_path) if preset_path else {}
    options = deepcopy(DEFAULTS)
    for overrides in (preset.get("options", {}), spec.get("options", {})):
        unknown = overrides.keys() - options.keys()
        if unknown:
            raise ValueError(f"unknown options: {sorted(unknown)}")
        for key, value in overrides.items():
            options[key] = {**options[key], **value} if isinstance(options[key], dict) else value
    for key, choices in {
        "directory_style": ("nested", "code"),
        "coordinator": ("new", "current"),
        "mistake_book": ("markdown", "pdf", "off"),
        "notes": ("reference", "formula", "off"),
        "index": ("standard", "goodnotes"),
    }.items():
        if options[key] not in choices:
            raise ValueError(f"invalid {key}: {options[key]}")
    archive = options["archive"]
    if not isinstance(archive["enabled"], bool):
        raise ValueError("archive.enabled must be boolean")
    if archive["enabled"] and not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", archive["time"] or ""):
        raise ValueError("enabled archiving requires an HH:MM time")

    timezone = spec.get("timezone", preset.get("timezone"))
    ZoneInfo(timezone)
    courses = {}
    for item in spec["courses"]:
        key = single_line(item["key"])
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", key):
            raise ValueError(f"invalid course key: {key}")
        if options["directory_style"] == "nested":
            key = key.lower()
        if key.casefold() in {value.casefold() for value in courses}:
            raise ValueError(f"repeated course key: {key}")
        title = single_line(item.get("title", key))
        kind = item.get("kind", "course")
        if kind not in ("course", "activity"):
            raise ValueError(f"invalid course kind: {kind}")
        courses[key] = {"title": title, "kind": kind}
    if not courses:
        raise ValueError("at least one course is required")
    preferences = " ".join(spec.get("teaching_preferences", "").split())
    return single_line(spec["term"]), timezone, courses, preferences, options


def make_role(term, key, title, purpose, entries):
    receipt = f"Initialization complete | {key}"
    prompt = (
        f"You are assigned the role {title} for {term} in this shared local project.\n"
        f"Read AGENTS.md, {RULES}, {PLAN}, and {entries}.\n"
        f"{purpose}\n"
        "Initialize only. Preserve records and use actual evidence for learning results.\n"
        f"Start your reply with '{receipt}', then name the records read and your first suggested action. "
        "Report blocked access instead of acknowledging completion."
    )
    return {"key": key, "title": title, "prompt": prompt, "receipt": receipt}


def build(term, timezone, courses, preferences, options, assets):
    rule_text = (assets / "AGENTS.md").read_text(encoding="utf-8")
    config = json.dumps(options, ensure_ascii=False, indent=2)
    files = {
        "AGENTS.md": f"# Study workspace\n\nRead [Study System Rules]({RULES.replace(' ', '%20')}) and the Study Plan.\n",
        RULES: rule_text,
        PLAN: (assets / "Study-Plan.md").read_text(encoding="utf-8")
        .replace("{{TERM}}", term)
        .replace("{{TIMEZONE}}", timezone)
        .replace("{{TEACHING_PREFERENCES}}", preferences or "Use the default course rules.")
        .replace("{{COURSES}}", "\n".join(f"- {key}: {value['title']} ({value['kind']})" for key, value in courses.items()))
        + f"\n## Effective Deployment Settings\n\n```json\n{config}\n```\n",
        OVERVIEW: "# Study Overview\n\n## Agreed Goals\n\nAwaiting confirmation.\n\n## Course Stages\n",
        LOG: "# Study Log\n\n## Conversation Registry\n\nAwaiting verification.\n\n"
             "## Decisions and Handoffs\n\n## Archiving and Notifications\n",
        INDEX: "# Materials Index\n",
    }
    roles = [make_role(term, "coordinator", f"{term} Coordinator",
                       "Maintain milestones, cross-course handoffs, and closure evidence.",
                       f"{OVERVIEW}, {LOG}, and {INDEX}")]
    sections = {}
    notes_template = (assets / "Reference-Notes.html").read_text(encoding="utf-8")
    for key, course in courses.items():
        title, kind = course["title"], course["kind"]
        folder = key if options["directory_style"] == "code" else f"courses/course-{key}"
        log = f"{folder}/Learning Log.md"
        files[log] = f"# {title} Learning Log\n\n## Study Sessions\n\n## Escalations\n"
        entries = [log]
        if kind == "course":
            if options["mistake_book"] == "markdown":
                book = f"{folder}/Mistake Notebook.md"
                files[book] = f"# {title} Mistake Notebook\n\n## Needs Attempt\n\n## Needs Independent Retry\n\n## Resolved\n"
                entries.append(book)
            if options["mistake_book"] == "pdf":
                book = f"{folder}/.mistakes/items.json"
                files[book] = json.dumps({"course": key, "items": []}, indent=2) + "\n"
                entries.append(book)
            if options["notes"] != "off":
                name = f"{key} Formula Notes.html" if options["notes"] == "formula" else "Reference Notes.html"
                notes = f"{folder}/{name}"
                page = notes_template.replace("{{COURSE_TITLE}}", escape(title))
                if options["notes"] == "formula":
                    page = page.replace("Reference Notes", "Formula Notes").replace(
                        "Confirmed concepts, definitions, and formulas", "Confirmed formulas and their conditions of use")
                files[notes] = page
                entries.append(notes)
        overview = f"\n### {key}: {title}\n\n- Completed: Pending review.\n- Current stage: Pending review.\n- Next milestone: Pending confirmation.\n"
        index = f"\n## {key}: {title}\n\n- Local folder: `{folder}/`. Materials await verification.\n"
        if options["index"] == "goodnotes":
            index += "- Goodnotes original: Pending confirmation.\n- Readable PDF backup: Pending verification.\n"
        sections[key] = {PLAN: f"- {key}: {title} ({kind})\n", OVERVIEW: overview, INDEX: index}
        files[OVERVIEW] += overview
        files[INDEX] += index
        purpose = ("Track activity progress, reflections, and deliverables." if kind == "activity"
                   else "Handle learning support, independent retries, and escalations.")
        if preferences:
            purpose += f" Apply relevant learner preferences: {preferences}"
        roles.append(make_role(term, f"course:{key}", f"Course: {title} ({key})", purpose,
                               ", ".join([OVERVIEW, INDEX, *entries])))
    files[OVERVIEW] += "\n## Cross-Course Work\n\nNo confirmed items.\n"
    roles.append(make_role(term, "reviewer", f"{term} Reviewer",
                           "Review confirmed goals against evidence and record follow-up suggestions.",
                           f"{OVERVIEW} and {LOG}"))
    manifest = dict(term=term, timezone=timezone, courses=courses, options=options,
                    teaching_preferences=preferences, roles=roles)
    return files, manifest, sections


def deploy(workspace, files, manifest, sections, update_roster):
    paths = {name: workspace / name for name in [*files, MANIFEST, ARCHIVE_STATE]}
    for name, path in paths.items():
        if workspace not in path.resolve().parents or path.is_symlink():
            raise ValueError(f"unsafe output path: {name}")
        if path.exists() and not path.is_file():
            raise ValueError(f"expected a regular file: {name}")
        if any(parent.exists() and not parent.is_dir() for parent in path.parents):
            raise ValueError(f"invalid parent of {name}")

    manifest_path = paths[MANIFEST]
    previous = load(manifest_path) if manifest_path.exists() else None
    added, removed = [], []
    inactive = set()
    if previous:
        for field, default in [("term", None), ("timezone", None), ("options", DEFAULTS), ("teaching_preferences", "")]:
            if previous.get(field, default) != manifest[field]:
                raise ValueError(f"saved {field} differs; reconcile project settings before deployment")
        old = {key: {"title": value, "kind": "course"} if isinstance(value, str) else value
               for key, value in previous["courses"].items()}
        new = manifest["courses"]
        inactive.update(previous.get("inactive_courses", []))
        if paths[PLAN].exists():
            for line in paths[PLAN].read_text(encoding="utf-8").splitlines():
                prefix = "Inactive courses (history retained): "
                if line.startswith(prefix):
                    inactive.update(line.removeprefix(prefix).rstrip(".").split(", "))
        if old != new and not update_roster:
            raise ValueError("the roster changed; use --update-roster after the learner confirms it")
        if any(old[key] != new[key] for key in old.keys() & new.keys()):
            raise ValueError("reconcile existing course titles or kinds before deployment")
        added, removed = [key for key in new if key not in old], [key for key in old if key not in new]

    inactive.update(removed)
    inactive.difference_update(manifest["courses"])
    if inactive:
        manifest["inactive_courses"] = sorted(inactive)

    result = dict(workspace=str(workspace), manifest=MANIFEST, created=[], kept=[], added=added, removed=removed)
    for name, content in files.items():
        path = paths[name]
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with path.open("x", encoding="utf-8") as output:
                output.write(content)
        except FileExistsError:
            result["kept"].append(name)
        else:
            result["created"].append(name)

    if added or removed:
        for name in (PLAN, OVERVIEW, INDEX):
            if name not in result["kept"]:
                continue
            path = paths[name]
            current = path.read_text(encoding="utf-8")
            for key in added:
                marker = f"<!-- roster-add:{key} -->"
                if name == PLAN:
                    existing = re.search(rf"(?m)^- {re.escape(key)}: ", current)
                else:
                    heading = "###" if name == OVERVIEW else "##"
                    title = re.escape(manifest["courses"][key]["title"])
                    existing = re.search(rf"(?m)^{heading} (?:{re.escape(key)}: |{title}$)", current)
                if marker not in current and not existing:
                    current += f"\n{marker}\n{sections[key][name]}"
            if name == PLAN:
                current = re.sub(r"(?m)^Inactive courses \(history retained\): .+\.\n", "", current)
                if inactive:
                    current += f"\nInactive courses (history retained): {', '.join(sorted(inactive))}.\n"
            atomic_write(path, current)
    state_path = paths[ARCHIVE_STATE]
    state = load(state_path) if state_path.exists() else {"courses": {}}
    cursors = state["courses"]
    new_cursors = manifest["courses"].keys() - cursors.keys()
    if new_cursors:
        first_scan = datetime.now(ZoneInfo(manifest["timezone"])).replace(
            hour=0, minute=0, second=0, microsecond=0
        ).isoformat()
        for key in sorted(new_cursors):
            cursors[key] = {"first_scan": first_scan, "last_success": None}
        state_path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write(state_path, json.dumps(state, ensure_ascii=False, indent=2) + "\n")
        result["archive_state"] = ARCHIVE_STATE
    if manifest != previous:
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write(manifest_path, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--spec", required=True, type=Path)
    parser.add_argument("--preset", type=Path)
    parser.add_argument("--update-roster", action="store_true")
    args = parser.parse_args()
    try:
        settings = read_spec(args.spec, args.preset)
        assets = Path(__file__).resolve().parents[1] / "assets"
        files, manifest, sections = build(*settings, assets)
        result = deploy(args.workspace.resolve(), files, manifest, sections, args.update_roster)
    except (AttributeError, KeyError, OSError, TypeError, ValueError, ZoneInfoNotFoundError) as exc:
        parser.exit(1, f"Deployment could not continue: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
