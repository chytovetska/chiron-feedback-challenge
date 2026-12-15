# AI logs

Conversations with AI tools during development, so that decisions and checks can be traced.

- **Claude Code**: exported sessions that built and evaluated the pipeline in `code/` (implementation, runs, eval, fixes).
- **Project chat (Claude)**: the conversation used for architecture, labels review and planning (`architecture_v5.md`, earlier versions in `old/`).

Files:
- `ai_logs_1.md`: the project chat (Claude as coordinator), 13–15.12.2026: understanding the task, architecture, labels, planning.
- `ai_logs_2.md`: the Claude Code session of 14–15.12.2026 (user requests and assistant replies; tool calls, tool outputs and internal reasoning omitted).

The texts are somewhat simplified: the original messages had a lot of swearing, which was taken out. Long replies in `ai_logs_1.md` are shortened where marked […].

Before publishing, API keys and e-mail addresses were removed from the exports (`ai_logs_1.md` keeps the author's first name). Keys were only ever kept in `code/.env`, which is not committed.

Related: `dev_log.md` (engineering log, process errors spotted by human / by AI) and `code/eval/process_errors.md` (the agent's own errors).
