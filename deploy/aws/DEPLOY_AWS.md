# Deploying SocietyDesk on AWS (EC2 + Docker Compose)

> **New to AWS?** Follow [STEP_BY_STEP.md](STEP_BY_STEP.md) instead: a click-by-click beginner guide for frontdesk.atomtechsolution.com.

## What we deploy

```mermaid
flowchart LR
    User((Browser)) -- "HTTPS 443" --> C[Caddy<br/>auto HTTPS]
    subgraph EC2["AWS EC2 (Ubuntu 24.04) — Docker Compose"]
      C -- "/api/*" --> B[backend<br/>FastAPI + agents + embeddings]
      C -- "/*" --> F[frontend<br/>Next.js standalone]
    end
    B --> S[(Supabase<br/>Postgres + pgvector + Auth)]
    B --> G[Groq LLM API]
    User -- "login" --> S
```

**Why this design (for the viva):**
- **One EC2 server running three containers** is the simplest AWS setup that runs everything and is easy to explain. Docker makes the server run exactly the same code as your laptop.
- **Caddy** is the only container open to the internet. It gets a free Let's Encrypt HTTPS certificate automatically and sends `/api/*` to FastAPI and everything else to Next.js.
- The frontend and API share one domain, so the browser has **no CORS issues**.
- **Supabase stays the database.** It is managed Postgres with pgvector, Auth and RLS, so we don't need RDS or Cognito.
- **Your own subdomain** (from Hostinger) points at the server with one DNS "A" record (step 2b). Caddy then gets the HTTPS certificate for it automatically. *No domain? `sslip.io` turns the IP into a hostname instead (`13-201-55-10.sslip.io`).*

---

## Step 0: Before you start
- Supabase migrations `0001`, `0002` and `0003` are already run (see the main README).
- Put the code on GitHub. A **private** repo is fine. From the project folder on your PC:
  ```powershell
  git init
  git add .
  git commit -m "SocietyDesk"
  ```
  Then create an empty repo on github.com and push to it (`git remote add origin ...`, `git push -u origin main`).
  `.gitignore` already keeps every `.env` file out of git. Check with `git status` that no `.env` is listed.

## Step 1: Launch an EC2 instance
AWS Console → **EC2** → **Launch instance**:

| Setting | Value |
|---|---|
| Region (top right) | **Asia Pacific (Mumbai) ap-south-1**, the closest to Karachi |
| Name | `societydesk` |
| AMI | **Ubuntu Server 24.04 LTS** (64-bit x86) |
| Instance type | **t3.small** (2 GB RAM), recommended. *t3.micro (1 GB) works with the swap file, but builds are slow.* |
| Key pair | Create new → `societydesk-key` → .pem → it downloads |
| Network → Security group | Allow **SSH (22) from My IP**, **HTTP (80)** and **HTTPS (443)** from anywhere |
| Storage | **20 GB** gp3 (Docker images + the AI model need ~6 GB) |

Click **Launch instance**.

## Step 2: Give it a fixed IP (Elastic IP)
EC2 → **Elastic IPs** → **Allocate** → select it → **Actions → Associate** → choose the `societydesk` instance.
Note the IP, e.g. `13.201.55.10`. Your subdomain will point to it in the next step.

*Why:* a normal public IP changes when the instance stops. The HTTPS certificate and Supabase settings need a fixed address.

## Step 2b: Point your Hostinger subdomain at the server
Do this **before step 6**: Caddy can only get the HTTPS certificate once the name already points at the server.
The examples use `frontdesk.atomtechsolution.com`. Use your real domain.

1. Log in to **hPanel** (hpanel.hostinger.com) → **Domains** → your domain → **DNS / Nameservers** → **DNS records**.
2. Add a record:

   | Type | Name | Points to | TTL |
   |---|---|---|---|
   | **A** | `frontdesk` | your Elastic IP, e.g. `13.201.55.10` | 300 (or the default) |

   *Name* is only the part before your domain. Hostinger adds `.atomtechsolution.com` itself.
3. If a record with the same name already exists (A, AAAA or CNAME `frontdesk`), delete it so the name points only to AWS.
4. If you see **CAA** records, one must allow `letsencrypt.org`, or the free certificate is refused. With no CAA records at all, it's fine.
5. Wait a few minutes, then check from PowerShell on your PC. It must print your Elastic IP:
   ```powershell
   Resolve-DnsName frontdesk.atomtechsolution.com -Type A
   ```

