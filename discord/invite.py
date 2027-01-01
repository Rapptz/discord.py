"""
The MIT License (MIT)

Copyright (c) 2015-present Rapptz

Permission is hereby granted, free of charge, to any person obtaining a
copy of this software and associated documentation files (the "Software"),
to deal in the Software without restriction, including without limitation
the rights to use, copy, modify, merge, publish, distribute, sublicense,
and/or sell copies of the Software, and to permit persons to whom the
Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS
OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
DEALINGS IN THE SOFTWARE.
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Union, TYPE_CHECKING
from .asset import Asset
from .utils import parse_time, snowflake_time, _get_as_snowflake
from .object import Object
from .mixins import Hashable
from .enums import (
    ChannelType,
    NSFWLevel,
    VerificationLevel,
    InviteTarget,
    InviteType,
    InviteUsersJobStatus,
    try_enum,
)
from .appinfo import PartialAppInfo
from .scheduled_event import ScheduledEvent
from .flags import InviteFlags
from .colour import Colour
from .errors import ClientException
from .role import Role
from .file import File


__all__ = (
    'PartialInviteChannel',
    'PartialInviteGuild',
    'Invite',
    'InviteUsersJob',
    'PartialInviteRole',
)

if TYPE_CHECKING:
    from typing_extensions import Self

    from .types.invite import (
        Invite as InvitePayload,
        InviteGuild as InviteGuildPayload,
        GatewayInvite as GatewayInvitePayload,
        InviteTargetUsersJobStatus as InviteTargetUsersJobStatusPayload,
        InviteRole as InviteRolePayload,
    )
    from .types.guild import GuildFeature
    from .types.channel import (
        PartialChannel as InviteChannelPayload,
    )
    from .state import ConnectionState
    from .guild import Guild
    from .abc import GuildChannel
    from .user import User
    from .abc import Snowflake

    InviteGuildType = Union[Guild, 'PartialInviteGuild', Object]
    InviteChannelType = Union[GuildChannel, 'PartialInviteChannel', Object]

    import datetime


class InviteUsersJob:
    """Represents the status of an invite's target users job.

    .. versionadded:: 2.8

    Attributes
    -----------
    status: :class:`InviteUsersJobStatus`
        The status of the job.
    total_users: :class:`int`
        The total number of users in the job.
    processed_users: :class:`int`
        The number of users that have been processed so far.
    created_at: Optional[:class:`datetime.datetime`]
        The time the job was created.
    error_message: Optional[:class:`str`]
        The error message.
    completed_at: Optional[:class:`datetime.datetime`]
        The time the job was completed, if applicable.
    """

    __slots__ = (
        'status',
        'total_users',
        'processed_users',
        'error_message',
        'created_at',
        'completed_at',
    )

    def __init__(self, data: InviteTargetUsersJobStatusPayload) -> None:
        self.status: InviteUsersJobStatus = try_enum(InviteUsersJobStatus, data['status'])
        self.total_users: int = data['total_users']
        self.processed_users: int = data['processed_users']
        self.error_message: Optional[str] = data.get('error_message')
        self.created_at: Optional[datetime.datetime] = parse_time(data.get('created_at'))
        self.completed_at: Optional[datetime.datetime] = parse_time(data.get('completed_at'))

    def __repr__(self) -> str:
        return (
            f'<{self.__class__.__name__} status={self.status} '
            f'total_users={self.total_users} processed_users={self.processed_users}>'
        )


class PartialInviteRole:
    """Represents a "partial" invite role.

    .. versionadded:: 2.8

    Attributes
    -----------
    id: :class:`int`
        The role's ID.
    name: :class:`str`
        The role's name.
    position: :class:`int`
        The role's position.
    unicode_emoji: Optional[:class:`str`]
        The role's unicode emoji, if it has one.
    """

    __slots__ = (
        'id',
        'name',
        'position',
        'unicode_emoji',
        '_guild_id',
        '_colour',
        '_secondary_colour',
        '_tertiary_colour',
        '_icon',
        '_state',
    )

    def __init__(self, *, state: ConnectionState, data: InviteRolePayload, guild_id: int) -> None:
        self._state: ConnectionState = state

        self._guild_id: int = guild_id

        self.id: int = int(data['id'])
        self.name: str = data['name']
        self.position: int = data.get('position', 0)

        colors = data.get('colors', {})
        self._colour: int = colors.get('primary_color', 0)
        self._secondary_colour = colors.get('secondary_color', None)
        self._tertiary_colour = colors.get('tertiary_color', None)

        self.unicode_emoji: Optional[str] = data.get('unicode_emoji')
        self._icon: Optional[str] = data.get('icon')

    def __str__(self) -> str:
        return self.name

    def __repr__(self) -> str:
        return f'<{self.__class__.__name__} id={self.id} name={self.name!r}>'

    @property
    def secondary_colour(self) -> Optional[Colour]:
        """Optional[:class:`Colour`]: The role's secondary colour."""
        return Colour(self._secondary_colour) if self._secondary_colour is not None else None

    @property
    def secondary_color(self) -> Optional[Colour]:
        """Optional[:class:`Colour`]: Alias for :attr:`secondary_colour`."""
        return self.secondary_colour

    @property
    def tertiary_colour(self) -> Optional[Colour]:
        """Optional[:class:`Colour`]: The role's tertiary colour."""
        return Colour(self._tertiary_colour) if self._tertiary_colour is not None else None

    @property
    def tertiary_color(self) -> Optional[Colour]:
        """Optional[:class:`Colour`]: Alias for :attr:`tertiary_colour`."""
        return self.tertiary_colour

    @property
    def colour(self) -> Colour:
        """:class:`Colour`: Returns the role's primary colour. An alias exists under ``color``."""
        return Colour(self._colour)

    @property
    def color(self) -> Colour:
        """:class:`Colour`: Returns the role's primary colour. An alias exists under ``colour``."""
        return self.colour

    @property
    def icon(self) -> Optional[Asset]:
        """Optional[:class:`.Asset`]: Returns the role's icon asset, if available.

        .. note::
            If this is ``None``, the role might instead have unicode emoji as its icon
            if :attr:`unicode_emoji` is not ``None``.

            If you want the icon that a role has displayed, consider using :attr:`display_icon`.
        """
        if self._icon is None:
            return None
        return Asset._from_icon(self._state, self.id, self._icon, path='role')

    @property
    def display_icon(self) -> Optional[Union[Asset, str]]:
        """Optional[Union[:class:`.Asset`, :class:`str`]]: Returns the role's display icon, if available."""
        return self.icon or self.unicode_emoji

    @property
    def created_at(self) -> datetime.datetime:
        """:class:`datetime.datetime`: Returns the role's creation time in UTC."""
        return snowflake_time(self.id)

    @property
    def mention(self) -> str:
        """:class:`str`: Returns a string that allows you to mention a role."""
        return f'<@&{self.id}>'

    def resolve(self) -> Optional[Role]:
        """Resolves this partial role to a full :class:`~discord.Role` object,
        if the guild and role are found in cache.

        Returns
        --------
        Optional[:class:`.Role`]
            The resolved role, or ``None`` if the guild or role is not found in cache.
        """
        guild = self._state._get_guild(self._guild_id)
        if guild is None:
            return None

        return guild.get_role(self.id)

    async def fetch(self) -> Role:
        """|coro|

        Fetches the partial role to a full :class:`~discord.Role`.

        Raises
        --------
        NotFound
            The role was not found.
        ClientException
            The guild was not found in cache.
        HTTPException
            Retrieving the role failed.

        Returns
        --------
        :class:`~discord.Role`
            The full role.
        """
        guild = self._state._get_guild(self._guild_id)
        if guild is None:
            raise ClientException(f'Guild with ID {self._guild_id} not found')

        return await guild.fetch_role(self.id)


