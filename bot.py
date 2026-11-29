import aiohttp
from discord.ext import commands
import discord
import asyncio
import os
import dotenv
import aiofiles
import aiofiles.os

dotenv.load_dotenv()

intents = discord.Intents.none()
intents.guilds = True

bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

SUCCESS_EMOJI = os.environ.get('SUCCESS_EMOJI')
ERROR_EMOJI = os.environ.get('ERROR_EMOJI')
REPO_FOLDER = os.environ.get('REPO_FOLDER')
WEBHOOK_TEXT_PATH = os.environ.get('WEBHOOK_TEXT_PATH')
WEBHOOK_MESSAGE_PATH = os.environ.get('WEBHOOK_MESSAGE_PATH')
GIT_REPO_URL = os.environ.get('GIT_REPO_URL')

@bot.tree.command(name="pull", description="手動で更新を適用します。")
@discord.app_commands.default_permissions(manage_guild=True)
async def pull(interaction: discord.Interaction):
    await interaction.response.defer()

    check = await aiofiles.os.path.exists(WEBHOOK_TEXT_PATH)
    if not check:
        await interaction.followup.send(f"{ERROR_EMOJI} `/setup`を先に実行してください。")
        return

    await asyncio.create_subprocess_shell("cd repo && git pull")

    message = None
    async with aiofiles.open(WEBHOOK_MESSAGE_PATH, mode="r", encoding="utf-8") as msgid:
        try:
            message = int(await msgid.read())
        except:
            await interaction.followup.send(f"{ERROR_EMOJI} メッセージが不正です。\n`/re-send`を使って修正してください。\n-# エラーコード: `message-parse-error`")
            return

    async with aiohttp.ClientSession() as session:
        async with aiofiles.open(WEBHOOK_TEXT_PATH, mode="r", encoding="utf-8") as f:
            webhook_url = await f.read()
            webhook = discord.Webhook.from_url(webhook_url, session=session)

            async with aiofiles.open(f"{REPO_FOLDER}/README.md", mode="r") as readme:
                readme_txt = await readme.read()

                try:
                    await webhook.edit_message(message_id=message, content=readme_txt)
                except:
                    await interaction.followup.send(f"{ERROR_EMOJI} メッセージが不正です。\n`/re-send`を使って修正してください。\n-# エラーコード: `edit-error`")
                    return

    await interaction.followup.send(f"{SUCCESS_EMOJI} 更新を適用しました。")

@bot.tree.command(name="setup", description="チャンネルをセットアップします。")
@discord.app_commands.describe(channel="セットアップするチャンネル")
@discord.app_commands.default_permissions(administrator=True)
async def setup_channel(interaction: discord.Interaction, channel: discord.TextChannel = None):
    await interaction.response.defer()

    if not channel:
        channel = interaction.channel
    webhook = await channel.create_webhook(name="サーバールール", avatar=await bot.user.display_avatar.read())

    async with aiofiles.open(WEBHOOK_TEXT_PATH, mode="w", encoding="utf-8") as f:
        await f.write(webhook.url)

    async with aiofiles.open(f"{REPO_FOLDER}/README.md", mode="r") as readme:
        readme_txt = await readme.read()
        msg = await webhook.send(content=readme_txt, wait=True)

        async with aiofiles.open(WEBHOOK_MESSAGE_PATH, mode="w", encoding="utf-8") as f:
            await f.write(str(msg.id))

            await interaction.followup.send(f"{SUCCESS_EMOJI} セットアップしました。")

@bot.tree.command(name="re-send", description="再度設置し直します。")
@discord.app_commands.default_permissions(administrator=True)
async def re_send_channel(interaction: discord.Interaction):
    await interaction.response.defer()

    check = await aiofiles.os.path.exists(WEBHOOK_TEXT_PATH)
    if not check:
        await interaction.followup.send(f"{ERROR_EMOJI} `/setup`を先に実行してください。")
        return

    await asyncio.create_subprocess_shell("cd repo && git pull")

    async with aiohttp.ClientSession() as session:
        async with aiofiles.open(WEBHOOK_TEXT_PATH, mode="r", encoding="utf-8") as f:
            webhook_url = await f.read()
            webhook = discord.Webhook.from_url(webhook_url, session=session)

            async with aiofiles.open(f"{REPO_FOLDER}/README.md", mode="r") as readme:
                readme_txt = await readme.read()

                msg = await webhook.send(content=readme_txt, wait=True)

                async with aiofiles.open(WEBHOOK_MESSAGE_PATH, mode="w", encoding="utf-8") as f:
                    await f.write(str(msg.id))

                await interaction.followup.send(f"{SUCCESS_EMOJI} 設置し直しました。")

@bot.tree.command(name="repo", description="レポジトリURLを取得します。")
@discord.app_commands.default_permissions(administrator=True)
async def repo_url(interaction: discord.Interaction):
    await interaction.response.send_message(content=GIT_REPO_URL)

@bot.event
async def on_ready():
    await bot.tree.sync()
    print("Ready.")

DISCORD_TOKEN = os.environ.get('DISCORD_TOKEN')
if DISCORD_TOKEN:
    bot.run(DISCORD_TOKEN)
else:
    print("DISCORD_TOKENを.envに設定する必要があります。")