> Your domain's nameservers must be Hostinger's (the default). If the domain uses Cloudflare or other nameservers, add the A record there instead.
> Your main website (`atomtechsolution.com`) is not affected. Only the `frontdesk.` subdomain goes to AWS.

## Step 3: Connect with SSH (from Windows PowerShell)
```powershell
icacls "$HOME\Downloads\societydesk-key.pem" /inheritance:r /grant:r "$($env:USERNAME):R"
```
```powershell
ssh -i "$HOME\Downloads\societydesk-key.pem" ubuntu@13.201.55.10
```
(The first command makes the key file private; SSH refuses keys other users can read.)

## Step 4: Install Docker on the server
```bash
git clone https://github.com/<you>/<repo>.git societydesk
cd societydesk
bash deploy/aws/setup-ec2.sh
exit        # log out so the docker group applies, then ssh in again
```
For a private repo, GitHub asks for a username and a **personal access token** (not your password).

## Step 5: Add your settings on the server
```bash
cd ~/societydesk/deploy/aws
cp .env.example .env
nano .env          # fill everything (values below)
```
The two address lines must match your subdomain exactly:
```
DOMAIN=frontdesk.atomtechsolution.com
FRONTEND_URL=https://frontdesk.atomtechsolution.com
```
Copy the other values from your local `backend/.env` and `frontend/.env.local`
(`NEXT_PUBLIC_SUPABASE_ANON_KEY` = the publishable key, `SUPABASE_SERVICE_ROLE_KEY` = the secret key).
Save with Ctrl+O, Enter, Ctrl+X. This file lives **only on the server**.

## Step 6: Build and start
```bash
docker compose up -d --build      # first build ~5–10 min (downloads the AI model)
docker compose ps                 # all three should be "running"
docker compose logs -f caddy      # wait for "certificate obtained successfully", then Ctrl+C
```

## Step 7: Tell Supabase the new address
Supabase → **Authentication → URL Configuration** → **Site URL** = `https://frontdesk.atomtechsolution.com`.
Also add it under **Redirect URLs**.

## Step 8: Load demo data and check it
```bash
docker compose exec backend python -m scripts.seed
```
Open in your browser:
- `https://frontdesk.atomtechsolution.com`: landing page. Log in as `gulshan.admin@example.com` / `Demo@12345`.
- `https://frontdesk.atomtechsolution.com/api/health/db` → `{"status":"ok","database":"connected"}`
- `https://frontdesk.atomtechsolution.com/api/docs`: interactive API docs

Put the link in the README's **Live app** row.

## Changing the address later
Add the new DNS A record first. Then update `DOMAIN=` and `FRONTEND_URL=` in `.env`, run `docker compose up -d`, and update the Supabase Site URL.

## Updating after code changes
Push from your PC, then on the server:
```bash
bash ~/societydesk/deploy/aws/update.sh
```

## Useful commands
```bash
docker compose logs -f backend     # see API errors / agent runs
docker stats                       # memory per container
docker compose restart backend
docker compose down                # stop everything (data is safe in Supabase)
```

## Troubleshooting
| Problem | Fix |
|---|---|
| Browser says "not secure" / Caddy logs a certificate error | Ports 80 and 443 must be open in the security group. `Resolve-DnsName` must return the Elastic IP (step 2b), and `DOMAIN` in `.env` must be exactly the subdomain. Then `docker compose restart caddy`. |
| Login works but pages say "Cannot reach the backend" | `NEXT_PUBLIC_*` values are baked in at build time. Fix `.env`, then run `docker compose up -d --build frontend`. |
| Backend restarts / "Killed" in logs | Out of memory. Use t3.small, and check the swap file with `free -h`. |
| Chat says the AI service is busy | Groq free-tier rate limit. Wait a minute. |
| SSH "UNPROTECTED PRIVATE KEY FILE" | Run the `icacls` command from step 3. |

## Cost and clean-up
- **t3.small** costs roughly **US$15–17/month** if it runs 24/7. The **Elastic IP / public IPv4** adds about **US$3.6/month**. EBS 20 GB costs about **US$2/month**. Check current prices in the AWS Pricing Calculator for your region.
- New AWS accounts get free-tier credits that usually cover a student project. Set a **Billing → Budgets** alert (e.g. US$5) so nothing surprises you.
- After grading: **terminate the instance** and **release the Elastic IP**. A stopped instance still pays for storage and the IP.
