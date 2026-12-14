# DECOMMISSIONED 2026-12-15 — see [DEPLOYED.md](DEPLOYED.md)

> **Status: was live, now torn down.** The hackathon ended and the project was not selected;
> all AWS resources were released (instance terminated, Elastic IP released, security group and
> key pair deleted). The URL below is dead.

> Historical pointer — the prototype was live at <https://gatekeeper.16-4-153-142.sslip.io/#/factory> (TLS, reviewer login on the sign-in screen); what was run,
> what was verified and the bug the deploy exposed are recorded in
> [DEPLOYED.md](DEPLOYED.md). This file is kept as the recipe that produced it.

# Next session — deploy the prototype and submit the deploy link

**Deadline: today, 8 December 2026** (the mail says 3–4 hours, and the Google Form must be
submitted with a working link). Read this file first; it is self-contained.

Repository: `/Users/devbulchandani/gatekeeper` · public `github.com/devbulchandani/gatekeeper`

---

## 1. Where things stand

| | |
|---|---|
| Status | **Shortlisted** in Innodata AI Hackathon 2026 (Top Performing Teams). Next step: share a **deployed prototype link** via `https://forms.gle/jzTdUWn6bPRBaW7h9` |
| Repo HEAD | `5f78070` (deck + video + form text committed, CI green) |
| Store | `datasets/`: **9 certified / 61 rejected / 70 bundles**, 5 Harbor packages, campaigns, evaluations |
| Deck | `docs/submission/gatekeeper-deck.pdf` (2.88 MB, 11 pages) and `.pptx` |
| Video | 3:31 MP4 on release `v0.3.0-hackathon` |
| Form text | `docs/submission/FORM.md` (brief 1019/1024, stack 752/1024) |

Everything is pushed. The only missing deliverable is the public URL.

## 2. Why the previous session stopped

AWS CLI is installed but **only one profile still authenticates**, and it is scoped to Bedrock:

```bash
aws sts get-caller-identity --profile saathi-bedrock-runtime   # works → user SaathiBedrockRuntimeUser
# default, buildspace, buildspace-new, devgraph, cloud-experiment, sunrise-new → "session has expired"
```

That user is denied `ec2:*`, `lightsail:*`, `ecr:*` (verified). **First action next session: ask the
user to refresh credentials**, then confirm:

```bash
aws login                                  # CLI v2 SSO, refreshes the default profile
# or: aws sso login --profile <profile>    # whichever profile holds the credits
aws sts get-caller-identity                # must return the account with credits
```

Do not start until `get-caller-identity` succeeds against a profile that can call `ec2:RunInstances`.

## 3. Hosting verdict (the user asked: Cloudflare free?)

**No — Cloudflare cannot host this prototype.** Checked against how the product works, not guessed:

| Option | Why it fails |
|---|---|
| Cloudflare Workers | JS/WASM isolates: no Python process, no filesystem, no Docker daemon |
| Cloudflare Pages | static assets only; the dashboard is a React app that needs the FastAPI API |
| Cloudflare Containers | beta, needs the Workers **Paid** plan, one container per request, and **no Docker socket** inside |
| Fly.io / Render / Railway / Koyeb / HF Spaces | no Docker-in-Docker, same blocker |

The reason is structural: stage 3 of the pipeline executes repository code in **sibling** containers
(`docker run` against a mounted daemon socket) with `--network none`, non-root, read-only root. Only
a VM that owns a Docker daemon can do that. The repo already ships a multi-stage `Dockerfile` and a
`docker-compose.yml` written for exactly this.

**Decision: AWS EC2, `t3.medium`, `ap-south-1` (Mumbai), ~$0.045/h — cents for the evaluation
window, well inside the remaining credits.** `t3.small` is acceptable if `t3.medium` is unavailable
(the image build is the memory-hungry step; 2 GB is tight but works).

## 4. Recipe (run in this order)

```bash
export AWS_PROFILE=<profile-with-credits> AWS_REGION=ap-south-1
AMI=$(aws ssm get-parameter --name /aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id \
      --query Parameter.Value --output text)

aws ec2 create-key-pair --key-name gatekeeper-deploy --query KeyMaterial --output text > ~/.ssh/gatekeeper-deploy.pem
chmod 600 ~/.ssh/gatekeeper-deploy.pem

SG=$(aws ec2 create-security-group --group-name gatekeeper-web \
     --description "Gatekeeper demo" --query GroupId --output text)
aws ec2 authorize-security-group-ingress --group-id $SG --protocol tcp --port 80 --cidr 0.0.0.0/0
aws ec2 authorize-security-group-ingress --group-id $SG --protocol tcp --port 22 --cidr "$(curl -s https://checkip.amazonaws.com)/32"

ID=$(aws ec2 run-instances --image-id $AMI --instance-type t3.medium --key-name gatekeeper-deploy \
     --security-group-ids $SG \
     --block-device-mappings '[{"DeviceName":"/dev/sda1","Ebs":{"VolumeSize":24,"VolumeType":"gp3"}}]' \
     --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=gatekeeper-demo}]' \
     --query 'Instances[0].InstanceId' --output text)
aws ec2 wait instance-running --instance-ids $ID
IP=$(aws ec2 describe-instances --instance-ids $ID \
     --query 'Reservations[0].Instances[0].PublicIpAddress' --output text); echo $IP
```