class PartialInviteChannel:
    """Represents a "partial" invite channel.

    This model will be given when the user is not part of the
    guild the :class:`Invite` resolves to.

    .. container:: operations

        .. describe:: x == y

            Checks if two partial channels are the same.

        .. describe:: x != y

            Checks if two partial channels are not the same.

        .. describe:: hash(x)

            Return the partial channel's hash.

        .. describe:: str(x)

            Returns the partial channel's name.

    Attributes
    -----------
    name: :class:`str`
        The partial channel's name.
    id: :class:`int`
        The partial channel's ID.
    type: :class:`ChannelType`
        The partial channel's type.
    """

    __slots__ = ('id', 'name', 'type')

    def __init__(self, data: InviteChannelPayload):
        self.id: int = int(data['id'])
        self.name: str = data['name']
        self.type: ChannelType = try_enum(ChannelType, data['type'])

    def __str__(self) -> str:
        return self.name

    def __repr__(self) -> str:
        return f'<PartialInviteChannel id={self.id} name={self.name} type={self.type!r}>'

    @property
    def mention(self) -> str:
        """:class:`str`: The string that allows you to mention the channel."""
        return f'<#{self.id}>'

    @property
    def created_at(self) -> datetime.datetime:
        """:class:`datetime.datetime`: Returns the channel's creation time in UTC."""
        return snowflake_time(self.id)


