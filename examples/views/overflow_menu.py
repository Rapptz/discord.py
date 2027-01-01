# This example requires the 'message_content' privileged intent to function.

from discord.ext import commands

import discord


class Bot(commands.Bot):
    # Suppress error on the User attribute being None since it fills up later
    user: discord.ClientUser

    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True

        super().__init__(command_prefix=commands.when_mentioned_or('$'), intents=intents)

    async def on_ready(self):
        print(f'Logged in as {self.user} (ID: {self.user.id})')
        print('------')


# A group subclass keeps reusable actions together. Use the decorator here
# to register actions with the group. The group is then added to the menu.
class ServerActions(discord.ui.OverflowMenuGroup):
    @discord.ui.action_item(
        label='Show server ID',
        description='Get the ID of this server',
        style=discord.OverflowMenuActionItemStyle.default,
    )
    async def show_server_id(self, interaction: discord.Interaction, item: discord.ui.OverflowMenuActionItem):
        await interaction.response.send_message(f'Server ID: `{interaction.guild_id}`', ephemeral=True)

    @discord.ui.action_item(label='Show channel ID', description='Get the ID of this channel', emoji='💬')
    async def show_channel_id(self, interaction: discord.Interaction, item: discord.ui.OverflowMenuActionItem):
        await interaction.response.send_message(f'Channel ID: `{interaction.channel_id}`', ephemeral=True)


# A group can also act on the rest of the message. Use .parent to walk up the tree:
# an action's parent is its group, a group's parent is the menu, and .view is the
# view the menu is in.
class MenuActions(discord.ui.OverflowMenuGroup):
    @discord.ui.action_item(label='Mark as read', description='Mark this shared menu as read', emoji='✅')
    async def mark_as_read(self, interaction: discord.Interaction, item: discord.ui.OverflowMenuActionItem):
        item.label = 'Marked as read'
        item.disabled = True
        # item.parent is the group the action is in, which is self here
        item.parent.label = 'Menu (read)'
        await interaction.response.edit_message(view=self.view)

    # Danger highlights an action with a consequence. This one disables the
    # interactive actions on this message while keeping the resource link usable.
    @discord.ui.action_item(
        label='Close interactive actions',
        description='Disable the callback actions on this message',
        emoji='🔒',
        style=discord.OverflowMenuActionItemStyle.danger,
    )
    async def close_actions(self, interaction: discord.Interaction, item: discord.ui.OverflowMenuActionItem):
        menu = self.parent
        assert isinstance(menu, discord.ui.OverflowMenu)
        for group in menu.groups:
            for action in group.children:
                # links open in the client and have no callback, so leave them usable
                if isinstance(action, discord.ui.OverflowMenuActionItem) and action.url is None:
                    action.disabled = True
        await interaction.response.edit_message(view=self.view)


class ServerMenu(discord.ui.LayoutView):
    # Overflow menus are Components V2, so the message uses a LayoutView.
    # This example places the menu in a Section, but it can also go in an ActionRow.
    #
    # Section pairs explanatory text with one accessory. Container keeps the
    # section together visually.
    container = discord.ui.Container(
        discord.ui.Section(
            'Open the menu for server information and resources.',
            accessory=discord.ui.OverflowMenu(
                ServerActions(label='Server'),
                MenuActions(label='Menu'),
                # Providing a URL selects the link style automatically. The client opens
                # the URL directly, so create the action with OverflowMenuActionItem.
                discord.ui.OverflowMenuGroup(
                    discord.ui.OverflowMenuActionItem(
                        label='Discord Help Center', url='https://support.discord.com/', emoji='🔗'
                    ),
                    label='Resources',
                ),
            ),
        ),
    )


bot = Bot()


@bot.command()
@commands.guild_only()
async def overflow(ctx: commands.Context):
    """Shows an overflow menu with grouped actions."""
    await ctx.send(view=ServerMenu())


bot.run('token')