On the box (`ssh -i ~/.ssh/gatekeeper-deploy.pem ubuntu@$IP`):

```bash
sudo apt-get update && sudo apt-get install -y docker.io git
sudo systemctl enable --now docker

git clone https://github.com/devbulchandani/gatekeeper /opt/gatekeeper
cd /opt/gatekeeper
# the base image the sandbox uses for baseline runs
sudo docker build -f sandbox/Dockerfile.base -t gatekeeper-python-base .
# the app (frontend build + pip install): 5–8 min
sudo docker build -t gatekeeper-app .

# .dockerignore excludes datasets, so the evidence must come from a bind mount
sudo mkdir -p /opt/gatekeeper/data && sudo cp -r /opt/gatekeeper/datasets /opt/gatekeeper/data/datasets

sudo docker run -d --name gatekeeper --restart unless-stopped -p 80:8000 \
  -e GATEKEEPER_HOME=/data \
  -e GATEKEEPER_ALLOW_ANONYMOUS=1 \
  -e GATEKEEPER_ADMIN_KEY='<generate with: openssl rand -hex 24>' \
  -e GEMINI_API_KEY='<copy from the Mac .env, never paste it into a transcript>' \
  -e LLM_MODEL=gemini-2.5-flash \
  -v /opt/gatekeeper/data:/data \
  -v /var/run/docker.sock:/var/run/docker.sock \
  gatekeeper-app

sudo docker logs -f gatekeeper     # expect: "Gatekeeper dashboard: http://0.0.0.0:8000"
```

Four details that break the deployment if ignored:

1. **Bind mount, not a named volume.** Sibling containers mount paths from the host daemon, so
   `/data` must be a real host directory (`-v /opt/gatekeeper/data:/data`). With a Docker volume the
   sandbox stage cannot see the files.
2. **`GATEKEEPER_HOME=/data` + seeded `data/datasets`.** `.dockerignore` excludes `datasets`, so a
   container without the seed shows an empty store.
3. **`GATEKEEPER_ALLOW_ANONYMOUS=1`** — anonymous requests map to owner `demo` (the shared store), so
   judges browse the real 9/61/70 evidence with no signup. Without it every page asks for a key.
4. **`.env` is not in the image**; pass secrets as `-e` only. Do not write them into the repo, the
   deck, or this file.

## 5. Verify before submitting the form

```bash
curl -s -o /dev/null -w "landing %{http_code}\n" http://$IP/
curl -s http://$IP/api/tasks | python3 -c 'import json,sys; d=json.load(sys.stdin); t=d.get("tasks",d); print("tasks:", len(t))'
curl -s http://$IP/api/tasks/GK-0039 | head -c 200; echo
```

Expected: `200`, `tasks: 70`, and GK-0039 returned without any credential. Then open in the browser
(`agent-browser`) and check by eye, because the form link is what evaluators click:

- `http://<IP>/#/factory` → landing, then **9 certified · 61 rejected · 70 bundles**, rows with gate
  chips and mutation scores.
- `http://<IP>/#/tasks/GK-0039` → four gates, **100.0 % / 12/12**.
- `http://<IP>/#/campaigns` → 40 attempts, 6 certified.
- One screenshot for the record (`docs/assets/deployed-factory.png`).

Do **not** run a live generation to "check it works" unless there is time to spare: the first
ingest builds a per-repo image (3–6 min) and consumes the instance. The committed evidence is the
prototype's output; the buttons are wired to the same pipeline.

## 6. The Google Form (submit as soon as §5 passes)

| Field | Value |
|---|---|
| Name | Dev Bulchandani |
| Team Name | Gatekeeper |
| Phone Number | +91 86299 92791 |
| Email | devbulchandani876@gmail.com |
| GitHub Public Repository Link | `https://github.com/devbulchandani/gatekeeper` |
| Demo Video | `https://github.com/devbulchandani/gatekeeper/releases/download/v0.3.0-hackathon/gatekeeper-demo.mp4` |
| **Deploy Link** | `http://<IP>/#/factory` (the dashboard; `http://<IP>/` is the landing page) |

Submit first, then keep improving. If the deploy link turns out to be wrong after submission, the
form can normally be re-submitted with the same email — check before the deadline, not after.

## 7. Fallbacks, in order

1. **Lightsail instead of EC2** (same recipe, simpler console): Ubuntu 24.04, $7/mo plan, open port
   80 in Networking, then run the same box commands. Use this if `ec2:RunInstances` is denied.
2. **`cloudflared` tunnel from the Mac** — `brew install cloudflared`, then
   `cloudflared tunnel --url http://127.0.0.1:8000` with the local dashboard running. Real and
   instant, but the Mac must stay awake and the quick-tunnel URL changes if the process restarts;
   label it honestly if it is used.
3. **Read-only page is not a fallback**: the React app has no static data path, it needs the API.

## 8. Non-negotiables

- Mounting the Docker socket gives the container control of the daemon: it is a demo box, not a
  shared host. Keep port 22 restricted to the operator IP; do not add an admin key to the repo.
- Rotate the Gemini key after the hackathon if it was passed to the instance.
- No TLS on `http://<IP>`; judges will see "Not secure". Acceptable for the form; mention it in the
  submission mail if a note field exists.
- Stop the instance (`aws ec2 stop-instances --instance-ids $ID`) once the deadline has passed;
  the evidence survives in git.
