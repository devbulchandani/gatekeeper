# DEPLOYED — **DECOMMISSIONED 2026-12-15**

> The hackathon ended and the prototype was not selected, so every AWS resource was released.
> `https://gatekeeper.16-4-153-142.sslip.io` no longer resolves to anything and the public demo
> is offline. Nothing is billing. Teardown log:
>
> - `i-0d3fcd2277566a626` (instance + 24 GB root volume) — terminated
> - `eipalloc-00f4a2ebe9c48871b` (`16.4.153.142`) — released
> - `sg-0d1ecb7b4422a677f` (`gatekeeper-web`) — deleted
> - `gatekeeper-deploy` key pair — deleted; local `var/deploy/gatekeeper-deploy.pem` removed
> - verified after: only the unrelated `buildspace-app` instance (`i-079366ee9e7c7532d`) remains;
>   no gatekeeper volumes, snapshots, security groups or Elastic IPs
>
> The rest of this file is the record of what ran while it was live. To bring it back, re-run the
> recipe in [DEPLOY_HANDOFF.md](DEPLOY_HANDOFF.md) and re-create the reviewer account; the cert,
> nginx config and container lived only on the now-destroyed box.

# Deployed prototype — live link for the submission form

**Live URL:** <https://gatekeeper.16-4-153-142.sslip.io/> — dashboard:
<https://gatekeeper.16-4-153-142.sslip.io/#/factory> — docs:
<https://gatekeeper.16-4-153-142.sslip.io/#/docs>

Deployed 2026-12-08 from commit `32641d3`. HTTPS with a real Let's Encrypt certificate; HTTP
redirects to it. No credential is needed: `GATEKEEPER_ALLOW_ANONYMOUS=1` maps anonymous visitors to
owner `demo`, the shared store, so judges land straight in the real evidence.

**Reviewer account (published on purpose, documented on the sign-in screen and the docs page):**

```text
email     reviewer@gatekeeper.demo
password  Gatekeeper-Review-2026
```

It is an ordinary tenancy — owner `reviewer`, no operator rights, no access to the admin key — whose
namespace was seeded with a copy of the demo bundles at deploy time, so it shows the same
9 accepted / 61 rejected / 70 bundles. Delete it when the review window closes with
`gatekeeper account delete --email reviewer@gatekeeper.demo`.

## What is running

| | |
|---|---|
| Host | EC2 `i-0d3fcd2277566a626`, `m7i-flex.large` (2 vCPU / 8 GB), `ap-south-1a`, Ubuntu 24.04 |
| Address | Elastic IP `16.4.153.142` (`eipalloc-00f4a2ebe9c48871b`) so the link survives a reboot |
| Name + TLS | `gatekeeper.16-4-153-142.sslip.io` (a sslip.io name derived from the EIP, so no domain purchase) with a Let's Encrypt certificate from certbot; renews on its own systemd timer |
| Why that type | the account is on the AWS **free plan**, which rejects `t3.medium`; `m7i-flex.large` is free-tier-eligible and is in `describe-instance-types --filters Name=free-tier-eligible,Values=true` |
| Disk | 24 GB gp3 |
| Proxy | nginx terminates TLS on 443, redirects 80 → 443, proxies to `127.0.0.1:8000` |
| Container | `gatekeeper-app` (`gatekeeper dashboard --host 0.0.0.0 --port 8000`), published on `127.0.0.1:8000` only |
| Sandbox image | `gatekeeper-python-base` |
| Store | `/opt/gatekeeper/data/datasets` bind-mounted at `/data` (`GATEKEEPER_HOME=/data`) |
| Socket | `/var/run/docker.sock` mounted so stage 3 can run sibling sandbox containers |

Secrets live only in `/opt/gatekeeper/runtime.env` on the box (mode 600, outside the repo and outside
the image): `GEMINI_API_KEY`, a freshly generated `GATEKEEPER_ADMIN_KEY`, `LLM_MODEL=gemini-2.5-flash`,
`GATEKEEPER_COOKIE_SECURE=1` (the session cookie is only sent over HTTPS).

Reviewer namespace seeding, reproduced exactly:

