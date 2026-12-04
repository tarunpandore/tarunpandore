# Hi, I'm Tarun Pandore 👋

**B.Tech CSE '26 · Delhi NCR · Open to relocate**  
Aspiring **Junior DevOps, Cloud Support, and Systems Engineer**. Building Linux, networking, Docker, CI/CD, observability, and Terraform projects in public with reproducible labs and automated checks.

[Portfolio](https://tarunpandore.runs-on.dev) · [LinkedIn](https://linkedin.com/in/tarunpandore) · [Email](mailto:tarunpandore8@gmail.com)

<p align="center">
  <img src="https://raw.githubusercontent.com/tarunpandore/tarunpandore/output/samurai-banner.svg" alt="Animated pixel-art samurai resting on a hill beside a cherry tree while blossom petals drift on the wind" width="100%" />
</p>

<p align="center"><sub><i>"Ship quietly. Automate everything. Let the logs speak."</i></sub></p>

---

## Featured Systems & Infrastructure Work

- **[shortlink-k8s](https://github.com/tarunpandore/shortlink-k8s)** ([Live Demo](https://shortlink-k8s.onrender.com)) — Python (`FastAPI`) + `Redis` URL shortener deployed on a 3-node `kind` Kubernetes cluster (`Deployment`, `ClusterIP`, `Ingress`, `ConfigMap`, `Secret`, `1Gi` `PVC`, `HPA`, `/ready` & `/health` probes), with verified `ImagePullBackOff` diagnosis, `kubectl rollout undo` rollback, `kubeconform` + Trivy CI, and Render deployment.
- **[backend-ledger](https://github.com/tarunpandore/backend-ledger)** — Double-entry transaction API (Node.js, Express, MongoDB). Verified **12/12** integration tests (ACID rollback, idempotency keys, `/health` probe) against `MongoMemoryReplSet`, packaged in a **65.9 MB** non-root Alpine Docker image with a `mongo:7` replica set Compose stack and GitHub Actions CI + Trivy scan pushing to GHCR.
- **[ledger-observability](https://github.com/tarunpandore/ledger-observability)** — Reverse-proxy and monitoring stack around `backend-ledger` using Nginx (TLS, rate limiting: 13×200 / 12×429), Prometheus, Blackbox Exporter, Alertmanager (detecting simulated 502 outages in ~14s), Grafana dashboards, and blameless post-mortems.
- **[ledger-infra-terraform](https://github.com/tarunpandore/ledger-infra-terraform)** — Modular two-tier AWS VPC, ALB-to-app security groups, least-privilege IAM instance profile, private EC2 host, and S3 artifacts bucket (**17 resources** applied in **21.74s** / destroyed in **17.53s** on LocalStack), with verified out-of-band drift detection and GitHub Actions LocalStack CI.
- **[c-http-server](https://github.com/tarunpandore/c-http-server)** — Concurrent HTTP/1.1 server written from scratch in C (`pthreads`, POSIX/Winsock sockets, `realpath()` path-traversal protection, `SIGTERM` shutdown), packaged in a **12.2 MB** multi-stage Alpine Docker image and verified with **7/7** automated `curl` smoke checks in CI.
- **[linux-server-admin-lab](https://github.com/tarunpandore/linux-server-admin-lab)** — Ubuntu administration lab (`deploy` least-privilege user, key-only SSH, `ufw`, `systemd` auto-restart, `logrotate`, `cron` backups) with **3 documented failure diagnostics** and automated `ubuntu:24.04` + ShellCheck verification.
- **[bash-automation-toolkit](https://github.com/tarunpandore/bash-automation-toolkit)** — Idempotent Bash scripts for host bootstrapping, HTTP health checks, `--dry-run` log retention, and S3/LocalStack backups, validated with ShellCheck and integration tests in CI.
- **[localstack-static-site-infra](https://github.com/tarunpandore/localstack-static-site-infra)** — Static site S3 deployment pipeline (`s3 sync`, `Cache-Control` rules, bucket policy, DNS/TLS diagnostics) emulated locally on **LocalStack** at zero cloud spend.
- **[gmail-to-sheets](https://github.com/tarunpandore/gmail-to-sheets)** — Containerized Python automation logging unread Gmail messages to Google Sheets via OAuth 2.0 (`cron`/`systemd` ready), verified with `pytest` and `ruff` in CI.

---

## Building Next (Zero-Cost LocalStack & Docker Roadmap)

- **Automation & Ops:** Python `boto3` AWS hygiene tools (`pytest` CI), automated DB backup/restore verification, and incident runbooks/post-mortems

---

## Proven Skills

- **Systems & Networking:** Linux (Ubuntu), `systemd`, `ufw`, `logrotate`, SSH hardening, TCP/IP, HTTP/1.1, Nginx (TLS, rate limiting), DNS/TLS diagnostics (`dig`, `curl`, `openssl`), C (POSIX sockets, `pthreads`)
- **Containers, Orchestration & IaC:** Docker, Docker Compose, Kubernetes (`kind`, `Deployment`, `Ingress`, `HPA`, `PVC`, `kubectl`), Terraform (modules, drift detection), Git, GitHub Actions, Trivy, GHCR
- **Observability:** Prometheus, Blackbox Exporter, Grafana, Alertmanager, blameless post-mortems
- **Scripting & Backend:** Bash (ShellCheck), Python (`FastAPI`, `pytest`, `ruff`), Node.js, Express, Redis, MongoDB (Replica Set)
- **Cloud & Emulation:** LocalStack (EC2, IAM, S3, STS), AWS fundamentals (EC2, VPC, IAM, S3)

---

## Contribution Snake

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/tarunpandore/tarunpandore/output/github-contribution-grid-snake-dark.svg" />
    <img alt="Contribution graph snake animation" src="https://raw.githubusercontent.com/tarunpandore/tarunpandore/output/github-contribution-grid-snake.svg" width="100%" />
  </picture>
</p>
