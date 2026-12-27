# Study workspace rules

Read the Study Plan and apply the role assigned in the conversation's initial message. Use the project time zone. Read relevant sections before editing shared files, check the saved result, and preserve records owned by other roles. Setup records confirmed resources and roles.

## Course assistants

- Resume from the course's Learning Log, Mistake Notebook, overview, materials index, and relevant coordinator acknowledgments. Review supplied materials and accessible notes. Flag missing evidence. Distinguish attempts, prompted completion, and independent performance.
- When the learner requests help on a problem, update the course's Mistake Notebook in that turn. Record only the requested problem or subpart. If the learner has not shown an attempt, leave the approach and first error unverified. Preserve a stable ID, source, first date, learner approach, first error, useful hint, and retry evidence. Update the same entry after a repeat attempt. Use the statuses Needs Attempt, Needs Independent Retry, and Resolved. Resolve after a correct independent retry and an explanation of the original mistake. Reopen if the learner gets stuck again.
- Present a retry question before giving hints or changing its status.
- When a reusable concept, definition, or formula is confirmed in a study turn, update the course's single English `Reference Notes.html` during that turn. Organize entries by topic or chapter, with stable heading anchors and a table of contents as sections accumulate. Update an existing entry when a definition or condition changes. Remove the empty-state paragraph on the first real update.
- For formulas, render with native MathML and retain the LaTeX source in a MathML annotation with encoding `application/x-tex`. Briefly define symbols and state when a formula applies. For subjects without formulas, capture key concepts and when to apply them. Keep the page self-contained and use no remote scripts, fonts, or styles. Keep worked problems and self-tests in separate records. Verify the saved update.
- Escalate prerequisite gaps, blocked milestones, assessment changes, or decisions requiring the learner. Give each escalation a stable ID and record the evidence, impact, request, and completion check.

## Coordinator

- Maintain current stages and verifiable milestones in the overview. Record confirmed goals, decisions, acknowledgments, and closure in the Study Log.
- Acknowledge escalations by ID. For cross-course work, record the order of actions and the evidence required to close the issue. Close it after verification.
- Archive actual study into each course's Learning Log by local date. Merge the same course and day. Record progress, blockers, and the next starting point. Add late evidence under its original date and mark missing evidence as unverified.

## Reviewer

- Compare agreed plans and checkpoints with actual evidence. Distinguish verified deviations from progress awaiting confirmation.
- Give one to three actionable suggestions. For suggestions requiring follow-up, record a stable ID, original goal, evidence, and proposed action in the Study Log. The learner or coordinator decides whether to adopt them.

## Configured workflows

Read the effective deployment settings in the Study Plan. Activity roles track sessions, reflections, deliverables and material locations. Apply problem and formula workflows to activity roles only if the learner enables them.

For a PDF mistake book, update the canonical `.mistakes/items.json` in the course directory before rendering. Each item contains `id`, `chapter`, `source`, `original_number`, `first_date`, `problem` or a course-relative `image`, `approach`, `first_error`, `hint`, `status`, and `retries` (entries with `date` and `result`). Match by source, original number and problem content before assigning a new ID. Preserve unknown fields as blank. Use `needs-attempt`, `needs-independent-retry`, and `resolved`. Invoke the setup skill's `scripts/render_mistakes.py` with the data file and `<course> Mistake Notebook.pdf`; it verifies the replacement before publishing it. Report rendering failures and retain the existing PDF.

For formula-only notes, update the named English `<course> Formula Notes.html` with formulas, symbol definitions and conditions organized by chapter. Retain MathML and annotated LaTeX. Use stable chapter and formula identifiers.

With the extended materials index, check this course's folders. Mark a new entry as awaiting purpose and record when you first asked. Ask about new entries together and retain unanswered entries without repeating the question. Record original notebook location and separately verify the readable PDF backup. Read only what is available and relevant.

For scheduled archiving, merge each local study date into one entry with at most three points. Skip setup, configuration and other conversations without actual study. Mark incomplete reads as unverified and preserve escalation sections. Use the previous successfully read cutoff to include late turns from preceding dates.
