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
    print(f"[SYNC] Looking for VOICE_CHANNEL_ID={VOICE_CHANNEL_ID} across {len(client.guilds)} guild(s)", flush=True)
    print(f"[SYNC] Initial vc_members={vc_members}", flush=True)


@client.event
async def on_ready():
    print(f"[READY] Logged in as {client.user}", flush=True)
    sync_channel_members()


@client.event
async def on_voice_state_update(member, before, after):
    before_id = before.channel.id if before.channel else None
    after_id = after.channel.id if after.channel else None
    print(
        f"[VOICE] member={member.display_name} ({member.id}) bot={member.bot} before={before_id} after={after_id}",
        flush=True,
    )
    if member.bot:
        return

    with state_lock:
        if after_id == VOICE_CHANNEL_ID:
            vc_members[member.id] = member.display_name
        elif before_id == VOICE_CHANNEL_ID and after_id != VOICE_CHANNEL_ID:
            vc_members.pop(member.id, None)
        snapshot = dict(vc_members)

    print(f"[VOICE] Updated vc_members={snapshot}", flush=True)


@app.route("/")
def home():
    return "OK", 200


@app.route("/call")
def call_status():
    with state_lock:
        names = list(vc_members.values())
        raw_len = len(vc_members)

    if not names and client.is_ready():
        live = read_live_channel_members()
        if live:
            with state_lock:
                vc_members.clear()
                vc_members.update(live)
                names = list(vc_members.values())

    payload = {"count": len(names), "members": names}
    print(f"[CALL] raw_vc_members_len={raw_len} Returning {payload}", flush=True)
    return jsonify(payload)


def start_discord():
    client.run(BOT_TOKEN)


threading.Thread(target=start_discord, daemon=True).start()