class PartialInviteGuild:
    """Represents a "partial" invite guild.

    This model will be given when the user is not part of the
    guild the :class:`Invite` resolves to.

    .. container:: operations

        .. describe:: x == y

            Checks if two partial guilds are the same.

        .. describe:: x != y

            Checks if two partial guilds are not the same.

        .. describe:: hash(x)

            Return the partial guild's hash.

        .. describe:: str(x)

            Returns the partial guild's name.

    Attributes
    -----------
    name: :class:`str`
        The partial guild's name.
    id: :class:`int`
        The partial guild's ID.
    verification_level: :class:`VerificationLevel`
        The partial guild's verification level.
    features: List[:class:`str`]
        A list of features the guild has. See :attr:`Guild.features` for more information.
    description: Optional[:class:`str`]
        The partial guild's description.
    nsfw_level: :class:`NSFWLevel`
        The partial guild's NSFW level.

        .. versionadded:: 2.0
    vanity_url_code: Optional[:class:`str`]
        The partial guild's vanity URL code, if available.

        .. versionadded:: 2.0
    premium_subscription_count: :class:`int`
        The number of "boosts" the partial guild currently has.

        .. versionadded:: 2.0
    """

    __slots__ = (
        '_state',
        '_icon',
        '_banner',
        '_splash',
        'features',
        'id',
        'name',
        'verification_level',
        'description',
        'vanity_url_code',
        'nsfw_level',
        'premium_subscription_count',
    )

    def __init__(self, state: ConnectionState, data: InviteGuildPayload, id: int):
        self._state: ConnectionState = state
        self.id: int = id
        self.name: str = data['name']
        self.features: List[GuildFeature] = data.get('features', [])
        self._icon: Optional[str] = data.get('icon')
        self._banner: Optional[str] = data.get('banner')
        self._splash: Optional[str] = data.get('splash')
        self.verification_level: VerificationLevel = try_enum(VerificationLevel, data.get('verification_level'))
        self.description: Optional[str] = data.get('description')
        self.vanity_url_code: Optional[str] = data.get('vanity_url_code')
        self.nsfw_level: NSFWLevel = try_enum(NSFWLevel, data.get('nsfw_level', 0))
        self.premium_subscription_count: int = data.get('premium_subscription_count') or 0

    def __str__(self) -> str:
        return self.name

    def __repr__(self) -> str:
        return (
            f'<{self.__class__.__name__} id={self.id} name={self.name!r} features={self.features} '
            f'description={self.description!r}>'
        )

    @property
    def created_at(self) -> datetime.datetime:
        """:class:`datetime.datetime`: Returns the guild's creation time in UTC."""
        return snowflake_time(self.id)

    @property
    def vanity_url(self) -> Optional[str]:
        """Optional[:class:`str`]: The Discord vanity invite URL for this partial guild, if available.

        .. versionadded:: 2.0
        """
        if self.vanity_url_code is None:
            return None
        return f'{Invite.BASE}/{self.vanity_url_code}'

    @property
    def icon(self) -> Optional[Asset]:
        """Optional[:class:`Asset`]: Returns the guild's icon asset, if available."""
        if self._icon is None:
            return None
        return Asset._from_guild_icon(self._state, self.id, self._icon)

    @property
    def banner(self) -> Optional[Asset]:
        """Optional[:class:`Asset`]: Returns the guild's banner asset, if available."""
        if self._banner is None:
            return None
        return Asset._from_guild_image(self._state, self.id, self._banner, path='banners')

    @property
    def splash(self) -> Optional[Asset]:
        """Optional[:class:`Asset`]: Returns the guild's invite splash asset, if available."""
        if self._splash is None:
            return None
        return Asset._from_guild_image(self._state, self.id, self._splash, path='splashes')


