# SocietyDesk — 3–5 minute demo script

Before recording: run the seed (`python -m scripts.seed`), start backend + frontend, and open two browser
windows (one normal, one private) so you can be logged in as two users at once.

| Time | Screen | What to do | What to say |
|---|---|---|---|
| 0:00 | Landing page | Scroll the hero + 4 features | "Building committees in Karachi lose complaints, unpaid dues and past decisions. SocietyDesk gives every building an AI agent." |
| 0:20 | Sign up → Onboarding | Sign up with a new email → **Join with code** `GH-4821`, flat `A-203` → lands on dashboard | "Residents join with a code. The backend assigns the role, not the browser." *(Log out after.)* |
| 0:45 | Chat as **sara.b304@example.com** | Type: *Mere kitchen ka tap 2 din se leak ho raha hai, flat B-304* | Point at the step chips: **Routed to complaint agent → Checked bylaws → Logged complaint #… → Found 2 plumber(s)**. "It replied in Roman Urdu, cited **[Bylaws 2023, page 3]** saying inside-flat plumbing is the resident's cost, and shared the approved plumbers." Expand **Sources**. |
| 1:30 | Chat as Sara | *Is my maintenance paid till December?* | "Only her own flat. October paid, November and December pending." Then try *Show me dues of flat A-101* → refused. "Role checks are inside the tools, so the LLM can't bypass them." |
| 2:00 | Chat as **gulshan.admin@example.com** | *Who hasn't paid November dues? Send them reminders and tell me the total pending.* | Steps: **dues summary → drafted N reminders**. "It drafted reminders but **did not send** them. Here's the approval card." Click **Approve & Send** → WhatsApp buttons appear. |
| 2:45 | Chat as admin | *What did the committee decide about water tanker charges in the August meeting?* | "Answer from the minutes with citation **[Minutes 12 Aug 2026, page 1]**: Rs 1,200 per flat per month, Sep–Dec." Then: *What is the swimming pool timing?* → "I couldn't find this in your building's documents." |
| 3:20 | Chat as admin | *Show all urgent complaints open for more than 3 days and remind the assigned technicians.* | "Multi-step: overdue search → drafted technician reminders → approval." |
| 3:45 | Log in as **clifton.admin@example.com** | Ask: *What did the committee decide about water tanker charges in the August meeting?* Open Complaints + Dues pages | "Different building: it only sees Clifton's rules (each flat arranges its own tankers) and none of Gulshan's data. RLS + building filters keep the data isolated." |
| 4:15 | Dashboard (Gulshan admin) | Show stats + **Recent assistant activity** | "Every agent run is logged with its tool calls. Thanks!" |

Backup if Groq rate-limits during recording: wait 30–60 s. The app shows a friendly "AI service is busy" message instead of crashing.
