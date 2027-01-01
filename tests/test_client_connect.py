from __future__ import annotations

import asyncio

import aiohttp
import discord
import pytest

from discord import client as client_module
from discord.gateway import ReconnectWebSocket

SENTINEL_MESSAGE = 'second attempt reached'
INITIAL_PARAMS = {'initial': True, 'shard_id': None}
RESUME_KEYS = ('resume', 'sequence', 'session', 'gateway')


class FakeWebSocket:
    def __init__(self, *, sequence=7, session_id='session-id', gateway='wss://gateway.example'):
        self.sequence = sequence
        self.session_id = session_id
        self.gateway = gateway
        self.open = False
        self.poll_error = None

    async def poll_event(self):
        assert self.poll_error is not None
        raise self.poll_error


def _patch_from_client(monkeypatch, factory):
    monkeypatch.setattr(client_module.DiscordWebSocket, 'from_client', classmethod(factory))


def _patch_sleep(monkeypatch, sleeps):
    async def fake_sleep(delay):
        sleeps.append(delay)

    monkeypatch.setattr(client_module.asyncio, 'sleep', fake_sleep)


async def _connect_with_initial_failure(monkeypatch, first_error):
    client = discord.Client(intents=discord.Intents.default())
    calls = []
    sleeps = []

    async def fake_from_client(cls, target, **kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise first_error
        raise RuntimeError(SENTINEL_MESSAGE)

    _patch_from_client(monkeypatch, fake_from_client)
    _patch_sleep(monkeypatch, sleeps)
    try:
        with pytest.raises(RuntimeError, match=SENTINEL_MESSAGE):
            await client.connect(reconnect=True)
    finally:
        await client.close()
    return calls, sleeps


async def _connect_after_poll_failure(monkeypatch, poll_error):
    client = discord.Client(intents=discord.Intents.default())
    ws = FakeWebSocket()
    ws.poll_error = poll_error
    calls = []
    sleeps = []

    async def fake_from_client(cls, target, **kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            return ws
        raise RuntimeError(SENTINEL_MESSAGE)

    _patch_from_client(monkeypatch, fake_from_client)
    _patch_sleep(monkeypatch, sleeps)
    try:
        with pytest.raises(RuntimeError, match=SENTINEL_MESSAGE):
            await client.connect(reconnect=True)
    finally:
        await client.close()
    return calls, sleeps


GENERIC_INITIAL_FAILURES = [
    pytest.param(aiohttp.ClientError('gateway unavailable'), id='aiohttp-client-error'),
    pytest.param(asyncio.TimeoutError(), id='timeout'),
    pytest.param(OSError(54, 'connection reset by peer'), id='oserror-54'),
    pytest.param(OSError(10054, 'connection reset by peer'), id='oserror-10054'),
]

INITIAL_FAILURES = [
    *GENERIC_INITIAL_FAILURES,
    pytest.param(ReconnectWebSocket(None), id='reconnect-websocket'),
]


@pytest.mark.asyncio
@pytest.mark.parametrize('first_error', INITIAL_FAILURES)
async def test_initial_connection_failure_retries_without_resume(monkeypatch, first_error):
    calls, sleeps = await _connect_with_initial_failure(monkeypatch, first_error)

    assert len(calls) == 2
    assert calls[0] == INITIAL_PARAMS
    assert calls[1] == INITIAL_PARAMS
    for key in RESUME_KEYS:
        assert key not in calls[1]

    if isinstance(first_error, ReconnectWebSocket):
        assert sleeps == []
    else:
        assert len(sleeps) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize('first_error', GENERIC_INITIAL_FAILURES)
async def test_connect_without_reconnect_reraises_original_error(monkeypatch, first_error):
    client = discord.Client(intents=discord.Intents.default())
    calls = []
    sleeps = []

    async def fake_from_client(cls, target, **kwargs):
        calls.append(kwargs)
        raise first_error

    _patch_from_client(monkeypatch, fake_from_client)
    _patch_sleep(monkeypatch, sleeps)
    try:
        with pytest.raises(type(first_error)) as exc_info:
            await client.connect(reconnect=False)
    finally:
        await client.close()

    assert exc_info.value is first_error
    assert len(calls) == 1
    assert sleeps == []


@pytest.mark.asyncio
@pytest.mark.parametrize('resume', [True, False], ids=['resume', 'identify'])
async def test_reconnect_websocket_keeps_resume_params_with_existing_ws(monkeypatch, resume):
    calls, sleeps = await _connect_after_poll_failure(monkeypatch, ReconnectWebSocket(None, resume=resume))

    assert calls[0] == INITIAL_PARAMS
    expected = {
        'initial': False,
        'shard_id': None,
        'sequence': 7,
        'resume': resume,
        'session': 'session-id',
    }
    if resume:
        expected['gateway'] = 'wss://gateway.example'
    assert calls[1] == expected
    assert sleeps == []


@pytest.mark.asyncio
async def test_generic_failure_keeps_resume_params_with_existing_ws(monkeypatch):
    calls, sleeps = await _connect_after_poll_failure(monkeypatch, asyncio.TimeoutError())

    assert calls[0] == INITIAL_PARAMS
    assert calls[1] == {
        'initial': False,
        'shard_id': None,
        'sequence': 7,
        'gateway': 'wss://gateway.example',
        'resume': True,
        'session': 'session-id',
    }
    assert len(sleeps) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize('errno_value', [54, 10054])
async def test_connection_reset_keeps_immediate_resume_with_existing_ws(monkeypatch, errno_value):
    calls, sleeps = await _connect_after_poll_failure(monkeypatch, OSError(errno_value, 'connection reset by peer'))

    assert calls[0] == INITIAL_PARAMS
    assert calls[1] == {
        'initial': False,
        'shard_id': None,
        'sequence': 7,
        'gateway': 'wss://gateway.example',
        'resume': True,
        'session': 'session-id',
    }
    assert sleeps == []
