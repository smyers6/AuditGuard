# Publish on GitHub (only after approval)

1. Extract the repository ZIP. Review the source, examples, `docs/limitations.md` and `LICENSE`. Confirm your right to publish under the included MIT terms and verify the copyright attribution before making the repository public. Review your school's course materials policies; this repo does not include the assignment PDF or original class ZIP.
2. At https://github.com/new create an empty repository named `auditguard-ai`. Choose private visibility for initial review; you can make it public later. Do not initialize a README, license or `.gitignore`; these are included.

For a browser-only upload, choose **uploading an existing file**, select the contents of the extracted repository root, and commit. Confirm that `.agents/skills/auditguard/SKILL.md`, `.github/workflows/tests.yml`, `LICENSE`, and `README.md` appear in the repository. If the browser omits dot-directories, use the Git method below.
3. Install Git if needed (https://git-scm.com/downloads). In PowerShell in the extracted root, run:

```powershell
git init
git add .
git status
git commit -m "Initial AuditGuard AI prototype"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/auditguard-ai.git
git push -u origin main
```

Replace `YOUR-USERNAME` with your actual GitHub username. Sign in through Git's supported authentication mechanism when requested. Never place access tokens in files. If Git requests author details, configure your own preferred Git name/email locally; do not use someone else's. Inspect staged files before commit.

4. On GitHub, check the Actions tab for the real workflow result. Do not advertise CI as passing until you see it pass. Open the README and inspect all published files, including dot-directories. Complete Agent evals separately in local Codex. Once satisfied and authorized to publish, change repository visibility to Public if desired.

Suggested description: `Synthetic accounts payable control testing with deterministic Python validation, reusable Agent Skill instructions, and audit workpapers.`

Suggested topics: `accounting`, `internal-controls`, `audit`, `python`, `agent-skills`, `accounts-payable`, `codex`.
