---
name: study-relay
description: Set up or resume a semester-long study team in Codex from a syllabus or course list. Create shared learning logs, mistake notebooks, and reference notes, plus a coordinator, one persistent conversation per course, and a reviewer where project chat tools are available. Use for initial setup, roster changes, or deployment recovery.
---

# Deploy a study system

Deploy a coordinator, one persistent conversation per course or subject, and a reviewer in a shared local Codex project. Use the current project unless the user specifies another. For a preview, show the proposed roles and files.

## Presets

Use a preset only when the learner selects it or a saved project configuration already specifies it. Resolve a named preset in the installed skill's optional presets directory, or use a supplied JSON file. Load preset defaults before intake and ask only about remaining inputs. Use teaching defaults if a selected preset is meant to minimize intake, unless the learner provides a preference. Use the current project name unless the learner names the term. For a verified repeat deployment, resume from saved roles and thread IDs.

## First-time setup

When invoked on its own or with incomplete setup information, first read any available syllabus and project settings, then ask one short set of questions in the conversation. Ask only for inputs that are missing:

- What should the term or study project be called? The current project name is an acceptable default.
- What courses or subjects are you taking? List their names or attach a syllabus. Derive the course count from the list and clarify only a mismatch or ambiguity.
- What time zone should study dates use, if it is unknown?
- How should course assistants teach? Examples: hints before solutions, step-by-step explanations, examples first, or quiz-first. The learner can say 'use defaults' or give course-specific preferences.

Tell the learner that their answers will be used to deploy the roles in the target project. Wait for the roster and any unresolved project or time-zone choice before generating records or creating conversations. Treat explicitly skipped preferences as defaults. Reuse saved inputs when resuming; a complete deploy request can proceed immediately. For a new deployment, only ask about optional preferences if they were not supplied or explicitly waived.

1. Read the project rules and any existing study records. Use the course titles from the supplied syllabus or list. Resolve the time zone from the project or the user's confirmed local settings, asking only if it cannot be determined. Derive stable directory keys from course names or supplied identifiers.
2. Follow [Deployment](references/deployment.md) to pass the learner's teaching preferences into the Study Plan and course initialization prompts, scaffold missing records, identify the target project, and create or reuse its role conversations.
3. Save actual thread IDs as they are returned. Read back the workspace, first role instruction, and initialization replies. Resume interrupted deployments from the saved registration. Report verified, pending, and unavailable roles.

Record only verified materials, roles, and goals during setup. Add learning results after the learner has done the work. Schedule archiving only if requested and supported, after verifying the coordinator and schedule.

## Example request

> $study-relay Deploy a study system from this syllabus. Create a coordinator, one independent conversation per course, and a reviewer in this project. Send their role instructions and verify acknowledgment.
