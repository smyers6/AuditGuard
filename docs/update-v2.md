# Update the existing GitHub repository

1. Preserve the original project and remote history; optionally create a private backup branch or tag v1.0.0.
2. Download the complete ZIP and extract it for local testing. Alternatively download both numbered upload batches. They contain root-relative files; do not upload the ZIP files or outer part folders.
3. Open the existing AuditGuard AI GitHub repository, choose Add file > Upload files, select all contents of batch 1, commit, then repeat with batch 2. Check hidden `.agents`, `.github`, and `.gitignore` are present. Do not create another repository. If using a single full ZIP, extract its `AuditGuard-AI` folder and upload files in batches of fewer than 100.
4. Browser uploads replace matching paths and add new files; this release removes no original v1 publication files. Do not delete unrelated remote work. If an obsolete `LICENSE-PROPOSAL.md` exists remotely from an earlier draft, remove it only after confirming `LICENSE` is present.
5. Confirm README, license, Skill path and Actions workflow; run the commands documented in README. Hosted CI and Agent tests are still pending until you actually run them. Use the release title `AuditGuard AI v2.0.0` only after confirming the repository state. Keep examples synthetic; do not commit private outputs.

No public repository was modified by this build. Original MIT attribution is preserved. The original ZIP remains unchanged.
