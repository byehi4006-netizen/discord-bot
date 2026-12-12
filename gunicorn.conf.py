import os


def post_fork(server, worker):
    if os.environ.get("RUN_MAIN") != "1":
        os.environ["RUN_MAIN"] = "1"
        from app import start_discord

        start_discord()
