# Deployment

## Prepare the project

Use the Codex project-listing tool to resolve the local project ID from the workspace path. If the directory is not registered, register it through an available supported tool, or generate the workspace first and ask the user to open that directory as a local Codex project before continuing.

Read existing rules, learning records, and any registrations in `.study-system/roles.json` and `.study-system/threads.json`. If an existing workspace uses different file names, retain those files and adapt the role prompts to them.

For a standard layout, create a temporary JSON specification from the user's course list and run:

```sh
python3 /path/to/study-relay/scripts/scaffold.py --workspace /path/to/workspace --spec /path/to/spec.json
```

```json
{
  "term": "Sample Term",
  "timezone": "Etc/UTC",
  "teaching_preferences": "Start with hints and offer full solutions after an attempt.",
  "courses": [
    {"key": "design-fundamentals", "title": "Design Fundamentals"},
    {"key": "applied-statistics", "title": "Applied Statistics"}
  ]
}
```

Use the real project time zone; the example uses UTC for a disposable trial. Use a stable course key made of ASCII letters, digits, underscores, or hyphens. The learner can supply course names without codes. The optional teaching_preferences field is a short string from intake. It appears in the Study Plan and each course role's first prompt. The script creates a Learning Log, a Markdown Mistake Notebook, and an offline HTML reference page for each course, plus the shared workspace records. It creates only missing files and refuses to silently replace a different role plan. For an approved roster change, reconcile the role plan and registrations, preserving history and existing conversation IDs.

## Create and verify persistent conversations

1. Create or reuse the coordinator, each course role, and the reviewer in the same project. If the host exposes the Codex desktop `create_thread` tool, pass the role title and full initial prompt from `.study-system/roles.json` and target the verified project ID in its local environment. Retain the default model and speed. Reuse an existing conversation only after verifying its project and role.
2. In `.study-system/threads.json`, record each project ID, role key, title, thread ID when returned, and status. Save pending creation before sending the request and save the result before waiting for acknowledgment. If its outcome is uncertain, list the project's chats and match the working directory and first role message before retrying. If there is an ambiguous match, leave it pending and ask which thread to reuse.
3. With the host chat-reading tool, such as `read_thread`, verify the workspace, initial message, and assistant reply beginning with the expected acknowledgment. Verify that the reply identifies the records read and any blockers. Update the conversation registry in the Study Log and preserve existing entries.
4. Where chat tools are unavailable, finish the records and point the learner to the ready-to-send role prompts. Distinguish verified chats, pending chats, and prompts for manual use. A later run can resume from the registration.
5. For requested scheduling, verify the time zone, cadence, coordinator thread, and course threads. Reuse any verified equivalent job. Report configuration and first-run verification separately. External reminders require confirmed events, recipients, and authorization.

## Optional presets and confirmed roster changes

A preset is a separate JSON file containing `timezone` and `options`; it carries no term dates, course list, or thread IDs. Pass it using `--preset /path/to/preset.json`. Explicit values from the current spec override the preset, including individual archive settings. The Study Plan records effective settings. Use `kind: "activity"` for service or other activity-based subjects. They receive their own conversation, log, and index entry. Practice notebooks and HTML notes are scaffolded for regular courses.

Supported options are `directory_style` (nested or code), `coordinator` (new or current), `mistake_book` (markdown, pdf, or off), `notes` (reference, formula, or off), `index` (standard or goodnotes), `archive` (enabled and time), and `notifications` (a map of event categories to intended channels). If the current conversation is preferred as coordinator, verify its thread ID, workspace and project membership first. Initialize its role in the current conversation, including reading the rules and returning the acknowledgment. Otherwise create one coordinator in the target project.

For an explicitly confirmed course addition or removal, rerun with `--update-roster`. Use the unchanged course keys to reuse existing threads. Keep removed courses' history and thread registrations, mark them inactive, and omit them from scheduled scope. Refresh the Study Log's active registry. When a deployment keeps an existing AGENTS.md, the dedicated Study System Rules.md still carries the learning workflow. Every generated role instruction names both files. Older projects can read the new companion file without replacing their own AGENTS.md.

