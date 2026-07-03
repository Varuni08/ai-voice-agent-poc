# Voice Bot POC — Setup Guide

Flow: Twilio number rings → SIP → LiveKit room → this agent joins → conversation →
`save_customer_details` tool fires → row appended to Google Sheet → agent says thanks → call ends.

## 1. Accounts needed (all have free tiers)
- LiveKit Cloud: https://cloud.livekit.io
- Deepgram: https://console.deepgram.com
- OpenAI (or Groq, OpenAI-compatible): https://platform.openai.com
- ElevenLabs: https://elevenlabs.io
- Google Cloud (for Sheets API + service account): https://console.cloud.google.com
- Twilio: https://console.twilio.com (self-serve, no KYC wait — see step 5)

## 2. Local setup

```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# fill in .env with your keys
```

## 3. Google Sheets setup
1. In Google Cloud Console, enable the **Google Sheets API** for your project.
2. Create a **Service Account**, generate a JSON key, save it as `service_account.json` in this folder.
3. Create a Google Sheet, name it exactly what you put in `GOOGLE_SHEET_NAME` in `.env`.
4. Add a header row: `timestamp | name | email | phone | notes`
5. Click Share on the sheet → paste the service account's email (inside the JSON file,
   looks like `xxxx@xxxx.iam.gserviceaccount.com`) → give it Editor access.

## 4. Test the agent without a phone call first
```bash
python agent.py dev
```
This opens a local test session (LiveKit gives you a playground URL in the terminal output)
where you can talk to the bot from your browser mic before wiring up telephony. Get the
conversation + Sheets-saving working here first — don't debug SIP and agent logic at the same time.

## 5. Connect Twilio to LiveKit (SIP bridge) — for the POC demo

Self-serve, no support tickets, no KYC wait. Do this end to end in under an hour.

1. **Buy a Twilio number**: console.twilio.com → sign up (free trial gives you credit) →
   Phone Numbers → Buy a Number → any number works for a demo, US numbers are cheapest
   and fastest to provision (~$1/month + trial credit covers it).
2. **Get your LiveKit SIP URI**: LiveKit Cloud console → your project → Telephony → SIP trunks
   → copy the `SIP URI` shown at the top (e.g. `sip:13rk81mlwjh.sip.livekit.cloud`).
3. **Point Twilio at LiveKit**: in Twilio console → your number → Voice Configuration →
   set "A call comes in" to **SIP** and enter your LiveKit SIP URI. Alternatively, Twilio's
   "Elastic SIP Trunking" product lets you create a trunk pointed at that same URI — either
   path works, the number-level config is faster for a single-number POC.
4. **Create an inbound trunk in LiveKit** — LiveKit Cloud dashboard: Telephony →
   SIP trunks → "Create new trunk" → Inbound → name it (e.g. `twilio-inbound`) → enter your
   Twilio number in E.164 format (e.g. `+15551234567`).
5. **Create a dispatch rule** — Telephony → Dispatch rules → new rule → associate it with
   the inbound trunk from step 4 → dispatch each caller into their own room with your agent.
6. **Give your agent an `agent_name`** so the dispatch rule can find it, then run it in
   production mode (not `dev` mode):
   ```bash
   python agent.py start
   ```
7. Call your Twilio number. It should ring through to the agent within a couple seconds.

Once the client signs off on the POC, this is the one component to swap back to an Indian
provider for the real production number — that's a config change, not a rebuild, since your
agent code doesn't care which SIP provider feeds it calls.

## 6. Demo day checklist
- [ ] Agent tested and working in local playground (step 4)
- [ ] Google Sheet receiving rows correctly, no errors
- [ ] Twilio-to-LiveKit SIP bridge tested and confirmed
- [ ] End-to-end test call made and row appeared in sheet
- [ ] Agent prompt tested against mumbling / silence / caller giving details out of order
- [ ] Backup plan ready: if live SIP breaks during demo, have a recorded video of a
      successful test call as fallback
