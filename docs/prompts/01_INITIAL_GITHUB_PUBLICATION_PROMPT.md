# Antigravity First Prompt — Publish the Complete AdaptiveVision Documentation Baseline

> **COMPLETED — DO NOT RUN AGAIN**
>
> Initial documentation publication is complete in repository `https://github.com/divyd162-debug/adaptivevision` at commit `38bd567df03803084d0e92fcf3944e05a86ce8f8` (branch `main`). This prompt is retained for audit history only. Do not delete or re-execute it. Current project work is documentation review and research-protocol consolidation; no implementation is authorized.

Copy the prompt below into Antigravity after opening the `AdaptiveVision` project root.

---

You are performing the first repository setup task for AdaptiveVision. **This is documentation-only. No source-code implementation, dataset acquisition, package installation or experiment execution is authorized.**

## Project identity

- Project root: `~/Desktop/AdaptiveVision` (verify actual folder before acting).
- GitHub repository: `adaptivevision` under the authenticated owner's account.
- Default branch: `main`.
- Initial visibility: private.
- This repository contains the complete initial planning/documentation baseline.

## 1. Inspect before changing anything

Print and inspect:
- current working directory;
- full directory tree;
- Git status, branch, HEAD, remotes and recent commits if Git exists;
- whether any files or modifications already exist;
- the exact source package contents and checksums.

If this folder already contains a Git repository, remote, user work or an unexpected file, do not reset, delete or overwrite it. Stop and report the baseline and proposed safe next action.

## 2. Required documentation layout

Preserve all files and organize them as follows:

```text
AdaptiveVision/
├── README.md
├── .gitignore
├── SHA256SUMS.txt
└── docs/
    ├── 00_DOCUMENT_MAP.md
    ├── 01_PROJECT_CHARTER.md
    ├── research/
    │   ├── 01_RESEARCH_PROTOCOL_DRAFT.md
    │   ├── 02_LITERATURE_POSITIONING.md
    │   ├── 03_REVIEW_HISTORY_AND_CHANGELOG.md
    │   └── 04_CLAUDE_GEMINI_CROSSWALK.md
    ├── data/
    │   └── 01_DATASET_AND_INTEGRITY_PROTOCOL.md
    ├── architecture/
    │   ├── 01_SYSTEM_ARCHITECTURE.md
    │   ├── 02_ALGORITHM_SPECIFICATION.md
    │   └── 03_DATA_AND_ARTIFACT_CONTRACTS.md
    ├── evaluation/
    │   └── 01_EVALUATION_AND_STATISTICS.md
    ├── validation/
    │   ├── 01_HARDWARE_AND_ENVIRONMENT.md
    │   └── 02_TESTING_AND_PARITY.md
    ├── implementation/
    │   ├── 01_IMPLEMENTATION_ROADMAP.md
    │   ├── 02_ANTIGRAVITY_MASTER_INSTRUCTIONS.md
    │   └── 03_MILESTONE_ACCEPTANCE.md
    ├── governance/
    │   ├── 01_DECISION_REGISTER.md
    │   ├── 02_THREATS_TO_VALIDITY.md
    │   ├── 03_REPRODUCIBILITY_AND_CHANGE_CONTROL.md
    │   └── 04_SOURCE_REGISTER.md
    ├── appendix/
    │   └── GLOSSARY.md
    └── prompts/
        └── 01_INITIAL_GITHUB_PUBLICATION_PROMPT.md
```

The downloaded ZIP extracts a folder named `AdaptiveVision_Antigravity_Docs`. The owner should rename that folder to `AdaptiveVision` and open it as the project root before running this task. Verify exact filenames. Preserve content byte-for-byte during the initial organization; do not rewrite scientific documents in this task. Create `.gitignore` conservatively if required.

## 3. Integrity and scope

- Verify all expected Markdown files exist and are readable.
- Generate SHA-256 for every Markdown document and `.gitignore` before and after copying; verify identical content. Regenerate `SHA256SUMS.txt` only after final copy and verify the manifest itself.
- Do not silently add missing content.
- Do not create code directories or placeholder Python files.
- Do not download VisA, MVTec or model weights.
- Do not create a virtual environment or install packages.
- Do not commit datasets, caches, logs, model weights, `.env`, credentials, API keys or unrelated files.
- Ensure links in README/document map resolve locally.
- Ensure no draft is labelled frozen.

## 4. GitHub setup

Check authenticated GitHub access and whether `adaptivevision` already exists under the authenticated account.

- If it does not exist, create a new **private** repository with no generated README/license/gitignore.
- If it exists, verify exact owner, visibility, default branch and history. Never overwrite an unrelated repository.
- If auth or permissions are missing, stop and state the exact owner action required.

Before staging, inspect the full directory tree, `git status`, untracked files and secret scan. Stage only the expected documentation files plus `.gitignore` if created. Inspect the complete staged diff.

Initial commit message:

`docs: publish complete AdaptiveVision planning baseline`

Push normally to `origin/main`. Never force-push, reset, rebase shared history or rewrite commits.

## 5. Post-push verification

Verify directly against GitHub:
- repository URL, owner, private visibility and default branch;
- commit SHA and remote branch HEAD;
- all expected documents present;
- document checksums/content match local source;
- no code, datasets, weights, secrets or generated artifacts committed;
- local working tree clean.

## 6. Final report

Provide the exact directory tree, repository URL, visibility, branch, commit SHA, committed file list, checksum verification, secret/data exclusion result, and any blocker/deviation.

**Stop after publication.** Do not start M0 protocol correction, implementation planning changes, environment setup, data processing or code implementation. The project owner and independent reviewer will inspect the published GitHub contents before authorizing the next task.
