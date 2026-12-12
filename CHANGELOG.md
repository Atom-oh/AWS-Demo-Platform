# Changelog

All notable changes to this project will be documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Register `aws-fsi-demo` with an external-management mode that exposes metadata
  and its demo URL while blocking platform lifecycle and scale operations.
- Restored Grafana through the existing private VPC Origin/internal ALB, with explicit cross-repository ownership and a staged Secrets Manager/ESO administrator credential rollout (PRs #99–101, ADR-018).
- Added a documentation map and review/release runbook separating code review, plans, producer readiness and public runtime verification.

### Changed
- Replaced the Codex/Kiro/Claude specialist review panel with a single `anthropics/claude-code-action` review on Bedrock Opus 5.5, run on the stock runner image with the Bedrock-only `bedrock-review-runner` identity (ADR-021 supersedes ADR-020). The panel scripts are deleted in a follow-up PR.
- Made the project table the default with attention/name/account ordering, optional cards, selected bulk on/off and fixed confirmation scope (PR #107).
- Added a queue with up to four concurrent client attempts, per-project lifecycle/scale locks and batch results with failed-item retry. Results and locks survive dashboard refresh and drawer/view changes while the page remains mounted; they are not restored after a browser reload.
- Refined responsive search/facets, accessible detail/scale controls, request-order protection and qualified HPA restoration guidance in PR #103; PR #107 extends that interface with multi-project operations.
- Aligned root/module context, onboarding and architecture with implemented dashboard features and deployment boundaries; regenerated `AGENTS.md` from canonical `CLAUDE.md` with a fresh source marker.
- Retired the bilingual documentation convention: repository docs/comments are English, while dashboard UI copy and operator conversation may remain Korean.
- Consolidated reviewer context around owning guides and source links, retaining dated ADR rationale and distinguishing proposals from implemented behavior.

### Fixed
- Corrected auth documentation: the access-token `username` claim maps to the plugin's internal `cognito:username` field before the admin allowlist check.
- Qualified lifecycle replay, partial-off outcomes, detached readiness polling and HPA persistence limits. A failed first scale needs inspection before the next off/scale can preserve already-pinned bounds.
- Corrected frontend documentation for manually mirrored 1–20 limits, resource exclusion text, missing local simulated history and Vitest's absence from frontend CI.
- PR-review panel (ADR-016 amendment 2026-09-13): dropped the ignored `--trust-tools=`
  and v3-only `--mode default` from the Kiro invocation and the runner Dockerfile gate;
  validate the `inline-review` profile content, run a `NO_TOOLS` canary preflight per
  Kiro job, discard responses when kiro-cli falls back to the default agent (both force
  FAIL), and stop retrying on monthly quota exhaustion (`MONTHLY_REQUEST_COUNT`) while
  naming the cause in the review comment without forcing FAIL. New runbook
  `docs/runbooks/pr-review-panel.md`.

## [0.1.1] - 2026-05-26

### Added
- Register Atlantis, ArgoCD (self-managed), External Secrets Operator, and ClusterSecretStore as system Applications under `argocd-apps/system/`
- Stage 1 retrospective update covering all post-v0.1.0 work (permission verification, live cluster cleanup, upstream manifest dedup, system Applications registration)
- `Replace=true` sync option on tenant Applications to bypass structured-merge diff on legacy resources

### Fixed
- Bypass SharedResourceWarning(105) on workload sync when ServerSideApply alone was insufficient

## [0.1.0] - 2026-05-26

### Added
- Repository skeleton, `.gitignore`, README, design spec, and Stage 1 implementation plan
- Terraform modules migrated from `multi-region-architecture` (compute/eks, alb, observability)
- `infra/eks-mgmt` cross-repo Terraform with shared `multi-region-mall-terraform-state` backend
- `infra/atlantis-bootstrap`: `AtlantisIRSARole` + scoped IAM policy + 4 Secrets Manager slots for GitHub App credentials
- Atlantis on hub via Kustomize (`k8s/system/atlantis`), with `--write-git-creds` flag and ExternalSecret `v1`
- External Secrets Operator 2.5.0 bootstrap (helm + IRSA + `ClusterSecretStore aws-secrets-manager`)
- `infra/alb-internal`: Internal ALB `demo-platform-internal` with SG ingress for CF VPC Origin source SG + `10.0.0.0/8`
- `infra/cloudfront`: CloudFront distribution + VPC Origin (https-only) using existing `*.atomai.click` wildcard ACM cert
- `infra/route53-private-zone`: split-horizon private hosted zone for `atomai.click`
- ArgoCD v3.4.2 via Helm chart `argo/argo-cd` 9.5.15 with cluster-wide HPA-2 `ignoreDifferences` baked into `argocd-cm`
- App-of-Apps roots: `master-system-root` and `master-tenants-root` (in `argocd-apps/bootstrap/`)
- Tenant Applications for `multi-region-mall` ap-northeast-2 spokes (`workloads-apne2-az-{a,c}`)
- `accounts.yaml` and `projects/multi-region-mall.yaml` initial entries
- `docs/onboarding/friend-account-setup.md` for adding new AWS accounts

### Changed
- CF Origin DomainName set to `atlantis.atomai.click` (matches wildcard cert) instead of raw ALB AWS DNS to avoid SNI mismatch on https-only
- Helm install adoption: existing cluster-scoped resources adopted via Helm ownership labels/annotations

### Fixed
- TF 1.9.8 compatibility: substituted `use_lockfile = true` (TF 1.10+) with `dynamodb_table = "multi-region-mall-terraform-locks"`
- Hub node taint tolerations added to ESO, Atlantis, and ArgoCD Helm values
- CF VPC Origin connectivity to ALB: required explicit `security_groups = [cf_vpc_origin_sg_id]` ingress rule on the ALB SG

[Unreleased]: https://github.com/Atom-oh/AWS-Demo-Platform/compare/v0.1.1...HEAD
[0.1.1]: https://github.com/Atom-oh/AWS-Demo-Platform/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/Atom-oh/AWS-Demo-Platform/releases/tag/v0.1.0
