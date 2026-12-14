# ADR-021: Single-model PR review with claude-code-action on Bedrock

## Status

Accepted 2026-12-10. Supersedes ADR-020 in full and the review-pipeline decisions
of ADR-011, ADR-013, ADR-014, ADR-015 and ADR-016 for this repository: the
Codex/Kiro/Claude roster, per-model jobs, path-ownership coverage, the chair, and
CI delivery of the `AGENTS.md` digest. ADR-016's ownership of the custom
`actions-runner-claude` image remains in force while other repositories' runner
scale sets still consume that image.

## Context

The specialist panel needed a custom runner image with three CLIs, a Kiro API key,
per-CLI readiness checks, role routing, artifact aggregation and a chair job. Each
component was a separate failure point: on PR #152 all four panel jobs succeeded
and Chair Synthesis still failed, so the PR merged without a usable verdict.

Other repositories now run `anthropics/claude-code-action` on the stock runner
image with the Bedrock-only `bedrock-review-runner` identity (PRs #149 and #152).
The user chose to apply that design to this repository too, and to supersede ADR-020
with a new decision rather than amend it.

## Decision

`.github/workflows/pr-review.yml` runs one review job and one gate job on the
`aws-demo-platform-bedrock-review` scale set:

- Trigger `pull_request_target` (plus `workflow_dispatch` with a PR number for
  re-runs). Only same-repository PRs into the default branch are reviewed.
- The review job checks out the trusted base commit and fetches the PR diff through
  the API as data. PR-head code is never checked out or executed.
- `anthropics/claude-code-action`, pinned by commit SHA, calls Bedrock
  `global.anthropic.claude-opus-5-5` in `ap-northeast-2`. Claude may use only
  Read, Grep and Glob. It returns a structured `PASSED`/`BLOCKED` status and body.
- The runner pod's Pod Identity role can only invoke Anthropic models on Bedrock.
  The job holds `contents: read` and `pull-requests: read`.
- A separate gate job, the only job with `pull-requests: write`, upserts one PR
  comment for the reviewed head SHA. It fails unless the status is `PASSED`.
  An action failure, empty output or a body containing credential-shaped text
  renders `UNAVAILABLE`, and the body is not published. A filtered diff above
  8,000 lines, a non-ignored file whose patch GitHub omitted, or the 3,000-file
  listing cap renders `INCOMPLETE`, because part of the change was not reviewed.
- Repository Actions policy 28464 allows `pull_request_target` for this workflow
  path. GitHub blocks that event on public repositories by default.

Claude reads root `CLAUDE.md`, the module guides and decision documents from the
base checkout. `AGENTS.md` stays the generated digest for local Kiro/Codex steering;
CI no longer validates or embeds it.

## Consequences

- There is one model family, so cross-vendor independence and per-path role coverage
  are gone. AI review remains supplemental to deterministic checks and runtime evidence.
- A PR whose filtered diff exceeds 8,000 lines cannot pass automatically. Split it,
  or merge with an explicit human review.
- No Kiro key, Codex configuration or custom image is needed for this repository's
  review. The `aws-demo-platform-claude-arm` scale set, the image workflows and the
  `/demo-platform/actions/AI-key` ExternalSecret still serve other repositories.
  Retire them only after their consumers migrate.
- `tests/pr-review/` is deleted with the workflow it tested. `scripts/pr-review/` and
  `pr-review-roles-tests.yml` become unused; a follow-up PR deletes them, kept separate
  so this PR's diff stays within the review cap.
