"""Demo Discord bot: welcome messages + auto role, slash commands, moderation with logs, and tickets.

Run:  python bot.py   (settings come from a .env file; see .env.example and README.md)
"""
import asyncio
import datetime as dt
import os

import discord
from discord import app_commands
from discord.ext import commands

from helpers import (NUMBER_EMOJIS, WarnStore, env_id, load_env, parse_duration, poll_options,
                     ticket_channel_name)

load_env()
TOKEN = os.environ.get("DISCORD_TOKEN", "").strip()
GUILD_ID = env_id("GUILD_ID")                 # your server: slash commands appear there instantly
WELCOME_CHANNEL_ID = env_id("WELCOME_CHANNEL_ID")
AUTO_ROLE_ID = env_id("AUTO_ROLE_ID")
LOG_CHANNEL_ID = env_id("LOG_CHANNEL_ID")
TICKET_CATEGORY_ID = env_id("TICKET_CATEGORY_ID")
BRAND = discord.Color.blurple()

intents = discord.Intents.default()
intents.members = True                         # needed for welcome messages (turn on "Server Members Intent")
warns = WarnStore()


class DemoBot(commands.Bot):
    async def setup_hook(self):
        self.add_view(TicketPanel())           # buttons keep working after a restart
        self.add_view(CloseTicket())
        if GUILD_ID:
            guild = discord.Object(id=GUILD_ID)
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
        else:
            await self.tree.sync()             # global commands can take up to an hour to appear


bot = DemoBot(command_prefix="!", intents=intents)


async def log(guild, text):
    """Posts a line to the log channel, if one is set."""
    channel = guild.get_channel(LOG_CHANNEL_ID) if LOG_CHANNEL_ID else None
    if channel:
        embed = discord.Embed(description=text, color=discord.Color.orange(),
                              timestamp=dt.datetime.now(dt.timezone.utc))
        await channel.send(embed=embed)


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} in {len(bot.guilds)} server(s)")


# ---------------------------------------------------------------- welcome + auto role

@bot.event
async def on_member_join(member):
    if AUTO_ROLE_ID:
        role = member.guild.get_role(AUTO_ROLE_ID)
        if role:
            try:
                await member.add_roles(role, reason="Auto role for new members")
            except discord.Forbidden:
                await log(member.guild, f"Could not give {role.mention} to {member.mention}: "
                                        f"move the bot's role above it.")
    channel = member.guild.get_channel(WELCOME_CHANNEL_ID) if WELCOME_CHANNEL_ID else None
    if channel:
        embed = discord.Embed(title=f"Welcome to {member.guild.name}!",
                              description=f"Hey {member.mention}, glad you're here. "
                                          f"You're member #{member.guild.member_count}.",
                              color=BRAND)
        embed.set_thumbnail(url=member.display_avatar.url)
        await channel.send(embed=embed)


# ---------------------------------------------------------------- everyday slash commands

@bot.tree.command(name="ping", description="Check that the bot is online")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message(f"Pong! {round(bot.latency * 1000)} ms")


@bot.tree.command(name="serverinfo", description="Show info about this server")
async def serverinfo(interaction: discord.Interaction):
    g = interaction.guild
    embed = discord.Embed(title=g.name, color=BRAND)
    embed.add_field(name="Members", value=str(g.member_count))
    embed.add_field(name="Channels", value=str(len(g.channels)))
    embed.add_field(name="Created", value=discord.utils.format_dt(g.created_at, "D"))
    if g.icon:
        embed.set_thumbnail(url=g.icon.url)
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="poll", description="Start a poll with 2 to 4 options")
@app_commands.describe(question="What are you asking?", options="Options separated by commas, e.g. Pizza, Tacos, Burgers")
async def poll(interaction: discord.Interaction, question: str, options: str):
    choices = poll_options(options)
    if not choices:
        await interaction.response.send_message("Give 2 to 4 options separated by commas.", ephemeral=True)
        return
    lines = "\n".join(f"{NUMBER_EMOJIS[i]}  {c}" for i, c in enumerate(choices))
    embed = discord.Embed(title=f"\N{BAR CHART} {question}", description=lines, color=BRAND)
    embed.set_footer(text=f"Poll by {interaction.user.display_name}")
    await interaction.response.send_message(embed=embed)
    message = await interaction.original_response()
    for i in range(len(choices)):
        await message.add_reaction(NUMBER_EMOJIS[i])


@bot.tree.command(name="remind", description="Get a reminder in this channel (up to 24 hours)")
@app_commands.describe(when="How long from now, e.g. 10m, 2h or 1h30m", what="What to remind you about")
async def remind(interaction: discord.Interaction, when: str, what: str):
    seconds = parse_duration(when)
    if not seconds:
        await interaction.response.send_message("Use a time like 10m, 2h or 1h30m (24h max).", ephemeral=True)
        return
    at = discord.utils.utcnow() + dt.timedelta(seconds=seconds)
    await interaction.response.send_message(f"\N{ALARM CLOCK} Got it. I'll remind you {discord.utils.format_dt(at, 'R')}.",
                                            ephemeral=True)
    channel, user = interaction.channel, interaction.user
    await asyncio.sleep(seconds)
    await channel.send(f"\N{ALARM CLOCK} {user.mention}, reminder: {what}")


