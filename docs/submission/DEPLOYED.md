# Deployed prototype — live link for the submission form

**Live URL:** <http://3.109.48.21/> — dashboard: <http://3.109.48.21/#/factory>

Deployed 2026-12-08 from commit `16f26a3` (the `build/` shadowing fix below). No credential is
needed: `GATEKEEPER_ALLOW_ANONYMOUS=1` maps anonymous visitors to owner `demo`, the shared store, so
judges land straight in the real evidence.

## What is running

| | |
|---|---|
| Host | EC2 `i-0d3fcd2277566a626`, `m7i-flex.large` (2 vCPU / 8 GB), `ap-south-1a`, Ubuntu 24.04 |
| Why that type | the account is on the AWS **free plan**, which rejects `t3.medium`; `m7i-flex.large` is free-tier-eligible and is in `describe-instance-types --filters Name=free-tier-eligible,Values=true` |
| Disk | 24 GB gp3 |
| Container | `gatekeeper-app` (`gatekeeper dashboard --host 0.0.0.0 --port 8000`), published on host port 80 |
| Sandbox image | `gatekeeper-python-base` |
| Store | `/opt/gatekeeper/data/datasets` bind-mounted at `/data` (`GATEKEEPER_HOME=/data`) |
| Socket | `/var/run/docker.sock` mounted so stage 3 can run sibling sandbox containers |

Secrets live only in `/opt/gatekeeper/runtime.env` on the box (mode 600, outside the repo and outside
the image): `GEMINI_API_KEY`, a freshly generated `GATEKEEPER_ADMIN_KEY`, `LLM_MODEL=gemini-2.5-flash`.

## Verification actually run (not assumed)

| Check | Result |
|---|---|
| `GET /` | `200` |
| `GET /api/tasks` | `200`, **70** bundles — **9 accepted / 61 rejected**, matching `datasets/` |
| `GET /api/tasks/GK-0039` | `200` with no credential |
| `GET /api/tasks/GK-0039/audit` | `decision: accepted`, four gates `passed`, mutation `12/12` (100 %) |
| `GET /api/campaigns` | `200`, 9 campaign reports |
| `GET /api/evaluations/aggregate?protocol=single_shot` | `200`, 4 contributing tasks |
| `GET /api/jobs` | `200` |
| JS/CSS bundles | `200` |
| Path traversal `/api/tasks/GK-0039/logs/../../../../etc/passwd` | `404` (guard holds) |
| Gemini key usable from the app container | `200` from `generativelanguage.googleapis.com/v1beta/models` |
| Rendered UI | `#/factory` shows 9 · 61 · 70 with gate chips and mutation scores; `#/tasks/GK-0039` shows the four gates and 100.0 % / 12-12; `#/campaigns` lists every attempt with its rejection reason |

Screenshots: [deployed-factory.png](../assets/deployed-factory.png),
[deployed-task-detail.png](../assets/deployed-task-detail.png),
[deployed-campaigns.png](../assets/deployed-campaigns.png).

A live generation was deliberately **not** run on the box: the first ingest builds a per-repository
dependency image (3–6 min) and the committed evidence is the prototype's own output.

## Bug found while deploying (fixed in `16f26a3`)

`build/lib/` was committed in `ca86237`. `bdist_wheel` reuses an existing `build/lib` tree, so a
clean clone produced a wheel whose `backend/main.py` was 423 lines instead of 699 — roughly twenty
features behind, including `/api/jobs`. Local dev never noticed because it runs from source; the
container served the stale module and the dashboard's Generate / Audit / Evaluate buttons would have
returned `404` for a judge.

`build/` is now untracked, git-ignored, and excluded from the Docker build context. After rebuilding,
the installed and source copies are both 699 lines and every route above answers.

## Operating it

```bash
# logs / restart / stop
sudo docker logs -f gatekeeper
sudo docker restart gatekeeper
aws ec2 stop-instances --region ap-south-1 --instance-ids i-0d3fcd2277566a626

# redeploy after a push
cd /opt/gatekeeper && sudo git fetch origin main && sudo git reset --hard origin/main \
  && rm -rf build gatekeeper_tasks.egg-info \
  && sudo docker build -t gatekeeper-app . && sudo docker rm -f gatekeeper && sudo docker run -d \
     --name gatekeeper --restart unless-stopped -p 80:8000 --env-file /opt/gatekeeper/runtime.env \
     -v /opt/gatekeeper/data:/data -v /var/run/docker.sock:/var/run/docker.sock gatekeeper-app
```

SSH key: generated in-session, kept out of the repository (`var/deploy/gatekeeper-deploy.pem`,
`var/` is git-ignored). Port 22 is restricted to the operator's IP; port 80 is world-open.

## Honest limitations

- **No TLS.** `http://3.109.48.21/` shows "Not secure". A hostname + certificate was out of scope for
  the deadline; the build is otherwise production-shaped (multi-stage image, non-root sandbox runs).
- **Single box, no autoscaling**, and it mounts the Docker socket: it is a demo host, not a shared
  one. Anything generated there writes to that box's `datasets/`.
- **Public IP is stable only while the instance keeps running**; a stop/start without an Elastic IP
  reassigns it.
- Rotate `GEMINI_API_KEY` after the hackathon; it was passed to the instance through an env file.
- Anonymous access means any visitor can start a generation job. That is intentional for judging, and
  the job registry runs one job at a time.

## Form values

| Field | Value |
|---|---|
| Deploy link | `http://3.109.48.21/#/factory` |
| Landing page | `http://3.109.48.21/` |
| Repository | `https://github.com/devbulchandani/gatekeeper` |