## Deployment checkpoints and recovery

Keep four checks separate in the deployment report: generated files verified; chats bound to the target project; initialization replies verified; schedule configured with first write verified or pending. Before creating a chat, save a pending record. Match saved IDs first, even when a chat was renamed; update its display name after readback. After a lost creation response, inspect the target project's conversations and recover by original initialization message before attempting another create. A waiting or unreadable reply is pending, and need not trigger a new chat.

## PDF and archive operation

PDF projects need PyMuPDF available to the Python running `scripts/render_mistakes.py`. Save the active skill's location in the project's deployment record so future course chats can locate the renderer. Run it with the course's canonical JSON path and destination PDF path. The script validates the new file before replacing the current one. Projects using Markdown need no PDF dependency.

Create a schedule only with a verified coordinator, verified course thread IDs, and scheduling authorization. If an explicitly selected preset enables archiving, use its effective local time unless overridden. Record the task ID, timezone, binding, and first-write status. The task reads active course IDs from the project registry each run. Deployment persists a first-scan boundary and a separate last-success cursor for each course in `.study-system/archive-state.json`. New courses start at local midnight on their deployment day; redeployment and reactivation preserve existing boundaries. With no successful run yet, read from first_scan even if it falls on an earlier day. Read all pages in each course's window. When upgrading an older workspace, verify any earlier coverage needed and set first_scan accordingly before enabling the task. Run the coordinator's archive jobs sequentially.

For deterministic date grouping, provide `scripts/archive_window.py` a JSON object containing `timezone`, offset-bearing `cutoff`, optional offset-bearing `previous_cutoff`, optional `unverified_courses`, and `turns` with stable `id`, `course`, offset-bearing `timestamp`, and `kind` (study, setup, or unverified). Additional evidence fields pass through. For a deployed project, pass `--state <workspace>/.study-system/archive-state.json`. Before fetching evidence, run with `--windows` and a JSON payload containing the active courses, time zone, and cutoff. Use each returned start and include_start. Then run without `--windows` on the filled evidence. Merge its output by course and original calendar date and read the log back. Run with `--commit-course <key>` for each successful course only after its write is verified or a full read confirms no study. Skip this operation if the write fails. A scheduled job still needs to fetch chat evidence, distinguish actual study, and write the merged notes.

Configured notification channels are intent only. Track configuration, a scheduled smoke test, and observed receipt separately. Activate formal reminders after confirming events and recipients. Review alerts and weekly summaries also require verifying access to the local study records.


For repeatable reconciliation, `scripts/reconcile_threads.py` classifies an observed inventory without creating chats. Pass the target project ID, the roles array, registrations indexed by role key (saved ID or pending flag and original initialization prompt), an inventory-complete flag, and observed chats with project ID, ID, title, workspace verification, initial prompt, and assistant reply. A previously checked binding can carry a verified_role_key alongside its saved ID. A conflicting prompt or role yields verify-role-binding even if the reply starts with the expected text. Persist a verified role key only after an actual identity check. Never use its ready-to-create output to create a new coordinator when the verified current conversation is the chosen coordinator.

For partial archive reads, pass the full active course list in courses and any per-course saved timestamps in course_cutoffs. Mark failed or incomplete reads in unverified_courses, including courses with no turns collected. The helper excludes their partial evidence and reports retained_cutoffs. Merge only the returned study summaries. Persist a course's commit_after_write value only after its log write succeeds or after a complete read confirms there is no study to add. Retry any unverified course from its earlier cutoff.

For PDF ordering, the canonical mistake JSON may include chapter_order, an array of chapter names in syllabus order. Unlisted chapters use natural name order, with uncategorized items last. Each section shows chapter headings and sorts questions by stable ID within the chapter.
