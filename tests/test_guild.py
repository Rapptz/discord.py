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

import discord
import pytest

GUILD_ID = 1
TEXT_ID = 10
VOICE_ID = 11
DELETED_VOICE_ID = 12
NEW_VOICE_ID = 13

SNAPSHOTS = (
    'channels',
    'voice_states',
    'threads',
    'stage_instances',
    'guild_scheduled_events',
    'soundboard_sounds',
    'emojis',
    'stickers',
)


def channel(channel_id, channel_type=discord.ChannelType.voice):
    return {
        'id': str(channel_id),
        'type': channel_type.value,
        'name': str(channel_id),
        'position': 0,
        'permission_overwrites': [],
        'bitrate': 64000,
        'user_limit': 0,
    }


def voice_state(user_id, channel_id):
    return {
        'user_id': str(user_id),
        'channel_id': str(channel_id),
        'session_id': str(user_id),
        'deaf': False,
        'mute': False,
        'self_deaf': False,
        'self_mute': False,
        'self_video': False,
        'suppress': False,
        'request_to_speak_timestamp': None,
    }


def member(user_id):
    return {
        'user': {'id': str(user_id), 'username': str(user_id), 'discriminator': '0', 'avatar': None},
        'roles': [],
        'joined_at': '2020-01-01T00:00:00+00:00',
        'flags': 0,
    }


def thread(thread_id):
    return {
        'id': str(thread_id),
        'type': discord.ChannelType.public_thread.value,
        'guild_id': str(GUILD_ID),
        'parent_id': str(TEXT_ID),
        'owner_id': '100',
        'name': str(thread_id),
        'message_count': 0,
        'member_count': 1,
        'rate_limit_per_user': 0,
        'thread_metadata': {
            'archived': False,
            'auto_archive_duration': 60,
            'archive_timestamp': '2020-01-01T00:00:00+00:00',
        },
    }


def stage_instance(stage_instance_id):
    return {
        'id': str(stage_instance_id),
        'guild_id': str(GUILD_ID),
        'channel_id': str(VOICE_ID),
        'topic': 'topic',
        'privacy_level': 2,
        'discoverable_disabled': True,
    }


def scheduled_event(event_id):
    return {
        'id': str(event_id),
        'guild_id': str(GUILD_ID),
        'channel_id': str(VOICE_ID),
        'name': str(event_id),
        'scheduled_start_time': '2020-01-01T00:00:00+00:00',
        'scheduled_end_time': None,
        'privacy_level': 2,
        'status': 1,
        'entity_type': 2,
        'entity_id': None,
        'entity_metadata': None,
    }


def soundboard_sound(sound_id):
    return {
        'sound_id': str(sound_id),
        'guild_id': str(GUILD_ID),
        'name': str(sound_id),
        'volume': 1.0,
        'emoji_id': None,
        'emoji_name': None,
        'available': True,
    }


def emoji(emoji_id):
    return {'id': str(emoji_id), 'name': str(emoji_id)}


def sticker(sticker_id, guild_id=GUILD_ID):
    return {
        'id': str(sticker_id),
        'guild_id': str(guild_id),
        'name': str(sticker_id),
        'description': '',
        'format_type': 1,
        'tags': 'smile',
    }


def guild_create(**fields):
    return {'id': str(GUILD_ID), 'name': 'guild', 'unavailable': False, 'member_count': 3, **fields}


def cached_ids(guild):
    return {
        'channels': {c.id for c in guild.channels},
        'voice_states': set(guild._voice_states),
        'threads': {t.id for t in guild.threads},
        'stage_instances': {s.id for s in guild.stage_instances},
        'guild_scheduled_events': {e.id for e in guild.scheduled_events},
        'soundboard_sounds': {s.id for s in guild.soundboard_sounds},
        'emojis': {e.id for e in guild.emojis},
        'stickers': {s.id for s in guild.stickers},
    }


@pytest.fixture
def state():
    return discord.Client(intents=discord.Intents.default())._connection