# ---------------------------------------------------------------- moderation (logged)

@bot.tree.command(name="warn", description="Warn a member")
@app_commands.default_permissions(moderate_members=True)
@app_commands.describe(member="Who to warn", reason="Why")
async def warn(interaction: discord.Interaction, member: discord.Member, reason: str):
    count = warns.add(interaction.guild.id, member.id, reason, interaction.user.id)
    await interaction.response.send_message(f"\N{WARNING SIGN} {member.mention} was warned: {reason} "
                                            f"(warning #{count})")
    await log(interaction.guild, f"{interaction.user.mention} warned {member.mention}: {reason} (#{count})")


@bot.tree.command(name="warnings", description="List a member's warnings")
@app_commands.default_permissions(moderate_members=True)
async def warnings(interaction: discord.Interaction, member: discord.Member):
    items = warns.list(interaction.guild.id, member.id)
    if not items:
        await interaction.response.send_message(f"{member.display_name} has no warnings.", ephemeral=True)
        return
    lines = [f"{i + 1}. {w['reason']} ({discord.utils.format_dt(dt.datetime.fromtimestamp(w['at'], dt.timezone.utc), 'd')})"
             for i, w in enumerate(items)]
    await interaction.response.send_message(f"**Warnings for {member.display_name}**\n" + "\n".join(lines),
                                            ephemeral=True)


@bot.tree.command(name="clearwarnings", description="Remove all of a member's warnings")
@app_commands.default_permissions(moderate_members=True)
async def clearwarnings(interaction: discord.Interaction, member: discord.Member):
    removed = warns.clear(interaction.guild.id, member.id)
    await interaction.response.send_message(f"Removed {removed} warning(s) from {member.display_name}.", ephemeral=True)
    await log(interaction.guild, f"{interaction.user.mention} cleared {removed} warning(s) from {member.mention}")


@bot.tree.command(name="kick", description="Kick a member")
@app_commands.default_permissions(kick_members=True)
async def kick(interaction: discord.Interaction, member: discord.Member, reason: str = "No reason given"):
    try:
        await member.kick(reason=reason)
    except discord.Forbidden:
        await interaction.response.send_message("I can't kick that member (their role is above mine).", ephemeral=True)
        return
    await interaction.response.send_message(f"\N{WAVING HAND SIGN} Kicked {member.display_name}: {reason}")
    await log(interaction.guild, f"{interaction.user.mention} kicked {member} ({member.id}): {reason}")


@bot.tree.command(name="ban", description="Ban a member")
@app_commands.default_permissions(ban_members=True)
async def ban(interaction: discord.Interaction, member: discord.Member, reason: str = "No reason given"):
    try:
        await member.ban(reason=reason)
    except discord.Forbidden:
        await interaction.response.send_message("I can't ban that member (their role is above mine).", ephemeral=True)
        return
    await interaction.response.send_message(f"\N{HAMMER} Banned {member.display_name}: {reason}")
    await log(interaction.guild, f"{interaction.user.mention} banned {member} ({member.id}): {reason}")


# ---------------------------------------------------------------- support tickets

class CloseTicket(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Close ticket", style=discord.ButtonStyle.red, custom_id="demo:close_ticket")
    async def close(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Closing this ticket in 5 seconds...")
        await log(interaction.guild, f"{interaction.user.mention} closed #{interaction.channel.name}")
        await asyncio.sleep(5)
        await interaction.channel.delete(reason=f"Ticket closed by {interaction.user}")


class TicketPanel(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Open a ticket", emoji="\N{ADMISSION TICKETS}", style=discord.ButtonStyle.green,
                       custom_id="demo:open_ticket")
    async def open(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild, user = interaction.guild, interaction.user
        name = ticket_channel_name(user.name)
        existing = discord.utils.get(guild.text_channels, name=name)
        if existing:
            await interaction.response.send_message(f"You already have a ticket: {existing.mention}", ephemeral=True)
            return
        category = guild.get_channel(TICKET_CATEGORY_ID) if TICKET_CATEGORY_ID else None
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            user: discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True),
        }
        channel = await guild.create_text_channel(name, category=category, overwrites=overwrites,
                                                  reason=f"Ticket opened by {user}")
        embed = discord.Embed(title="Ticket opened",
                              description=f"Hi {user.mention}! Tell us what you need and a staff member will "
                                          f"reply here. Press the button below when you're done.",
                              color=BRAND)
        await channel.send(embed=embed, view=CloseTicket())
        await interaction.response.send_message(f"Your ticket is ready: {channel.mention}", ephemeral=True)
        await log(guild, f"{user.mention} opened {channel.mention}")


@bot.tree.command(name="ticketpanel", description="Post the 'Open a ticket' button in this channel")
@app_commands.default_permissions(manage_channels=True)
async def ticketpanel(interaction: discord.Interaction):
    embed = discord.Embed(title="Need help?", description="Press the button to open a private support ticket.",
                          color=BRAND)
    await interaction.channel.send(embed=embed, view=TicketPanel())
    await interaction.response.send_message("Ticket panel posted.", ephemeral=True)


if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("Missing DISCORD_TOKEN. Copy .env.example to .env and paste your bot token (see README).")
    bot.run(TOKEN)
