# Execution lifecycle

1. Inspect root, branch, conflicts and dirty policy. Fetch the task; require
   eligibility for implementation. Lock and revalidate task and repository.
2. Dry run stops after preview. Otherwise probe Codex and required write
   capabilities. Create a UUID and UTC PENDING record before starting work.
3. Build bounded context from task data, root AGENTS.md and changed paths.
   Acceptance criteria are taken from the description. Never load a full backlog.
4. Persist PLANNING or RUNNING; optionally set In Progress for implementation.
   Recheck Git immediately before launching the subprocess.
5. On timeout or cancellation terminate the process group. Inspect Git again
   even on failure. Compare HEAD, branch, index and porcelain paths with hashes.
   Changes have unknown attribution. Ignored files, transient changes, nested
   repositories and simultaneous external writers may escape detection.
6. Persist SUCCEEDED, BLOCKED, FAILED, CANCELLED or TIMED_OUT. No automatic
   rollback. Success requires a zero exit and a completed turn with a final message.
   Reports contain bounded agent text, observed paths and review requirements.
   Redaction is best effort; treat the database and CLI output as private.
7. For opted-in writes, recheck status before review/block and record sync
   failure separately. There is no distributed transaction or automatic retry.
   Locks release on context exit. Preflight refusals do not create journal rows.

Unfinished rows whose PID no longer exists appear as INTERRUPTED. PID reuse
can obscure a crash. After forced termination inspect the checkout and child
processes before starting another run. External validation and completion are human decisions.
