"""
POC Voice Agent: picks up a call, has a short conversation, collects
name/email/phone, saves to Google Sheets, says thanks, and ends the call.

Run locally to test in the LiveKit playground:
    python agent.py dev

Run in production (called by LiveKit when a SIP call comes in from Twilio):
    python agent.py start
"""

import logging
from dotenv import load_dotenv

from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    WorkerOptions,
    cli,
    function_tool,
    RunContext,
)
from livekit.plugins import deepgram, openai, elevenlabs

from sheets import save_customer_details as sheets_save

load_dotenv()
logger = logging.getLogger("voicebot-poc")


class LeadCollectorAgent(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions=(
                "You are a friendly voice assistant answering an inbound phone call. "
                "Your ONLY job is to: 1) greet the caller warmly, 2) ask for their name, "
                "3) ask for their email address (or phone number if they don't want to give email), "
                "4) once you have at least a name and one contact method, call the "
                "save_customer_details tool to save it, "
                "5) thank them by name and let them know someone will get back to them, "
                "6) then end the call. "
                "Keep responses short — this is a phone call, not a chat. One question at a time. "
                "Do not ask for anything beyond name and one contact detail unless the caller "
                "offers more. Do not make up information — only save what the caller actually said."
            )
        )

    @function_tool()
    async def save_customer_details(
        self,
        context: RunContext,
        caller_name: str,
        email_address: str = "",
        phone_number: str = "",
    ) -> str:
        """Call this once you have the caller's name and at least one way to reach them
        (email or phone). Saves the details to the backend so the team can follow up.

        Args:
            caller_name: The caller's full name as they said it.
            email_address: The caller's email, if given.
            phone_number: The caller's phone number, if given (and different from caller ID).
        """
        result = sheets_save(
            name=caller_name,
            email=email_address,
            phone=phone_number,
        )
        if result.get("success"):
            logger.info(f"Saved lead: {caller_name}")
            return "Saved successfully. You can now thank the caller and wrap up the call."
        else:
            logger.error(f"Failed to save lead: {result.get('error')}")
            return (
                "Saving failed on the backend. Apologize briefly to the caller, "
                "tell them their details are noted and the team will confirm shortly, "
                "and continue wrapping up the call normally."
            )


async def entrypoint(ctx: JobContext):
    await ctx.connect()

    session = AgentSession(
        stt=deepgram.STT(model="nova-2", language="en-IN"),
        llm=openai.LLM.with_groq(model="llama-3.1-8b-instant"),
        tts=elevenlabs.TTS(),
    )

    await session.start(agent=LeadCollectorAgent(), room=ctx.room)

    # Kick off the conversation — the agent greets first since it's an inbound call.
    await session.generate_reply(
        instructions="Greet the caller, tell them you're the AI assistant, and ask for their name."
    )


if __name__ == "__main__":
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            agent_name="voicebot-poc",  # must match the agent name in your LiveKit dispatch rule
        )
    )