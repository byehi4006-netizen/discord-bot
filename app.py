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

vc_members = {}


def sync_channel_members():
    vc_members.clear()
    for guild in client.guilds:
        for vc in list(guild.voice_channels) + list(guild.stage_channels):
            if vc.id == VOICE_CHANNEL_ID:
                for member in vc.members:
                    if not member.bot:
                        vc_members[member.id] = member.display_name


@client.event
async def on_ready():
    sync_channel_members()


@client.event
async def on_voice_state_update(member, before, after):
    if member.bot:
        return
    if after.channel and after.channel.id == VOICE_CHANNEL_ID:
        vc_members[member.id] = member.display_name
    elif before.channel and before.channel.id == VOICE_CHANNEL_ID:
        vc_members.pop(member.id, None)


@app.route("/")
def home():
    return "OK", 200


@app.route("/call")
def call_status():
    names = list(vc_members.values())
    return jsonify({"count": len(names), "members": names})


def start_discord():
    client.run(BOT_TOKEN)


threading.Thread(target=start_discord, daemon=True).start()
