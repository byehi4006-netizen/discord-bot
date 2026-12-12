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
    if channel and isinstance(channel, discord.VoiceChannel):
        names = [member.display_name for member in channel.members]
        return jsonify({"count": len(names), "members": names})
    return jsonify({"count": 0, "members": []})

def run_bot():
    client.run(BOT_TOKEN)

threading.Thread(target=run_bot, daemon=True).start()