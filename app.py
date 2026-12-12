import os
import threading
import discord
import requests
from flask import Flask, jsonify

BOT_TOKEN = os.environ["DISCORD_BOT_TOKEN"]
VOICE_CHANNEL_ID = int(os.environ["VOICE_CHANNEL_ID"])

intents = discord.Intents.default()
intents.voice_states = True
intents.members = True
intents.guilds = True

client = discord.Client(intents=intents)
app = Flask(__name__)

active_vc_members = {}


@client.event
async def on_ready():
    for guild in client.guilds:
        for member_id, state in guild.voice_states.items():
            if state.channel_id == VOICE_CHANNEL_ID:
                member = guild.get_member(member_id)
                active_vc_members[member_id] = (
                    member.display_name if member else str(member_id)
                )


@client.event
async def on_voice_state_update(member, before, after):
    if after.channel and after.channel.id == VOICE_CHANNEL_ID:
        active_vc_members[member.id] = member.display_name
    elif before.channel and before.channel.id == VOICE_CHANNEL_ID:
        active_vc_members.pop(member.id, None)


def fetch_channel_via_api():
    url = f"https://discord.com/api/v10/channels/{VOICE_CHANNEL_ID}"
    headers = {"Authorization": f"Bot {BOT_TOKEN}"}
    resp = requests.get(url, headers=headers, timeout=5)
    if resp.status_code == 200:
        return resp.json()
    return {"error": resp.status_code, "detail": resp.text[:200]}


@app.route("/")
def home():
    return "OK", 200


@app.route("/call")
def get_call_members():
    names = list(active_vc_members.values())

    channel = client.get_channel(VOICE_CHANNEL_ID)
    if not names and channel and hasattr(channel, "members"):
        names = [m.display_name for m in channel.members]

    return jsonify({"count": len(names), "members": names})


@app.route("/debug")
def debug_info():
    ch = client.get_channel(VOICE_CHANNEL_ID)
    api_data = fetch_channel_via_api()
    return jsonify({
        "bot_ready": client.is_ready(),
        "guild_count": len(client.guilds),
        "channel_id": VOICE_CHANNEL_ID,
        "cached_channel_found": ch is not None,
        "cached_channel_name": getattr(ch, "name", None),
        "tracked_members": active_vc_members,
        "discord_api_check": api_data,
    })


def run_bot():
    client.run(BOT_TOKEN)


threading.Thread(target=run_bot, daemon=True).start()
