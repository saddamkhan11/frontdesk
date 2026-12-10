# Put SocietyDesk online, step by step (no AWS experience needed)

**Result:** your app runs at **https://frontdesk.atomtechsolution.com**
**Time:** about 1 hour. Most of it is waiting.
**You need:** a debit/credit card (AWS asks for one), your phone, and your Hostinger login.

Simple picture of what we build:
```
Phone / laptop  ──https──▶  frontdesk.atomtechsolution.com  (Hostinger DNS says: "go to this AWS IP")
                                     │
                              AWS server (EC2)
                              ├─ Caddy    → gives HTTPS (the padlock) for free
                              ├─ Frontend → the website (Next.js)
                              └─ Backend  → the API + AI agents (FastAPI)
                                     │
                           Supabase (database + login) and Groq (AI) stay as they are
```
Your database is already set up and filled with demo data. You do **not** need to run SQL or seed again.

---

## Part 1: Create an AWS account (10 min)
1. Open **https://aws.amazon.com** → **Create an AWS Account**.
2. Enter your email and an account name (e.g. `saddam-aws`), then verify the email code.
3. Choose a strong password.
4. Contact info: choose **Personal**. Fill in your address and phone.
5. Card: AWS charges and refunds about US$1 to check the card.
6. Phone verification: you get an SMS or call with a code.
7. Support plan: choose **Basic support – Free**.
8. Sign in at **https://console.aws.amazon.com** as **Root user** with that email.

> New accounts get free credits. The small server below is normally covered by them.
> Follow Part 8 (budget alert) so you are never surprised by a bill.

## Part 2: Choose the region (1 min)
At the **top right** of the console there is a region name (e.g. "N. Virginia"). Click it and choose
**Asia Pacific (Mumbai) ap-south-1**. It's the closest to Karachi, so the app feels faster.
Always check it still says **Mumbai** when you come back.

## Part 3: Create the server (10 min)
1. In the top search bar type **EC2** and open it.
2. Click the orange **Launch instance** button.
3. Fill in the form from top to bottom:

| Field | What to choose |
|---|---|
| **Name** | `frontdesk` |
| **Application and OS Images** | Click **Ubuntu** → make sure it says **Ubuntu Server 24.04 LTS**, architecture **64-bit (x86)** |
| **Instance type** | `t3.small` (2 GB memory) |
| **Key pair (login)** | Click **Create new key pair** → name `frontdesk-key` → type RSA, format `.pem` → **Create**. A file downloads; keep it safe (backup login). |
| **Network settings** | Click **Edit** if needed. Tick **Allow SSH traffic from** → choose **Anywhere**. Tick **Allow HTTPS traffic from the internet** and **Allow HTTP traffic from the internet**. |
| **Configure storage** | Change `8` to **`20`** GiB (gp3) |

4. Click **Launch instance** (right side) → then **View all instances**.
5. Wait until **Instance state = Running** and **Status check = 2/2 checks passed** (2–3 min; press the refresh ↻ button).

*Why "SSH from Anywhere"?* So you can open the server's terminal from the AWS website in Part 5.
Logging in still needs AWS's own key, so the server isn't open to everyone.

## Part 4: Give the server a fixed address + connect your subdomain (10 min)

### 4a. Elastic IP (a permanent IP address)
1. Left menu of EC2 → **Network & Security → Elastic IPs** → **Allocate Elastic IP address** → **Allocate**.
2. Select the new IP (tick box) → **Actions → Associate Elastic IP address**.
3. **Instance:** choose `frontdesk` → **Associate**.
4. **Write the IP down**, e.g. `13.201.55.10`. We call it **YOUR-IP** below.

### 4b. Hostinger DNS (point frontdesk.atomtechsolution.com to YOUR-IP)
1. Log in to **https://hpanel.hostinger.com** → **Domains** → `atomtechsolution.com` → **DNS / Nameservers**.
2. Look in the list of records. If there is already a record with the name **`frontdesk`** (type A, AAAA or CNAME), **delete it**.
   It may exist if you created the subdomain in Hostinger hosting.
3. Add a new record:
   - **Type:** `A`
   - **Name:** `frontdesk` (only this word; Hostinger adds `.atomtechsolution.com`)
   - **Points to:** YOUR-IP
   - **TTL:** leave the default
   - Click **Add Record**.
4. Check from your PC (PowerShell), after 5–10 minutes. It must show YOUR-IP:
   ```powershell
   Resolve-DnsName frontdesk.atomtechsolution.com -Type A
   ```
   Your main website `atomtechsolution.com` keeps working. Only `frontdesk.` goes to AWS.

