import os
import threading
import discord
from flask import Flask, jsonify

BOT_TOKEN = os.environ["DISCORD_BOT_TOKEN"]
VOICE_CHANNEL_ID = int(os.environ["VOICE_CHANNEL_ID"])

intents = discord.Intents.default()
intents.voice_states = True
intents.members = True

client = discord.Client(intents=intents)
app = Flask(__name__)


@app.route("/")
def home():
    return "OK", 200


@app.route("/call")
def get_call_members():
    channel = client.get_channel(VOICE_CHANNEL_ID)
    if not channel:
        return jsonify({"count": 0, "members": [], "error": "channel_not_found"})

    guild = getattr(channel, "guild", None)
    names = []
    if guild:
        for member_id, state in guild.voice_states.items():
            if state.channel_id == VOICE_CHANNEL_ID:
                member = guild.get_member(member_id)
                names.append(member.display_name if member else str(member_id))

    if not names and hasattr(channel, "members"):
        names = [m.display_name for m in channel.members]

    return jsonify({"count": len(names), "members": names})


@app.route("/debug")
def debug_info():
    ch = client.get_channel(VOICE_CHANNEL_ID)
    guild = getattr(ch, "guild", None)
    vc_states = []
    if guild:
        for uid, st in guild.voice_states.items():
            if st.channel_id == VOICE_CHANNEL_ID:
                vc_states.append(uid)

    return jsonify({
        "ready": client.is_ready(),
        "channel_id": VOICE_CHANNEL_ID,
        "channel_found": ch is not None,
        "type": str(type(ch)),
        "channel_name": getattr(ch, "name", None),
        "channel_members_len": len(getattr(ch, "members", [])),
        "voice_state_user_ids": vc_states
    })


def run_bot():
    client.run(BOT_TOKEN)


threading.Thread(target=run_bot, daemon=True).start()
