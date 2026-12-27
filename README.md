# Study Relay for Codex

**Turn a syllabus into a coordinated study team in Codex.**

Give Codex your course list and teaching preferences. This skill sets up a shared study workspace with a **coordinator**, **one assistant per course**, and a **reviewer**. Each role gets its own instructions and works from the same records, so a problem raised in one course can become an actionable handoff to another.

## What it does

| Feature | What happens in practice |
| --- | --- |
| **Course chats with defined roles** | Where Codex exposes project chat tools, the skill creates separate, persistent conversations, sends the role instructions, and checks for initialization replies. |
| **Cross-course handoffs** | A course assistant records a blocker and a completion check. The coordinator assigns the prerequisite work and closes the handoff after the original course verifies the result. |
| **Mistake notebooks** | When you ask for help with a problem, the course assistant records the source, your approach, the first verified error, and a retry hint. The same entry stays open until you can solve it independently and explain the original error. Markdown is the default; PDF export is optional. |
| **Learning logs and review** | Per-course logs record what you studied and what to try next. The reviewer looks at actual work against agreed goals. Optional archiving keeps a separate cursor per course, so an incomplete read can be retried without advancing past missing evidence. |
| **Offline HTML reference notes** | Each course gets a page for confirmed concepts, definitions, and formulas. Native MathML displays formulas offline while retaining their LaTeX source. |
| **Setup you can rerun** | The skill asks only for missing setup details, records your preferences, and resumes an interrupted deployment using verified thread IDs. |

### Example: a blocker across two courses

You get stuck on a derivation in Applied Statistics. That assistant records the problem and flags an algebra prerequisite. The coordinator hands it off to the Algebra chat, where you practice the missing step. Back in Applied Statistics, you solve a fresh problem independently. The assistant updates your mistake notebook and the coordinator closes the handoff. When each chat runs, it picks up its part from the shared project records.

## Quick start

1. Copy [`skills/study-relay/`](skills/study-relay) into `.agents/skills/` in your project, or into `~/.agents/skills/` for use across projects. Open a Codex session in the target project. [Codex skill installation](https://developers.openai.com/api/reference/cli)
2. Start in an empty local project and send `$study-relay` to answer a short setup questionnaire. You can also give Codex everything up front:

   > $study-relay Deploy a study system in this project for Algebra and Applied Statistics. Use my local time zone and give hints before full solutions. Create the coordinator, course assistants, and reviewer, and verify their replies. Leave scheduled archiving off for this trial.

3. Check that the study files were created. On desktop setups with project chat tools, you should also see **four conversations** and their entries in `Study Log.md`. Ask the Applied Statistics assistant for help with a problem to try the mistake notebook.

## Requirements and verification

- The workspace generator uses Python 3.9+ and an IANA time-zone database. The optional PDF renderer requires PyMuPDF.
- Persistent chat creation and scheduled archiving depend on the tools available in your Codex environment. Without project chat tools, setup still generates the study records and ready-to-send role instructions.
- The scaffold and archive cursor tests run locally. Role initialization and archive log writes were also exercised in isolated Codex CLI sessions using test data. Desktop chat binding and an actual scheduled archive run still need end-to-end verification.
- See the [deployment guide](skills/study-relay/references/deployment.md) for optional presets, roster changes, and recovery. Keep generated course records and deployment state private if you publish your own copy.

Run the included archive regression tests from the repository root:

```sh
python3 -m unittest discover -s skills/study-relay/tests -v
```