```bash
sudo docker exec gatekeeper gatekeeper account create \
  --email reviewer@gatekeeper.demo --password 'Gatekeeper-Review-2026' --name 'Hackathon reviewer'
D=/opt/gatekeeper/data/datasets
sudo mkdir -p $D/users/reviewer
for d in accepted rejected evaluations campaigns; do sudo cp -r $D/$d $D/users/reviewer/; done
```

The copy is a snapshot: bundles added to the demo store later do not appear in the reviewer
namespace until the same copy is re-run.

## Verification actually run (not assumed)

| Check | Result |
|---|---|
| `http://…/` | `301` → HTTPS |
| `GET https://…/` | `200` |
| Certificate | `CN=gatekeeper.16-4-153-142.sslip.io`, issuer Let's Encrypt, valid to 2027-03-08 |
| `POST /api/auth/login` (reviewer) | `200`, `Set-Cookie: …; HttpOnly; SameSite=lax; Secure` |
| Reviewer `/api/tasks` | `200`, 70 — 9 accepted / 61 rejected, same as the shared store |
| Reviewer `#/factory` in a headless browser | signed-in shell shows “Hackathon reviewer”, 9 · 61 · 70 |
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

# TLS / proxy
sudo nginx -t && sudo systemctl reload nginx
sudo certbot certificates            # renews itself via the certbot systemd timer

# redeploy after a push
cd /opt/gatekeeper && sudo git fetch origin main && sudo git reset --hard origin/main \
  && rm -rf build gatekeeper_tasks.egg-info \
  && sudo docker build -t gatekeeper-app . && sudo docker rm -f gatekeeper && sudo docker run -d \
     --name gatekeeper --restart unless-stopped -p 127.0.0.1:8000:8000 \
     --env-file /opt/gatekeeper/runtime.env \
     -v /opt/gatekeeper/data:/data -v /var/run/docker.sock:/var/run/docker.sock gatekeeper-app
```

SSH key: generated in-session, kept out of the repository (`var/deploy/gatekeeper-deploy.pem`,
`var/` is git-ignored). Port 22 is restricted to the operator's IPs; 80 and 443 are world-open
(80 only to redirect and answer ACME).

## Site fixes made for this pass

- `frontend/src/demo.ts` holds the demo URL and reviewer credentials in one place; the sign-in screen
  shows them with a “Fill these in” button, and the docs page repeats them with a tour.
- The docs page grew a live-demo section, a “Reading evidence” walkthrough with GK-0039's real
  numbers, worked API examples for all three auth modes, a job/error-code table, Gate 2/3/4 detail
  and a “How this runs” section.
- In-page anchors (docs table of contents, landing nav) used `href="#section"`, which the hash router
  parsed as a route and bounced the reader to the landing page; they now scroll with
  `scrollIntoView` (`frontend/src/scroll.ts`).
- A stale marketing claim attributed a contradiction rejection to `GK-0014`; that bundle actually
  failed Gate 1 on its reference solution. The card and docs now cite `GK-0019`, whose stored audit
  really does fail the tier-interface leak check.

## Honest limitations

- **The hostname embeds the IP** (`gatekeeper.16-4-153-142.sslip.io`), because sslip.io derives DNS
  from the address. The Elastic IP keeps that name valid across reboots, but moving to another
  address would change the name (and need a new certificate).
- **Single box, no autoscaling**, and it mounts the Docker socket: it is a demo host, not a shared
  one. Anything generated there writes to that box's `datasets/`.
- **The reviewer namespace is a snapshot** taken at deploy time, not a live view of the demo store.
- Rotate `GEMINI_API_KEY` after the hackathon; it was passed to the instance through an env file.
- Anonymous access means any visitor can start a generation job. That is intentional for judging, and
  the job registry runs one job at a time.

## Form values

| Field | Value |
|---|---|
| Deploy link | `https://gatekeeper.16-4-153-142.sslip.io/#/factory` |
| Landing page | `https://gatekeeper.16-4-153-142.sslip.io/` |
| Reviewer access | `reviewer@gatekeeper.demo` / `Gatekeeper-Review-2026` (also shown on the sign-in screen) |
| Repository | `https://github.com/devbulchandani/gatekeeper` |
