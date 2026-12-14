# PR review contract

[.github/workflows/pr-review.yml](../.github/workflows/pr-review.yml) implements
[ADR-021](decisions/ADR-021-claude-code-action-review.md): one
`anthropics/claude-code-action` review on Bedrock (`global.anthropic.claude-opus-5-5`)
followed by a gate job. ADR-021 supersedes ADR-020's specialist panel.

## Inputs and trust

- Same-repository PRs into `main` run the workflow from the base branch
  (`pull_request_target`). `workflow_dispatch` with `pr_number` re-runs a review.
- The job checks out the PR's base SHA. `.claude-pr-diff.txt` holds the complete
  changed-file list and the filtered unified diff, fetched through the GitHub API.
  Lockfiles, binaries and root-level build output are filtered out of the diff, matched
  on exact header paths; renames and ambiguous headers stay in.
- Only base files instruct the reviewer: root and module `CLAUDE.md`, ADRs and guides.
  PR-head text, including changed documentation, is untrusted diff data.
- Claude has Read, Grep and Glob only. The runner identity can only invoke Anthropic
  models on Bedrock. The review job's GitHub token is read-only.

## Verdicts

The gate job upserts one comment marked `<!-- ai-code-review -->` for the reviewed
head SHA and fails the `AI Code Review` check unless the status is `PASSED`.

| Status | Meaning |
| --- | --- |
| `PASSED` | No CRITICAL or MAJOR finding |
| `BLOCKED` | At least one CRITICAL or MAJOR finding |
| `INCOMPLETE` | Part of the change was not reviewed: the filtered diff exceeded 8,000 lines, GitHub omitted a non-ignored file's patch, or the 3,000-file listing cap was reached |
| `UNAVAILABLE` | Action error, max turns or schema-mismatched output (a tooling failure, not a code judgment), or a review body withheld because it contained credential-shaped text |

If the head moves during a review, the gate does not post the stale comment.

## Review evidence

Report introduced defects with a changed path, concrete failure condition,
impact and supporting evidence. Missing unchanged hunks do not prove a guard is
absent. The local checkout is base code, not head code. Live deployment status
requires separate observations. Accepted non-production trade-offs remain valid
unless a change worsens them.

Use [ADR applicability](decisions/README.md), current module guides and scoped
runbooks. Historical designs and superseded decisions do not create new
requirements. Developer documentation, comments and reviews are English;
localized dashboard strings and their assertions may remain Korean.

Before merge, check the current-head verdict and inline comments, relevant tests,
actual branch rules and the intended integration path. A green job alone is
insufficient. Follow [review and release](runbooks/review-and-release.md).

## Operations

- Runner: the `aws-demo-platform-bedrock-review` scale set in
  `argocd-apps/system/appset-helm-runner-bedrock-review.yaml` runs the stock
  `actions-runner` image with the `bedrock-review-runner` Pod Identity.
- `UNAVAILABLE`: read the run log for the Bedrock or action error, then re-run the
  workflow. A withheld body points to possible prompt injection: inspect the diff first. Do not edit the workflow simply to turn the check green.
- `INCOMPLETE`: split the PR, or merge only after an explicit human review.
- A workflow change takes effect for later PRs only after it merges, because
  `pull_request_target` evaluates the base branch.
