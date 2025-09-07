import discord
from discord.ext import commands
import asyncio
import logging
import os
import aiofiles
from pathlib import Path
from dotenv import load_dotenv
import time
from github import Github
import base64
import io
from steam_api import SteamAPI
from manifest_generator import ManifestGenerator
import json

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('file_manager_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class FileManagerBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        
        super().__init__(
            command_prefix='!',
            intents=intents,
            description='File Manager Bot - Upload and manage manifest and lua files'
        )
        
        self.cooldowns = {}
        self.storage_path = Path("uploaded_files")
        self.storage_path.mkdir(exist_ok=True)
        (self.storage_path / "manifest").mkdir(exist_ok=True)
        (self.storage_path / "lua").mkdir(exist_ok=True)
        
        # Steam API integration
        self.steam_api = SteamAPI()
        self.manifest_generator = ManifestGenerator()
        
        # GitHub integration
        github_token = os.getenv('GITHUB_TOKEN')
        github_repo = os.getenv('GITHUB_REPO')
        
        self.github = None
        self.repo = None
        
        if github_token and github_repo:
            try:
                self.github = Github(github_token)
                self.repo = self.github.get_repo(github_repo)
                logger.info(f"GitHub integration enabled for repo: {github_repo}")
            except Exception as e:
                logger.error(f"GitHub integration failed: {e}")
        else:
            logger.warning("GitHub integration disabled - missing GITHUB_TOKEN or GITHUB_REPO")
        
    async def setup_hook(self):
        """Called when the bot is starting up."""
        try:
            synced = await self.tree.sync()
            logger.info(f"Synced {len(synced)} command(s)")
        except Exception as e:
            logger.error(f"Failed to sync commands: {e}")

    async def on_ready(self):
        """Called when the bot is ready."""
        await self.change_presence(
            status=discord.Status.online, 
            activity=discord.Game(name="Managing Files")
        )
        logger.info(f'{self.user} has connected to Discord!')
        logger.info(f'Bot is in {len(self.guilds)} guilds')

    async def on_command_error(self, ctx, error):
        """Global error handler."""
        logger.error(f"Command error: {error}")

bot = FileManagerBot()

@bot.tree.command(name="upload", description="Upload a zip file")
@discord.app_commands.describe(
    file="The zip file to upload"
)
async def upload_command(
    interaction: discord.Interaction, 
    file: discord.Attachment
):
    """Upload a file to the bot's storage."""
    # Check cooldown
    user_id = interaction.user.id
    current_time = time.time()
    
    if user_id in bot.cooldowns:
        time_left = 5.0 - (current_time - bot.cooldowns[user_id])
        if time_left > 0:
            await interaction.response.send_message(
                f"⏰ Wait {time_left:.1f}s",
                ephemeral=True
            )
            return
    
    bot.cooldowns[user_id] = current_time
    await interaction.response.defer()
    
    try:
        # Validate file extension - only ZIP files allowed
        file_ext = file.filename.lower().split('.')[-1]
        valid_extensions = ['zip', 'rar', '7z', 'tar', 'gz']
        
        if file_ext not in valid_extensions:
            await interaction.followup.send(
                f"❌ Only ZIP files are supported. "
                f"Supported formats: {', '.join(valid_extensions)}"
            )
            return
        
        # Check file size (25MB limit)
        if file.size > 25 * 1024 * 1024:
            await interaction.followup.send(
                f"❌ File too large. Maximum size is 25MB. Your file: {file.size / 1024 / 1024:.2f}MB"
            )
            return
        
        # Use original filename
        filename = file.filename
        
        # Download file content
        logger.info(f"Uploading ZIP file: {filename} by user: {interaction.user}")
        
        file_content = await file.read()
        
        # Upload directly to GitHub (no local storage)
        github_uploaded = False
        if bot.repo:
            try:
                github_path = f"data_files/{filename}"
                encoded_content = base64.b64encode(file_content).decode('utf-8')
                
                # Check if file exists in repo
                try:
                    existing_file = bot.repo.get_contents(github_path)
                    if isinstance(existing_file, list):
                        existing_file = existing_file[0]
                    # Update existing file
                    bot.repo.update_file(
                        github_path,
                        f"Update ZIP file: {filename}",
                        encoded_content,
                        existing_file.sha
                    )
                except:
                    # Create new file
                    bot.repo.create_file(
                        github_path,
                        f"Add ZIP file: {filename}",
                        encoded_content
                    )
                
                github_uploaded = True
                logger.info(f"Successfully uploaded {filename} to GitHub repo")
                
            except Exception as e:
                logger.error(f"Failed to upload to GitHub: {e}")
        else:
            await interaction.followup.send(
                "❌ GitHub integration not configured. Files cannot be uploaded."
            )
            return
        
        if not github_uploaded:
            await interaction.followup.send(
                "❌ Failed to upload file to GitHub repository."
            )
            return
        
        # Create success embed
        embed = discord.Embed(
            title="✅ ZIP File Uploaded to GitHub",
            color=0x00ff00
        )
        embed.add_field(name="File Name", value=filename, inline=True)
        embed.add_field(name="Type", value="ZIP Archive", inline=True)
        embed.add_field(name="Size", value=f"{file.size / 1024:.2f} KB", inline=True)
        embed.add_field(name="Uploaded By", value=interaction.user.mention, inline=True)
        embed.add_field(name="GitHub Path", value=f"`data_files/{filename}`", inline=False)
        embed.add_field(name="Repository", value=f"[View on GitHub](https://github.com/{os.getenv('GITHUB_REPO')}/blob/main/data_files/{filename})", inline=False)
        
        await interaction.followup.send(embed=embed)
        logger.info(f"Successfully uploaded ZIP file {filename} to GitHub")
        
    except Exception as e:
        logger.error(f"Error uploading file: {e}")
        await interaction.followup.send(
            f"❌ An error occurred while uploading the file: {str(e)}"
        )

@bot.tree.command(name="list", description="List ZIP files from GitHub repository")
async def list_command(interaction: discord.Interaction):
    """List uploaded files from GitHub repository."""
    await interaction.response.defer()
    
    try:
        if not bot.repo:
            await interaction.followup.send("❌ GitHub integration not configured.")
            return
        
        embed = discord.Embed(
            title="📁 ZIP Files in GitHub Repository",
            color=0x1e90ff
        )
        
        # Get files from GitHub data_files directory
        try:
            contents = bot.repo.get_contents("data_files")
        except:
            await interaction.followup.send("📁 No files found in GitHub repository.")
            return
        
        if not isinstance(contents, list):
            contents = [contents]
        
        # Filter ZIP files only
        zip_files = []
        
        for file in contents:
            if file.type == "file":
                filename = file.name.lower()
                if filename.endswith(('.zip', '.rar', '.7z', '.tar', '.gz')):
                    zip_files.append(file)
        
        # Display ZIP files
        if zip_files:
            zip_list = []
            for file in zip_files[:10]:  # Limit to 10 files
                size = file.size / 1024
                zip_list.append(f"`{file.name}` ({size:.1f} KB)")
            
            embed.add_field(
                name=f"ZIP Files ({len(zip_files)})",
                value="\n".join(zip_list) or "None",
                inline=False
            )
            
            if len(zip_files) > 10:
                embed.add_field(
                    name="Note",
                    value=f"Showing first 10 of {len(zip_files)} zip files",
                    inline=False
                )
        
            # Add file count
            embed.add_field(
                name="ZIP Files",
                value=f"{len(zip_files)} files found",
                inline=True
            )
        else:
            embed.add_field(
                name="No ZIP Files",
                value="No ZIP files found in repository",
                inline=False
            )
        
        # Add repository link
        embed.add_field(
            name="Repository",
            value=f"[View all files on GitHub](https://github.com/{os.getenv('GITHUB_REPO')}/tree/main/data_files)",
            inline=False
        )
        
        await interaction.followup.send(embed=embed)
        
    except Exception as e:
        logger.error(f"Error listing files: {e}")
        await interaction.followup.send(
            f"❌ An error occurred while listing files: {str(e)}"
        )

@bot.tree.command(name="manifest", description="Download a manifest file using Steam App ID")
@discord.app_commands.describe(
    app_id="Steam App ID to download the manifest for"
)
async def manifest_command(
    interaction: discord.Interaction,
    app_id: str
):
    """Download a manifest file using Steam App ID."""
    await interaction.response.defer()
    
    try:
        if not bot.repo:
            await interaction.followup.send("❌ GitHub integration not configured.")
            return
        
        # Look for manifest file with this app ID
        filename = f"steam_manifest_{app_id}.json"
        github_path = f"data_files/{filename}"
        
        try:
            file_content = bot.repo.get_contents(github_path)
            if isinstance(file_content, list):
                await interaction.followup.send(f"❌ `{filename}` is a directory, not a file.")
                return
        except Exception as e:
            logger.error(f"Error getting file from GitHub: {e}")
            await interaction.followup.send(f"❌ Manifest for App ID `{app_id}` not found. Use `/manifest {app_id}` to generate it first.")
            return
        
        # Check file size for Discord upload
        file_size = file_content.size
        if file_size > 25 * 1024 * 1024:
            await interaction.followup.send(
                f"❌ File too large for Discord upload: {file_size / 1024 / 1024:.2f}MB"
            )
            return
        
        # Decode and send file
        import base64
        decoded_content = base64.b64decode(file_content.content)
        discord_file = discord.File(io.BytesIO(decoded_content), filename=filename)
        
        embed = discord.Embed(
            title="📤 Manifest Download",
            color=0x00ff00
        )
        embed.add_field(name="App ID", value=app_id, inline=True)
        embed.add_field(name="File", value=filename, inline=True)
        embed.add_field(name="Type", value="Steam Manifest", inline=True)
        embed.add_field(name="Size", value=f"{file_size / 1024:.2f} KB", inline=True)
        embed.add_field(name="Source", value="GitHub Repository", inline=True)
        
        await interaction.followup.send(embed=embed, file=discord_file)
        logger.info(f"Downloaded manifest for App ID {app_id} ({filename}) for user: {interaction.user}")
        
    except Exception as e:
        logger.error(f"Error downloading file: {e}")
        await interaction.followup.send(
            f"❌ An error occurred while downloading the file: {str(e)}"
        )

@bot.tree.command(name="delete", description="Delete a ZIP file from storage")
@discord.app_commands.describe(
    filename="Name of the ZIP file to delete"
)
async def delete_command(
    interaction: discord.Interaction,
    filename: str
):
    """Delete a file from storage."""
    await interaction.response.defer(ephemeral=True)
    
    try:
        # Check if user has manage messages permission (basic admin check)
        if hasattr(interaction, 'guild') and interaction.guild:
            member = interaction.guild.get_member(interaction.user.id)
            if member and not member.guild_permissions.manage_messages:
                await interaction.followup.send(
                    "❌ You need 'Manage Messages' permission to delete files.",
                    ephemeral=True
                )
                return
        
        # Delete from GitHub repository
        if not bot.repo:
            await interaction.followup.send("❌ GitHub integration not configured.", ephemeral=True)
            return
            
        github_path = f"data_files/{filename}"
        
        try:
            file_content = bot.repo.get_contents(github_path)
            if isinstance(file_content, list):
                await interaction.followup.send(f"❌ `{filename}` is a directory, not a file.", ephemeral=True)
                return
                
            # Delete file from GitHub
            bot.repo.delete_file(
                github_path,
                f"Delete {filename}",
                file_content.sha
            )
            
            await interaction.followup.send(
                f"✅ Successfully deleted `{filename}` from GitHub repository.",
                ephemeral=True
            )
            logger.info(f"Deleted {filename} from GitHub repository by user: {interaction.user}")
            
        except Exception as e:
            logger.error(f"Error deleting file from GitHub: {e}")
            await interaction.followup.send(f"❌ File `{filename}` not found in GitHub repository.", ephemeral=True)
        
    except Exception as e:
        logger.error(f"Error deleting file: {e}")
        await interaction.followup.send(
            f"❌ An error occurred while deleting the file: {str(e)}",
            ephemeral=True
        )

@bot.tree.command(name="info", description="Get bot information")
async def info_command(interaction: discord.Interaction):
    """Display bot information."""
    embed = discord.Embed(
        title="File Manager Bot",
        description="Upload and manage manifest and lua files",
        color=0x1e90ff
    )
    
    embed.add_field(
        name="Commands",
        value="`/upload` - Upload files\n`/list` - List files\n`/download` - Download files\n`/delete` - Delete files",
        inline=False
    )
    
    embed.add_field(
        name="Supported Types",
        value="Manifest files (.json, .manifest, .txt)\nLua files (.lua, .txt)",
        inline=False
    )
    
    embed.add_field(
        name="File Size Limit",
        value="25MB per file",
        inline=True
    )
    
    embed.add_field(
        name="Rate Limit",
        value="1 upload per 5 seconds",
        inline=True
    )
    
    # File statistics
    total_files = len(list(bot.storage_path.rglob("*"))) - 2
    manifest_count = len(list((bot.storage_path / "manifest").glob("*")))
    lua_count = len(list((bot.storage_path / "lua").glob("*")))
    
    embed.add_field(
        name="Current Files",
        value=f"Total: {total_files}\nManifest: {manifest_count}\nLua: {lua_count}",
        inline=True
    )
    
    await interaction.response.send_message(embed=embed)

async def main():
    """Main function to run the bot."""
    # Get Discord token from environment
    token = os.getenv('DISCORD_TOKEN')
    if not token:
        logger.error("DISCORD_TOKEN environment variable not set!")
        return
    
    try:
        await bot.start(token)
    except KeyboardInterrupt:
        logger.info("Bot shutdown requested")
    except Exception as e:
        logger.error(f"Bot error: {e}")
    finally:
        await bot.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")