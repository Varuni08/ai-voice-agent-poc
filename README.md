# AI Voice Agent: Automated Lead Capture over a Phone Call

A voice AI agent that answers real inbound phone calls, holds a natural spoken
conversation, extracts caller details via LLM function-calling, and saves them
to Google Sheets in real time, no human agent involved.

Built as a proof-of-concept for a client (Boston-based) evaluating AI-driven
lead capture over voice, under a tight turnaround.

## What it does

1. A caller dials a live phone number.
2. The call is bridged over SIP into a [LiveKit Agents](https://docs.livekit.io/agents/)
   real-time voice pipeline.
3. The agent greets the caller and asks for their name and a contact method
   (email or phone).
4. Once it has enough information, it calls a `save_customer_details` tool,
   the LLM decides *when* to call this and extracts the arguments directly
   from the conversation, with no manual parsing.
5. The tool writes a row to a connected Google Sheet via a service account.
6. The agent confirms, thanks the caller by name, and ends the call.

## Architecture

```
Caller  →  Twilio (PSTN + SIP)  →  LiveKit Cloud (SIP trunk + dispatch rule)
        →  LiveKit Agent worker (this repo)
             ├─ STT:  Deepgram (nova-2)
             ├─ LLM:  Groq (Llama 3.1 8B, function-calling)
             ├─ TTS:  ElevenLabs
             └─ Tool:  save_customer_details → Google Sheets API
```

The telephony layer (Twilio ↔ LiveKit SIP) is a swappable component, the
agent logic doesn't know or care which provider originates the call, so this
can be pointed at any SIP-capable telephony provider (e.g. an Indian provider
like Exotel for a production deployment) without touching `agent.py`.

## Stack

| Layer | Tool | Why |
|---|---|---|
| Telephony | Twilio | Self-serve SIP trunking, fast to provision |
| Orchestration | LiveKit Agents | Real-time audio pipeline + SIP dispatch, open-source |
| STT | Deepgram (nova-2) | Low-latency, strong on Indian-accented English |
| LLM | Groq (Llama 3.1 8B) | Free tier, fast enough for real-time voice, reliable function-calling |
| TTS | ElevenLabs | Natural-sounding voice output |
| Storage | Google Sheets API | Zero-infra persistence for a POC; swappable for a CRM/SQL DB later |

## Project structure

```
agent.py          # LiveKit agent: conversation logic + save_customer_details tool
sheets.py          # Google Sheets writer (service account auth)
requirements.txt   # Python dependencies
.env.example       # Required environment variables (copy to .env, fill in, never commit)
```

## Setup

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # fill in your own API keys
```

You'll also need a Google Cloud service account JSON key (see inline comments
in `sheets.py`) saved as `service_account.json` in the project root, this
file is gitignored and must never be committed.

### Telephony (Twilio + LiveKit SIP)

1. Buy a Twilio number, point its Voice Configuration at a TwiML Bin that
   dials your LiveKit SIP URI:
   ```xml
   <?xml version="1.0" encoding="UTF-8"?>
   <Response>
     <Dial><Sip>sip:your-project.sip.livekit.cloud</Sip></Dial>
   </Response>
   ```
2. In LiveKit Cloud → Telephony → SIP trunks, create an inbound trunk with
   that Twilio number.
3. Create a dispatch rule linking the trunk to this agent's `agent_name`.

### Run

```bash
python agent.py dev     # local testing via LiveKit playground
python agent.py start   # production; registers as a live worker, ready for real calls
```

## Notes

- Built end-to-end (accounts, telephony bridge, agent logic, Sheets integration)
  in under 48 hours as a client-facing demo.
- Twilio trial accounts do **not** support SIP trunking, an upgraded
  (pay-as-you-go) account is required for the telephony bridge to work at all.
- The LLM prompt is intentionally scoped tight (name + one contact method,
  then wrap up) to keep phone conversations short and demo-reliable.