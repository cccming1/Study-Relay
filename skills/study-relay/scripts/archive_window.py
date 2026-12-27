"""Plan course scans, group readable study turns, or confirm logged cutoffs."""
import argparse
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from scaffold import atomic_write


def instant(value):
    timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if timestamp.utcoffset() is None:
        raise ValueError("timestamps require a UTC offset")
    return timestamp


def windows(payload, state=None):
    zone = ZoneInfo(payload["timezone"])
    cutoff = instant(payload["cutoff"]).astimezone(zone)
    midnight = cutoff.replace(hour=0, minute=0, second=0, microsecond=0)
    previous = payload.get("previous_cutoff")
    course_cutoffs = payload.get("course_cutoffs", {})
    courses = set(payload.get("courses", [])) | course_cutoffs.keys()
    courses.update(turn["course"] for turn in payload.get("turns", []))
    courses.update(payload.get("unverified_courses", []))
    result = {}
    for course in sorted(courses):
        cursor = state["courses"][course] if state is not None else {}
        last = cursor.get("last_success", course_cutoffs.get(course, previous))
        first = cursor.get("first_scan")
        last_time = instant(last) if last else None
        first_time = instant(first) if first else None
        if (last_time and last_time > cutoff) or (first_time and first_time > cutoff):
            raise ValueError(f"scan or success cutoff for {course} occurs after this run")
        if first_time and last_time and last_time < first_time:
            raise ValueError(f"successful cutoff for {course} predates the first scan")
        if last_time is None and first_time:
            start, inclusive = first_time, True
        elif last_time and last_time < midnight:
            start, inclusive = last_time, False
        else:
            start, inclusive = max(midnight, first_time) if first_time else midnight, True
        result[course] = {
            "start": start.astimezone(zone).isoformat(),
            "include_start": inclusive,
            "last_success": last,
            "first_scan": first,
        }
    return cutoff, result


def group(payload, state=None):
    cutoff, scans = windows(payload, state)
    result = {}
    seen = set()
    unverified = set(payload.get("unverified_courses", []))
    for turn in sorted(payload["turns"], key=lambda item: instant(item["timestamp"])):
        date = instant(turn["timestamp"]).astimezone(cutoff.tzinfo)
        course = turn["course"]
        scan = scans[course]
        start = instant(scan["start"])
        if date > cutoff or date < start or (date == start and not scan["include_start"]):
            continue
        if turn.get("kind") == "unverified":
            unverified.add(course)
        identity = (course, turn["id"])
        if turn.get("kind") == "study" and identity not in seen:
            result.setdefault(course, {}).setdefault(date.date().isoformat(), []).append(turn)
            seen.add(identity)
    return {
        "study": {course: dates for course, dates in result.items() if course not in unverified},
        "unverified_courses": sorted(unverified),
        "retained_cutoffs": {course: scans[course]["last_success"] for course in sorted(unverified)},
        "commit_after_write": {course: cutoff.isoformat() for course in sorted(scans.keys() - unverified)},
    }


def commit(path, payload, courses):
    state = json.loads(path.read_text(encoding="utf-8"))
    allowed = group(payload, state)["commit_after_write"]
    rejected = set(courses) - allowed.keys()
    if rejected:
        raise ValueError(f"cannot advance unverified courses: {', '.join(sorted(rejected))}")
    for course in courses:
        state["courses"][course]["last_success"] = allowed[course]
    atomic_write(path, json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    return {"committed": {course: allowed[course] for course in courses}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--state", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--windows", action="store_true")
    mode.add_argument("--commit-course", action="append")
    args = parser.parse_args()
    if args.commit_course and not args.state:
        parser.error("--commit-course requires --state")
    payload = json.loads(args.evidence.read_text(encoding="utf-8"))
    if args.commit_course:
        result = commit(args.state, payload, args.commit_course)
    else:
        state = json.loads(args.state.read_text(encoding="utf-8")) if args.state else None
        if args.windows:
            cutoff, scans = windows(payload, state)
            result = {"cutoff": cutoff.isoformat(), "courses": scans}
        else:
            result = group(payload, state)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