class Invite(Hashable):
    r"""Represents a Discord :class:`Guild` or :class:`abc.GuildChannel` invite.

    Depending on the way this object was created, some of the attributes can
    have a value of ``None``.

    .. container:: operations

        .. describe:: x == y

            Checks if two invites are equal.

        .. describe:: x != y

            Checks if two invites are not equal.

        .. describe:: hash(x)

            Returns the invite hash.

        .. describe:: str(x)

            Returns the invite URL.

    The following table illustrates what methods will obtain the attributes:

    +------------------------------------+--------------------------------------------------------------+
    |             Attribute              |                          Method                              |
    +====================================+==============================================================+
    | :attr:`max_age`                    | :meth:`abc.GuildChannel.invites`\, :meth:`Guild.invites`     |
    +------------------------------------+--------------------------------------------------------------+
    | :attr:`max_uses`                   | :meth:`abc.GuildChannel.invites`\, :meth:`Guild.invites`     |
    +------------------------------------+--------------------------------------------------------------+
    | :attr:`created_at`                 | :meth:`abc.GuildChannel.invites`\, :meth:`Guild.invites`     |
    +------------------------------------+--------------------------------------------------------------+
    | :attr:`temporary`                  | :meth:`abc.GuildChannel.invites`\, :meth:`Guild.invites`     |
    +------------------------------------+--------------------------------------------------------------+
    | :attr:`uses`                       | :meth:`abc.GuildChannel.invites`\, :meth:`Guild.invites`     |
    +------------------------------------+--------------------------------------------------------------+
    | :attr:`approximate_member_count`   | :meth:`Client.fetch_invite` with ``with_counts`` enabled     |
    +------------------------------------+--------------------------------------------------------------+
    | :attr:`approximate_presence_count` | :meth:`Client.fetch_invite` with ``with_counts`` enabled     |
    +------------------------------------+--------------------------------------------------------------+

    If it's not in the table above then it is available by all methods.

    Attributes
    -----------
    type: :class:`InviteType`
        The type of the invite.

        .. versionadded: 2.4
    max_age: Optional[:class:`int`]
        How long before the invite expires in seconds.
        A value of ``0`` indicates that it doesn't expire.
    code: :class:`str`
        The URL fragment used for the invite.
    guild: Optional[Union[:class:`Guild`, :class:`Object`, :class:`PartialInviteGuild`]]
        The guild the invite is for. Can be ``None`` if it's from a group direct message.
    revoked: Optional[:class:`bool`]
        Indicates if the invite has been revoked.
    created_at: Optional[:class:`datetime.datetime`]
        An aware UTC datetime object denoting the time the invite was created.
    temporary: Optional[:class:`bool`]
        Indicates that the invite grants temporary membership.
        If ``True``, members who joined via this invite will be kicked upon disconnect.
    uses: Optional[:class:`int`]
        How many times the invite has been used.
    max_uses: Optional[:class:`int`]
        How many times the invite can be used.
        A value of ``0`` indicates that it has unlimited uses.
    inviter: Optional[:class:`User`]
        The user who created the invite.
    approximate_member_count: Optional[:class:`int`]
        The approximate number of members in the guild.
    approximate_presence_count: Optional[:class:`int`]
        The approximate number of members currently active in the guild.
        This includes idle, dnd, online, and invisible members. Offline members are excluded.
    expires_at: Optional[:class:`datetime.datetime`]
        The expiration date of the invite. If the value is ``None`` when received through
        :meth:`Client.fetch_invite` with ``with_expiration`` enabled, the invite will never expire.

        .. versionadded:: 2.0
        .. versionchanged:: 2.6
            This will always be returned from all methods. ``None`` if the invite will
            never expire.

    channel: Optional[Union[:class:`abc.GuildChannel`, :class:`Object`, :class:`PartialInviteChannel`]]
        The channel the invite is for.
    target_type: :class:`InviteTarget`
        The type of target for the voice channel invite.

        .. versionadded:: 2.0

    target_user: Optional[:class:`User`]
        The user whose stream to display for this invite, if any.

        .. versionadded:: 2.0

    target_application: Optional[:class:`PartialAppInfo`]
        The embedded application the invite targets, if any.

        .. versionadded:: 2.0
    scheduled_event: Optional[:class:`ScheduledEvent`]
        The scheduled event associated with this invite, if any.

        .. versionadded:: 2.0
    scheduled_event_id: Optional[:class:`int`]
        The ID of the scheduled event associated with this invite, if any.

        .. versionadded:: 2.0
    roles: List[Union[:class:`PartialInviteRole`, :class:`Object`, :class:`Role`]]
        A list of roles that are granted to users joining via this invite.

        Objects in this list may be:

        - :class:`PartialInviteRole` if the invite is fetched through :meth:`Client.fetch_invite`.
        - :class:`Object` if the invite is received through a gateway event or the role is not in cache.
        - :class:`Role` if the role is in cache.

        .. versionadded:: 2.8
    """

    __slots__ = (
        'max_age',
        'code',
        'guild',
        'revoked',
        'created_at',
        'uses',
        'temporary',
        'max_uses',
        'inviter',
        'channel',
        'target_user',
        'target_type',
        '_state',
        'approximate_member_count',
        'approximate_presence_count',
        'target_application',
        'expires_at',
        'scheduled_event',
        'scheduled_event_id',
        'type',
        '_flags',
        'roles',
    )

    BASE = 'https://discord.gg'

    def __init__(
        self,
        *,
        state: ConnectionState,
        data: InvitePayload,
        guild: Optional[Union[PartialInviteGuild, Guild]] = None,
        channel: Optional[Union[PartialInviteChannel, GuildChannel]] = None,
    ):
        self._state: ConnectionState = state
        self.type: InviteType = try_enum(InviteType, data.get('type', 0))
        self.max_age: Optional[int] = data.get('max_age')
        self.code: str = data['code']
        self.guild: Optional[InviteGuildType] = self._resolve_guild(data.get('guild'), guild)
        self.revoked: Optional[bool] = data.get('revoked')
        self.created_at: Optional[datetime.datetime] = parse_time(data.get('created_at'))
        self.temporary: Optional[bool] = data.get('temporary')
        self.uses: Optional[int] = data.get('uses')
        self.max_uses: Optional[int] = data.get('max_uses')
        self.approximate_presence_count: Optional[int] = data.get('approximate_presence_count')
        self.approximate_member_count: Optional[int] = data.get('approximate_member_count')

        expires_at = data.get('expires_at', None)
        self.expires_at: Optional[datetime.datetime] = parse_time(expires_at) if expires_at else None

        inviter_data = data.get('inviter')
        self.inviter: Optional[User] = None if inviter_data is None else self._state.create_user(inviter_data)

        self.channel: Optional[InviteChannelType] = self._resolve_channel(data.get('channel'), channel)

        target_user_data = data.get('target_user')
        self.target_user: Optional[User] = None if target_user_data is None else self._state.create_user(target_user_data)

        self.target_type: InviteTarget = try_enum(InviteTarget, data.get('target_type', 0))

        application = data.get('target_application')
        self.target_application: Optional[PartialAppInfo] = (
            PartialAppInfo(data=application, state=state) if application else None
        )

        scheduled_event = data.get('guild_scheduled_event')
        self.scheduled_event: Optional[ScheduledEvent] = (
            ScheduledEvent(
                state=self._state,
                data=scheduled_event,
            )
            if scheduled_event
            else None
        )
        self.scheduled_event_id: Optional[int] = self.scheduled_event.id if self.scheduled_event else None
        self._flags: int = data.get('flags', 0)

        self.roles: List[Union[PartialInviteRole, Object, Role]] = self._resolve_roles(
            data.get('roles', []) or data.get('role_ids', [])
        )

    @classmethod
    def from_incomplete(cls, *, state: ConnectionState, data: InvitePayload) -> Self:
        guild: Optional[Union[Guild, PartialInviteGuild]]
        try:
            guild_data = data['guild']  # pyright: ignore[reportTypedDictNotRequiredAccess]
        except KeyError:
            # If we're here, then this is a group DM
            guild = None
        else:
            guild_id = int(guild_data['id'])
            guild = state._get_guild(guild_id)
            if guild is None:
                # If it's not cached, then it has to be a partial guild
                guild = PartialInviteGuild(state, guild_data, guild_id)

        # As far as I know, invites always need a channel
        # So this should never raise.
        channel: Union[PartialInviteChannel, GuildChannel] = PartialInviteChannel(data['channel'])
        if guild is not None and not isinstance(guild, PartialInviteGuild):
            # Upgrade the partial data if applicable
            channel = guild.get_channel(channel.id) or channel

        return cls(
            state=state,
            data=data,
            guild=guild,
            channel=channel,
        )

    @classmethod
    def from_gateway(cls, *, state: ConnectionState, data: GatewayInvitePayload) -> Self:
        guild_id: Optional[int] = _get_as_snowflake(data, 'guild_id')
        guild: Optional[Union[Guild, Object]] = state._get_guild(guild_id)
        channel_id = int(data['channel_id'])
        if guild is not None:
            channel = guild.get_channel(channel_id) or Object(id=channel_id)
        else:
            guild = state._get_or_create_unavailable_guild(guild_id) if guild_id is not None else None
            channel = Object(id=channel_id)

        return cls(state=state, data=data, guild=guild, channel=channel)  # type: ignore

    def _resolve_guild(
        self,
        data: Optional[InviteGuildPayload],
        guild: Optional[Union[Guild, PartialInviteGuild]] = None,
    ) -> Optional[InviteGuildType]:
        if guild is not None:
            return guild

        if data is None:
            return None

        guild_id = int(data['id'])
        return PartialInviteGuild(self._state, data, guild_id)

    def _resolve_channel(
        self,
        data: Optional[InviteChannelPayload],
        channel: Optional[Union[PartialInviteChannel, GuildChannel]] = None,
    ) -> Optional[InviteChannelType]:
        if channel is not None:
            return channel

        if data is None:
            return None

        return PartialInviteChannel(data)

    def _resolve_roles(
        self,
        data: Optional[Sequence[Union[InviteRolePayload, int, str]]],
    ) -> List[Union[PartialInviteRole, Object, Role]]:
        if not data:
            return []

        guild = self.guild
        state = self._state

        res: List[Union[PartialInviteRole, Object, Role]] = []
        for role in data:
            role_id: int
            role_data: Optional[InviteRolePayload] = None

            if isinstance(role, (int, str)):
                role_id = int(role)
            else:
                role_id = int(role['id'])
                role_data = role

            if not guild:
                res.append(Object(id=role_id, type=Role))
                continue

            if isinstance(guild, (PartialInviteGuild, Object)):
                if role_data:
                    res.append(PartialInviteRole(state=state, data=role_data, guild_id=guild.id))
                else:
                    res.append(Object(id=role_id, type=Role))
                continue

            resolved = guild.get_role(role_id)
            if not resolved and role_data:
                resolved = PartialInviteRole(state=state, data=role_data, guild_id=guild.id)
            else:
                resolved = resolved or Object(id=role_id, type=Role)

            res.append(resolved)

        return res

    def __str__(self) -> str:
        return self.url

    def __repr__(self) -> str:
        return (
            f'<Invite type={self.type} code={self.code!r} guild={self.guild!r} '
            f'online={self.approximate_presence_count} '
            f'members={self.approximate_member_count}>'
        )

    def __hash__(self) -> int:
        return hash(self.code)

    @property
    def id(self) -> str:
        """:class:`str`: Returns the proper code portion of the invite."""
        return self.code

    @property
    def url(self) -> str:
        """:class:`str`: A property that retrieves the invite URL."""
        url = self.BASE + '/' + self.code
        if self.scheduled_event_id is not None:
            url += '?event=' + str(self.scheduled_event_id)
        return url

    @property
    def flags(self) -> InviteFlags:
        """:class:`InviteFlags`: Returns the flags for this invite.

        .. versionadded:: 2.6
        """
        return InviteFlags._from_value(self._flags)

    def set_scheduled_event(self, scheduled_event: Snowflake, /) -> Self:
        """Sets the scheduled event for this invite.

        .. versionadded:: 2.0

        Parameters
        ----------
        scheduled_event: :class:`~discord.abc.Snowflake`
            The ID of the scheduled event.

        Returns
        --------
        :class:`Invite`
            The invite with the new scheduled event.
        """
        self.scheduled_event_id = scheduled_event.id
        try:
            self.scheduled_event = self.guild.get_scheduled_event(scheduled_event.id)  # type: ignore # handled below
        except AttributeError:
            self.scheduled_event = None

        return self

    async def delete(self, *, reason: Optional[str] = None) -> Self:
        """|coro|

        Revokes the instant invite.

        You must have :attr:`~Permissions.manage_channels` to do this.

        Parameters
        -----------
        reason: Optional[:class:`str`]
            The reason for deleting this invite. Shows up on the audit log.

        Raises
        -------
        Forbidden
            You do not have permissions to revoke invites.
        NotFound
            The invite is invalid or expired.
        HTTPException
            Revoking the invite failed.
        """

        data = await self._state.http.delete_invite(self.code, reason=reason)
        return self.from_incomplete(state=self._state, data=data)

    async def target_users(self) -> list[Object]:
        """|coro|

        Fetches the users that are allowed to join via this invite.

        .. note::

            Discord processes target users uploaded as a file, including all edits made using
            :meth:`edit_target_users`, in the background. Until that is done, this raises
            :exc:`HTTPException`. Use :meth:`target_users_job_status` to check the progress.

        Requires the bot to have created the invite or one of
        the following permissions: :attr:`~Permissions.manage_guild`,
        :attr:`~Permissions.view_audit_log`.

        .. versionadded:: 2.8

        Returns
        --------
        List[:class:`discord.Object`]
            A list of objects representing the users that are allowed to join via this invite.

        Raises
        -------
        Forbidden
            You do not have permissions to fetch target users.
        NotFound
            The invite is invalid or expired or the invite does not have target users.
        HTTPException
            Fetching the target users failed or they are still being processed.
        """
        # circular import
        from .user import User

        res = await self._state.http.get_invite_target_users(self.code)
        if not res:
            return []

        return [Object(id=int(line), type=User) for line in res.splitlines()[1:]]

    async def target_users_job_status(self) -> InviteUsersJob:
        """|coro|

        Fetches the status of the target users job for this invite.

        Requires the bot to have created the invite or one of
        the following permissions: :attr:`~Permissions.manage_guild`,
        :attr:`~Permissions.view_audit_log`.

        .. versionadded:: 2.8

        Returns
        --------
        :class:`discord.InviteUsersJob`
            The status of the target users job.

        Raises
        -------
        Forbidden
            You do not have permissions to fetch target users job status.
        NotFound
            The invite is invalid or expired or there is no ongoing target users job.
        HTTPException
            Fetching the target users job status failed.
        """
        data = await self._state.http.get_invite_target_users_job_status(self.code)
        return InviteUsersJob(data)

    async def add_target_user(self, user: Snowflake, /) -> None:
        """|coro|

        Adds a user to the list of users that are allowed to join via this invite.

        Requires the bot to have created the invite or the
        :attr:`~Permissions.manage_guild` permission.

        .. versionadded:: 2.8

        Parameters
        -----------
        user: :class:`~discord.abc.Snowflake`
            The user to add to the list of target users.

        Raises
        -------
        Forbidden
            You do not have permissions to add target users.
        NotFound
            The invite is invalid or expired or the invite does not have target users.
        HTTPException
            Adding the target user failed.
        """
        await self._state.http.add_invite_target_user(self.code, user.id)

    async def remove_target_user(self, user: Snowflake, /) -> None:
        """|coro|

        Removes a user from the list of users that are allowed to join via this invite.

        Requires the bot to have created the invite or the
        :attr:`~Permissions.manage_guild` permission.

        .. versionadded:: 2.8

        Parameters
        -----------
        user: :class:`~discord.abc.Snowflake`
            The user to remove from the list of target users.

        Raises
        -------
        Forbidden
            You do not have permissions to remove target users.
        NotFound
            The invite is invalid or expired or the invite does not have target users.
        HTTPException
            Removing the target user failed.
        """
        await self._state.http.remove_invite_target_user(self.code, user.id)

    async def edit_target_users(self, users: Union[Sequence[Snowflake], File], /) -> None:
        """|coro|

        Edits the list of users that are allowed to join via this invite.

        Requires the bot to have created the invite or the
        :attr:`~Permissions.manage_guild` permission.

        .. versionadded:: 2.8

        Parameters
        -----------
        users: Union[Sequence[:class:`~discord.abc.Snowflake`], :class:`~discord.File`]
            The new target users for the invite.

            This may be a sequence of :class:`~discord.abc.Snowflake` objects or a CSV :class:`~discord.File`
            with a single column of user IDs.

        Raises
        -------
        Forbidden
            You do not have permissions to edit target users.
        NotFound
            The invite is invalid or expired or the invite does not have target users.
        HTTPException
            Editing the target users failed.
        """
        if isinstance(users, File):
            try:
                await self._state.http.edit_invite_target_users(self.code, users)
            finally:
                users.close()
        else:
            await self._state.http.edit_invite_target_users(self.code, [user.id for user in users])

    async def bulk_add_target_users(self, users: Sequence[Snowflake], /) -> None:
        """|coro|

        Adds multiple users to the list of users that are allowed to join via this invite.

        Requires the bot to have created the invite or the
        :attr:`~Permissions.manage_guild` permission.

        .. versionadded:: 2.8

        Parameters
        -----------
        users: Sequence[:class:`~discord.abc.Snowflake`]
            The users to add to the list of target users. Has a maximum of 1000 users.

        Raises
        -------
        Forbidden
            You do not have permissions to add target users.
        NotFound
            The invite is invalid or expired or the invite does not have target users.
        HTTPException
            Adding the target users failed.
        """
        await self._state.http.bulk_add_invite_target_users(self.code, [user.id for user in users])

    async def bulk_remove_target_users(self, users: Sequence[Snowflake], /) -> None:
        """|coro|

        Removes multiple users from the list of users that are allowed to join via this invite.

        Requires the bot to have created the invite or the
        :attr:`~Permissions.manage_guild` permission.

        .. versionadded:: 2.8

        Parameters
        -----------
        users: Sequence[:class:`~discord.abc.Snowflake`]
            The users to remove from the list of target users. Has a maximum of 1000 users.

        Raises
        -------
        Forbidden
            You do not have permissions to remove target users.
        NotFound
            The invite is invalid or expired or the invite does not have target users.
        HTTPException
            Removing the target users failed.
        """
        await self._state.http.bulk_remove_invite_target_users(self.code, [user.id for user in users])
