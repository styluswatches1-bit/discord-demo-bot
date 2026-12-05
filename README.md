# Discord Demo Bot

A custom Discord bot in Python (discord.py 2) showing the features I build for clients:

| Feature | Commands / behavior |
| --- | --- |
| Welcome + auto role | Greets new members with an embed and gives them a starting role |
| Everyday commands | `/ping`, `/serverinfo`, `/poll`, `/remind` |
| Moderation with logs | `/warn`, `/warnings`, `/clearwarnings`, `/kick`, `/ban`; every action posted to a log channel |
| Support tickets | `/ticketpanel` posts an "Open a ticket" button that makes a private channel with a Close button |

Moderation commands only show for members with the matching Discord permission.

## Run it yourself (about 10 minutes)

1. **Create the bot.** Go to the [Discord Developer Portal](https://discord.com/developers/applications),
   click **New Application**, name it, then open **Bot**:
   - click **Reset Token** and copy the token (keep it secret),
   - turn on **Server Members Intent**.
2. **Invite it.** Copy the **Application ID** from **General Information** and open this link with it:
   `https://discord.com/oauth2/authorize?client_id=YOUR_APPLICATION_ID&permissions=1099780181078&scope=bot+applications.commands`
3. **Download and set up** (Linux, macOS, or a Chromebook with Linux turned on):
   ```bash
   git clone https://github.com/styluswatches1-bit/discord-demo-bot
   cd discord-demo-bot
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env
   ```
4. **Fill in `.env`:** paste the token, and the IDs of your server, welcome channel, starting role, log
   channel and ticket category. To copy IDs, turn on **Developer Mode** in Discord (Settings > Advanced),
   then right-click a server, channel or role and choose **Copy ID**.
5. **Start it:** `python bot.py`. With `GUILD_ID` set, slash commands show up in your server right away.
   Then run `/ticketpanel` in a support channel.

The bot's role must sit **above** the auto role in Server Settings > Roles, or it can't give that role.

## Tests

`python -m unittest discover -s tests` checks the plain-Python parts (time parsing, polls, ticket
names, saved warnings) without connecting to Discord.

## Hosting

The bot runs while `python bot.py` is running. For 24/7, put it on a small server or bot host; the same
steps work there.
