# Release Checklist — My School Education OS

Use this checklist for every production release. Copy into the release PR description or a tracking issue and check off items as they are completed.

---

## Pre-Release

- [ ] Version bump applied in `package.json` (root and all workspaces) per [VERSIONING.md](./VERSIONING.md)
- [ ] `CHANGELOG.md` updated — move items from `[Unreleased]` to the new version section
- [ ] All CI checks green on the release branch (`main` or `release/*`)
- [ ] Security scan passed — `npm audit`, container image scan, and SAST show no critical/high findings
- [ ] Environment variables validated — `scripts/validate-env.py` passes against `.env.example`
- [ ] Database migrations reviewed and tested against a staging snapshot
- [ ] API compatibility verified — no unannounced breaking changes in public endpoints

## Build

- [ ] Backend Docker image built and tagged (`myschool/backend:<version>`)
- [ ] Web Docker image built and tagged (`myschool/web:<version>`)
- [ ] Mobile build submitted via EAS (`eas build --platform all --profile production`)
- [ ] Shared packages published to the internal registry (if applicable)
- [ ] All image tags pushed to the container registry

## Deploy

- [ ] Staging deployment completed and verified
- [ ] Smoke tests passed on staging (authentication, core CRUD, file upload, real-time events)
- [ ] Database migration applied to production
- [ ] Production deployment completed (rolling update, zero-downtime)
- [ ] DNS and CDN configuration verified (SSL certificates valid, cache rules applied)
- [ ] Health-check endpoints returning `200 OK` on all services
- [ ] MinIO / object-storage connectivity confirmed

## Post-Release

- [ ] Git tag created: `v<version>` (e.g., `v1.0.0`)
- [ ] GitHub Release published with changelog excerpt and binary/image links
- [ ] Stakeholders notified (engineering, product, QA, support)
- [ ] Monitoring dashboards reviewed — no anomalous error rates or latency spikes
- [ ] Rollback plan documented and communicated to on-call