@pytest.fixture
def guild(state):
    state.parse_guild_create(
        guild_create(
            channels=[channel(TEXT_ID, discord.ChannelType.text), channel(VOICE_ID), channel(DELETED_VOICE_ID)],
            voice_states=[voice_state(100, VOICE_ID), voice_state(101, VOICE_ID), voice_state(102, DELETED_VOICE_ID)],
            members=[member(100), member(101), member(102)],
            threads=[thread(20), thread(21)],
            stage_instances=[stage_instance(30), stage_instance(31)],
            guild_scheduled_events=[scheduled_event(40), scheduled_event(41)],
            soundboard_sounds=[soundboard_sound(50), soundboard_sound(51)],
            emojis=[emoji(60), emoji(61)],
            stickers=[sticker(70), sticker(71)],
        )
    )
    state.parse_guild_delete({'id': str(GUILD_ID), 'unavailable': True})
    return state._get_guild(GUILD_ID)


def test_guild_create_after_outage(state, guild):
    assert guild.unavailable

    state.parse_guild_create(
        {'id': '2', 'name': 'other', 'unavailable': False, 'emojis': [emoji(69)], 'stickers': [sticker(79, guild_id=2)]}
    )

    state.parse_guild_create(
        guild_create(
            channels=[channel(TEXT_ID, discord.ChannelType.text), channel(VOICE_ID), channel(NEW_VOICE_ID)],
            voice_states=[voice_state(100, VOICE_ID), voice_state(103, NEW_VOICE_ID)],
            members=[member(100), member(103)],
            emojis=[emoji(61), emoji(62)],
            stickers=[sticker(71), sticker(72)],
        )
    )

    assert state._get_guild(GUILD_ID) is guild
    assert not guild.unavailable

    assert {c.id for c in guild.channels} == {TEXT_ID, VOICE_ID, NEW_VOICE_ID}
    assert guild.get_channel(DELETED_VOICE_ID) is None
    assert [m.id for m in guild.get_channel(VOICE_ID).members] == [100]
    assert [m.id for m in guild.get_channel(NEW_VOICE_ID).members] == [103]

    assert guild.get_member(100).voice.channel is guild.get_channel(VOICE_ID)
    assert guild.get_member(101).voice is None
    assert guild.get_member(102).voice is None

    assert {e.id for e in guild.emojis} == {61, 62}
    assert state.get_emoji(60) is None
    assert {e.id for e in state.emojis} == {61, 62, 69}

    assert {s.id for s in guild.stickers} == {71, 72}
    assert state.get_sticker(70) is None
    assert {s.id for s in state.stickers} == {71, 72, 79}


@pytest.mark.parametrize(
    ('key', 'payload', 'expected'),
    [
        ('threads', [thread(21), thread(22)], {21, 22}),
        ('stage_instances', [stage_instance(31), stage_instance(32)], {31, 32}),
        ('guild_scheduled_events', [scheduled_event(41), scheduled_event(42)], {41, 42}),
        ('soundboard_sounds', [soundboard_sound(51), soundboard_sound(52)], {51, 52}),
        ('emojis', [emoji(61), emoji(62)], {61, 62}),
        ('stickers', [sticker(71), sticker(72)], {71, 72}),
        *((key, [], set()) for key in SNAPSHOTS),
    ],
)
def test_guild_create_replaces_only_given_snapshots(state, guild, key, payload, expected):
    before = cached_ids(guild)
    assert all(before.values())

    state.parse_guild_create(guild_create(**{key: payload}))

    assert cached_ids(guild) == {**before, key: expected}
    assert {e.id for e in state.emojis} == {e.id for e in guild.emojis}
    assert {s.id for s in state.stickers} == {s.id for s in guild.stickers}
    assert {s.id for s in state.soundboard_sounds} == {s.id for s in guild.soundboard_sounds}
    assert {m.id for m in guild.members} == {100, 101, 102}


def test_guild_update_keeps_cache(state, guild):
    before = cached_ids(guild)

    state.parse_guild_update(
        {
            'id': str(GUILD_ID),
            'name': 'renamed',
            'roles': [],
            'emojis': [emoji(60), emoji(61)],
            'stickers': [sticker(70), sticker(71)],
        }
    )

    assert guild.name == 'renamed'
    assert cached_ids(guild) == before
    assert {e.id for e in state.emojis} == {60, 61}
    assert {s.id for s in state.stickers} == {70, 71}
    assert {m.id for m in guild.members} == {100, 101, 102}
