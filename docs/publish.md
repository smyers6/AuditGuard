# Publish on GitHub (only after approval)

Extract the repository ZIP. Review the source, examples, `docs/limitations.md` and `LICENSE`. Confirm your right to publish under the included MIT terms and verify the copyright attribution before making the repository public. Review your school's course materials policies; this repo does not include the assignment PDF or original class ZIP.

Use a Git checkout of the [existing AuditGuard repository](https://github.com/smyers6/AuditGuard) and create a branch from its current default branch. If applying a ZIP release, extract both parts into a separate directory and review the differences before copying files to your checkout. Keep the relative paths and include dot-directories. Review independently edited files and obsolete paths before staging changes.

Verify the root `README.md` and `LICENSE`, `.github/workflows/tests.yml`, and `.agents/skills/auditguard/SKILL.md`. Inspect the staged diff and run the local tests before committing. Push the reviewed branch and open a pull request. Check the Actions tab for the actual hosted run.

Run the included Agent evaluations in a local Codex session.

Suggested description: `Synthetic accounts payable control testing with deterministic Python validation, reusable Agent Skill instructions, and audit workpapers.`

Suggested topics: `accounting`, `internal-controls`, `audit`, `python`, `agent-skills`, `accounts-payable`, `codex`.