## Part 5: Open the server's terminal in your browser (2 min)
1. EC2 → **Instances** → tick `frontdesk` → click **Connect** (top).
2. Tab **EC2 Instance Connect** → username `ubuntu` → **Connect**.
3. A black terminal opens in a new browser tab. You type (or paste) commands here.
   - **Paste:** right-click → Paste, or **Ctrl+Shift+V**.
   - Run each command block below one by one and wait for it to finish (the `$` prompt comes back).

## Part 6: Install and start the app (20–30 min, mostly waiting)

**6.1 Download your code.** Paste:
```bash
git clone https://github.com/saddamkhan11/frontdesk.git societydesk
```
- **Public repo:** it just downloads.
- **Private repo:** it asks for a *Username* (`saddamkhan11`) and a *Password*. For the password, paste a **GitHub token**, not your GitHub password:
  GitHub → your photo → **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**.
  Set Repository access: **Only select repositories → frontdesk**, Permissions: **Contents → Read-only**, then **Generate** and copy it.
  (While you paste a password the screen shows nothing. That is normal.)

**6.2 Install Docker** (the program that runs the app; ~3 min). Paste:
```bash
bash ~/societydesk/deploy/aws/setup-ec2.sh
```
When it says **Done**, close the terminal tab. Then connect again (Part 5) so the new permissions apply.

**6.3 Enter your settings and start.** Paste:
```bash
bash ~/societydesk/deploy/aws/configure.sh
```
It asks five questions:

| Question | What to do |
|---|---|
| Your subdomain [frontdesk.atomtechsolution.com] | Press **Enter** |
| Supabase Project URL [https://qdkf…supabase.co] | Press **Enter** |
| Supabase PUBLISHABLE key | Paste it (Supabase → Project Settings → **API Keys** → Publishable key) → Enter |
| Supabase SECRET key | Paste it (same page → **Secret keys**). **Create a new one** first and delete the old one, because the old one was shared in chat. Then also update your PC's `backend/.env` with the new key. |
| Groq API key | Paste it (https://console.groq.com/keys; the same one from your PC's `backend/.env` is fine) → Enter |

Pasted keys stay **hidden**. That is on purpose.
The script then checks that your subdomain points to this server and builds the app. The first build takes **10–15 minutes**.
If it says *"The domain does not point to this server yet"*, finish Part 4b, wait 10 minutes and run the same command again.

## Part 7: Final settings and test (5 min)
1. **Supabase** → **Authentication → URL Configuration**:
   - **Site URL:** `https://frontdesk.atomtechsolution.com` → Save
   - **Redirect URLs → Add URL:** `https://frontdesk.atomtechsolution.com/**` → Save
2. Open these on your **phone** and laptop:
   - https://frontdesk.atomtechsolution.com → log in as `gulshan.admin@example.com` / `Demo@12345`
   - https://frontdesk.atomtechsolution.com/api/health/db → should show `"database":"connected"`

🎉 It's live.

## Part 8: Avoid surprise bills (3 min, do it!)
Search bar → **Billing and Cost Management** → **Budgets** → **Create budget** → **Use a template** →
**Monthly cost budget** → amount **5** (USD) → your email → **Create budget**.
AWS emails you if spending goes over $5.

**After your project is graded:**
1. EC2 → Instances → `frontdesk` → **Instance state → Terminate**.
2. **Elastic IPs** → select it → **Actions → Release**.
3. Delete the `frontdesk` A record in Hostinger.

Just "stopping" the server still costs money for the IP and disk.

---

## Later: put a code change online
On your PC:
```powershell
git add -A; git commit -m "what I changed"; git push
```
Then in the server terminal (Part 5):
```bash
bash ~/societydesk/deploy/aws/update.sh
```

## If something goes wrong
Run these in the server terminal (first `cd ~/societydesk/deploy/aws`):

| Problem | Command / fix |
|---|---|
| Site doesn't open / "not secure" | `docker compose logs caddy \| tail -20`. Usually the DNS (Part 4b) is not ready yet. Wait, then `docker compose restart caddy`. |
| "Cannot reach the backend" | `docker compose logs backend \| tail -30` |
| Wrong key typed | Run `bash ~/societydesk/deploy/aws/configure.sh` again (it rebuilds). |
| Is everything running? | `docker compose ps` (all should be "Up") |
| AI says "busy" | Groq free-tier limit. Wait a minute. |
| Server feels stuck during the first build | Normal for 10–15 min. Check with `docker compose ps` in a new terminal tab. |
