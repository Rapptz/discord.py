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

from io import BytesIO

import aiohttp
import discord
import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from discord.http import handle_message_parameters
from discord.webhook.async_ import interaction_message_response_params


def make_file(index: int) -> discord.File:
    return discord.File(BytesIO(b'test'), filename=f'test-{index}.txt')


def make_server() -> TestServer:
    async def get_current_user(request: web.Request) -> web.Response:
        if request.headers.get('Authorization') != 'Bot token':
            return web.json_response({'message': '401: Unauthorized'}, status=401)
        return web.json_response({'id': '1'})

    app = web.Application()
    app.router.add_get('/users/@me', get_current_user)
    return TestServer(app)


@pytest.mark.asyncio
async def test_client_can_login_again_after_clear(monkeypatch):
    client = discord.Client(intents=discord.Intents.none())
    connectors = []

    async with make_server() as server:
        monkeypatch.setattr(discord.http.Route, 'BASE', str(server.make_url('')).rstrip('/'))

        for _ in range(3):
            async with client:
                await client.http.static_login('token')
                connectors.append(client.http.connector)

            client.clear()
            assert client.http.connector is discord.utils.MISSING

    assert len(set(connectors)) == 3
    assert all(connector.closed for connector in connectors)


@pytest.mark.asyncio
async def test_client_can_login_after_failed_login_and_clear(monkeypatch):
    client = discord.Client(intents=discord.Intents.none())

    async with make_server() as server:
        monkeypatch.setattr(discord.http.Route, 'BASE', str(server.make_url('')).rstrip('/'))

        async with client:
            with pytest.raises(discord.LoginFailure):
                await client.http.static_login('bad-token')
            failed_connector = client.http.connector

        client.clear()
        assert client.http.connector is discord.utils.MISSING

        async with client:
            await client.http.static_login('token')
            relogged_connector = client.http.connector

    assert failed_connector.closed
    assert relogged_connector.closed
    assert relogged_connector is not failed_connector


@pytest.mark.asyncio
@pytest.mark.parametrize('assign_after_init', [False, True])
async def test_client_clear_keeps_custom_connector(monkeypatch, assign_after_init):
    async with make_server() as server:
        monkeypatch.setattr(discord.http.Route, 'BASE', str(server.make_url('')).rstrip('/'))
        connector = aiohttp.TCPConnector(limit=1)
        if assign_after_init:
            client = discord.Client(intents=discord.Intents.none())
            client.http.connector = connector
        else:
            client = discord.Client(intents=discord.Intents.none(), connector=connector)

        async with client:
            await client.http.static_login('token')

        client.clear()

    assert connector.closed
    assert client.http.connector is connector


def test_handle_message_parameters_rejects_too_many_files():
    files = [make_file(index) for index in range(11)]

    with pytest.raises(ValueError, match='files has a maximum of 10 elements'):
        handle_message_parameters(content='test', files=files)


def test_interaction_message_response_params_rejects_too_many_files():
    files = [make_file(index) for index in range(11)]

    with pytest.raises(ValueError, match='files has a maximum of 10 elements'):
        interaction_message_response_params(type=4, content='test', files=files)


