import os
import threading
import discord
from flask import Flask, jsonify

BOT_TOKEN = os.environ["DISCORD_BOT_TOKEN"]
VOICE_CHANNEL_ID = int(os.environ["VOICE_CHANNEL_ID"])

intents = discord.Intents.default()
intents.guilds = True
intents.members = True
intents.voice_states = True

client = discord.Client(intents=intents)
app = Flask(__name__)

state_lock = threading.Lock()
vc_members = {}
_bot_started = False


def read_live_channel_members():
    found = {}
    for guild in client.guilds:
        for vc in list(guild.voice_channels) + list(guild.stage_channels):
            if vc.id == VOICE_CHANNEL_ID:
                for member in vc.members:
                    if not member.bot:
                        found[member.id] = member.display_name
    return found


def sync_channel_members():
    live = read_live_channel_members()
    with state_lock:
        vc_members.clear()
        vc_members.update(live)
        snap = dict(vc_members)
    print(
        f"[SYNC] pid={os.getpid()} ch={VOICE_CHANNEL_ID} guilds={len(client.guilds)} vc_members={snap}",
        flush=True,
    )


@client.event
async def on_ready():
    print(f"[READY] pid={os.getpid()} Logged in as {client.user}", flush=True)
    sync_channel_members()


@client.event
async def on_voice_state_update(member, before, after):
    before_id = before.channel.id if before.channel else None
    after_id = after.channel.id if after.channel else None
    print(
        f"[VOICE] pid={os.getpid()} member={member.display_name} ({member.id}) bot={member.bot} before={before_id} after={after_id}",
        flush=True,
    )
    if member.bot:
        return

    with state_lock:
        if after_id == VOICE_CHANNEL_ID:
            vc_members[member.id] = member.display_name
        elif before_id == VOICE_CHANNEL_ID and after_id != VOICE_CHANNEL_ID:
            vc_members.pop(member.id, None)
        snap = dict(vc_members)

    print(f"[VOICE] pid={os.getpid()} Updated vc_members={snap}", flush=True)


@app.route("/")
def home():
    return "OK", 200


@app.route("/call")
def call_status():
    with state_lock:
        raw_len = len(vc_members)
        names = list(vc_members.values())

    if not names and client.is_ready():
        live = read_live_channel_members()
        if live:
            with state_lock:
                vc_members.clear()
                vc_members.update(live)
                names = list(vc_members.values())

    payload = {"count": len(names), "members": names}
    print(f"[CALL] pid={os.getpid()} raw_vc_members_len={raw_len} Returning {payload}", flush=True)
    return jsonify(payload)


def _run_bot_loop():
    client.run(BOT_TOKEN)


def start_discord():
    global _bot_started
    if _bot_started:
        return
    _bot_started = True
    threading.Thread(target=_run_bot_loop, daemon=True).start()
