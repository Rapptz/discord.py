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

import copy
import os
from typing import TYPE_CHECKING, Callable, Literal, Optional, TypeVar, Union

from ...components import OverflowMenuActionItemComponent
from ...emoji import Emoji, PartialEmoji
from ...enums import ComponentType, OverflowMenuActionItemStyle
from ...partial_emoji import _EmojiTag
from ...utils import _iscoroutinefunction
from ..item import ContainedItemCallbackType, Item, _ItemCallback

if TYPE_CHECKING:
    from typing_extensions import Self

    from ...types.components import OverflowMenuActionItem as OverflowMenuActionItemPayload
    from ..action_row import ActionRow
    from ..container import Container
    from ..view import LayoutView
    from .group import OverflowMenuGroup
    from .menu import OverflowMenu


S = TypeVar('S', bound='Union[ActionRow, Container, LayoutView, OverflowMenu, OverflowMenuGroup]', covariant=True)
V = TypeVar('V', bound='LayoutView', covariant=True)


__all__ = ('OverflowMenuActionItem', 'action_item')


class OverflowMenuActionItem(Item[V]):
    """Represents an item in an overflow menu.

    .. versionadded:: 2.8

    Parameters
    -----------
    label: :class:`str`
        The label of the action item.
        Can only be up to 80 characters.
    id: Optional[:class:`int`]
        The ID of the action item. This must be unique across the view.
    custom_id: Optional[:class:`str`]
        The custom ID of the action item.
        Can only be up to 100 characters.
    style: :class:`OverflowMenuActionItemStyle`
        The style of the action item.
    description: Optional[:class:`str`]
        The description of the action item.
        Can only be up to 100 characters.
    url: Optional[:class:`str`]
        The URL of the action item.
    emoji: Optional[Union[:class:`str`, :class:`Emoji`, :class:`PartialEmoji`]]
        The emoji of the action item.
    disabled: :class:`bool`
        Whether the action item is disabled or not. Defaults to ``False``.
    """

    __slots__ = (
        '_provided_custom_id',
        '_underlying',
    )

    def __init__(
        self,
        *,
        label: str,
        style: OverflowMenuActionItemStyle = OverflowMenuActionItemStyle.default,
        id: Optional[int] = None,
        custom_id: Optional[str] = None,
        description: Optional[str] = None,
        url: Optional[str] = None,
        emoji: Optional[Union[str, Emoji, PartialEmoji]] = None,
        disabled: bool = False,
    ) -> None:
        super().__init__()
        if custom_id is not None and url is not None:
            raise TypeError('cannot mix both url and custom_id')

        requires_custom_id = url is None
        self._provided_custom_id = custom_id is not None
        if requires_custom_id and custom_id is None:
            custom_id = os.urandom(16).hex()

        if custom_id is not None and not isinstance(custom_id, str):
            raise TypeError(f'expected custom_id to be str or None not {custom_id.__class__.__name__}')

        if url is not None:
            style = OverflowMenuActionItemStyle.link

        if emoji is not None:
            if isinstance(emoji, str):
                emoji = PartialEmoji.from_str(emoji)
            elif isinstance(emoji, _EmojiTag):
                emoji = emoji._to_partial()
            else:
                raise TypeError(f'expected emoji to be str, Emoji, PartialEmoji, or None not {emoji.__class__.__name__}')

        self._underlying = OverflowMenuActionItemComponent._raw_construct(
            custom_id=custom_id,
            url=url,
            label=label,
            style=style,
            emoji=emoji,
            id=id,
            description=description,
            disabled=disabled,
        )

    @property
    def id(self) -> Optional[int]:
        """Optional[:class:`int`]: The ID of the action item."""
        return self._underlying.id

    @id.setter
    def id(self, value: Optional[int]) -> None:
        self._underlying.id = value

    @property
    def style(self) -> OverflowMenuActionItemStyle:
        """:class:`discord.OverflowMenuActionItemStyle`: The style of the action item."""
        return self._underlying.style

    @style.setter
    def style(self, value: OverflowMenuActionItemStyle) -> None:
        if not isinstance(value, OverflowMenuActionItemStyle):
            raise TypeError(f'expected style to be OverflowMenuActionItemStyle not {value.__class__.__name__}')

        self._underlying.style = value

    @property
    def custom_id(self) -> Optional[str]:
        """Optional[:class:`str`]: The ID of the action item that gets received during an interaction.

        If this action item is for a URL, it does not have a custom ID.
        """
        return self._underlying.custom_id

    @custom_id.setter
    def custom_id(self, value: Optional[str]) -> None:
        if value is not None and not isinstance(value, str):
            raise TypeError(f'expected custom_id to be str or None not {value.__class__.__name__}')

        self._underlying.custom_id = value
        self._provided_custom_id = value is not None

    @property
    def url(self) -> Optional[str]:
        """Optional[:class:`str`]: The URL this action item sends you to."""
        return self._underlying.url

    @url.setter
    def url(self, value: Optional[str]) -> None:
        if value is not None and not isinstance(value, str):
            raise TypeError(f'expected url to be str or None not {value.__class__.__name__}')

        if value is not None and self.style is not OverflowMenuActionItemStyle.link:
            raise ValueError('cannot set url on a non-link action item')

        self._underlying.url = value

    @property
    def disabled(self) -> bool:
        """:class:`bool`: Whether the action item is disabled or not."""
        return self._underlying.disabled

    @disabled.setter
    def disabled(self, value: bool) -> None:
        self._underlying.disabled = bool(value)

    @property
    def label(self) -> Optional[str]:
        """Optional[:class:`str`]: The label of the action item, if available."""
        return self._underlying.label

    @label.setter
    def label(self, value: str) -> None:
        self._underlying.label = value

    @property
    def description(self) -> Optional[str]:
        """Optional[:class:`str`]: The description of the action item, if available."""
        return self._underlying.description

    @description.setter
    def description(self, description: Optional[str]) -> None:
        self._underlying.description = description

    @property
    def emoji(self) -> Optional[PartialEmoji]:
        """Optional[:class:`.PartialEmoji`]: The emoji of the action item, if available."""
        return self._underlying.emoji

    @emoji.setter
    def emoji(self, value: Optional[Union[str, Emoji, PartialEmoji]]) -> None:
        if value is not None:
            if isinstance(value, str):
                self._underlying.emoji = PartialEmoji.from_str(value)
            elif isinstance(value, _EmojiTag):
                self._underlying.emoji = value._to_partial()
            else:
                raise TypeError(f'expected emoji to be str, Emoji, PartialEmoji, or None not {value.__class__.__name__}')
        else:
            self._underlying.emoji = None

    @property
    def parent(self) -> OverflowMenuGroup[V]:
        return self._parent  # type: ignore

    @classmethod
    def from_component(cls, component: OverflowMenuActionItemComponent) -> Self:
        self = cls(
            label=component.label,
            style=component.style,
            id=component.id,
            custom_id=component.custom_id,
            description=component.description,
            url=component.url,
            emoji=component.emoji,
            disabled=component.disabled,
        )
        self._underlying = component
        return self

    @property
    def type(self) -> Literal[ComponentType.overflow_menu_action_item]:
        return self._underlying.type

    def to_component_dict(self) -> OverflowMenuActionItemPayload:
        return self._underlying.to_dict()

    def is_dispatchable(self) -> bool:
        return self.custom_id is not None

    def is_persistent(self) -> bool:
        if self.style is OverflowMenuActionItemStyle.link:
            return self.url is not None
        return super().is_persistent()

    def _refresh_component(self, component: OverflowMenuActionItemComponent) -> None:
        self._underlying = component

    def copy(self) -> Self:
        new = copy.copy(self)
        custom_id = self.custom_id

        if (
            self.custom_id is not None
            and not self._provided_custom_id
            and self.style is not OverflowMenuActionItemStyle.link
        ):
            custom_id = os.urandom(16).hex()

        new._underlying = OverflowMenuActionItemComponent._raw_construct(
            custom_id=custom_id,
            url=self.url,
            label=self.label,
            style=self.style,
            emoji=self.emoji,
            id=self.id,
            description=self._underlying.description,
            disabled=self.disabled,
        )
        if isinstance(new.callback, _ItemCallback):
            new.callback = copy.copy(new.callback)
            new.callback.item = new
        new._update_view(self.view)
        return new

    def __deepcopy__(self, memo) -> Self:
        return self.copy()


def action_item(
    *,
    label: str,
    custom_id: Optional[str] = None,
    disabled: bool = False,
    style: OverflowMenuActionItemStyle = OverflowMenuActionItemStyle.default,
    emoji: Optional[Union[str, Emoji, PartialEmoji]] = None,
    id: Optional[int] = None,
    description: Optional[str] = None,
) -> Callable[[ContainedItemCallbackType[S, OverflowMenuActionItem[V]]], OverflowMenuActionItem[V]]:
    """A decorator that attaches an action item to an overflow menu group.

    This is used in a :class:`discord.ui.OverflowMenuGroup` subclass.

    The function being decorated should have three parameters, ``self`` representing
    the :class:`discord.ui.OverflowMenuGroup`, the :class:`discord.Interaction` you receive and
    the :class:`discord.ui.OverflowMenuActionItem` being pressed.

    .. note::

        Action items with an URL cannot be created with this function.
        Consider creating a :class:`OverflowMenuActionItem` manually instead.
        This is because these action items cannot have a callback
        associated with them since Discord does not do any processing
        with them.

    Parameters
    ------------
    label: Optional[:class:`str`]
        The label of the action item, if any.
        Can only be up to 80 characters.
    custom_id: Optional[:class:`str`]
        The ID of the action item that gets received during an interaction.
        It is recommended not to set this parameter to prevent conflicts.
        Can only be up to 100 characters.
    style: :class:`~discord.OverflowMenuActionItemStyle`
        The style of the action item. Defaults to :attr:`~discord.OverflowMenuActionItemStyle.default`.
    disabled: :class:`bool`
        Whether the action item is disabled or not. Defaults to ``False``.
    emoji: Optional[Union[:class:`str`, :class:`.Emoji`, :class:`.PartialEmoji`]]
        The emoji of the action item. This can be in string form or a :class:`.PartialEmoji`
        or a full :class:`.Emoji`.
    id: Optional[:class:`int`]
        The ID of this component. This must be unique across the view.
    description: Optional[:class:`str`]
        The description of the action item, if any.
        Can only be up to 100 characters.
    """

    def decorator(
        func: ContainedItemCallbackType[S, OverflowMenuActionItem[V]],
    ) -> ContainedItemCallbackType[S, OverflowMenuActionItem[V]]:
        if not _iscoroutinefunction(func):
            raise TypeError('action item function must be a coroutine function')

        func.__discord_ui_model_type__ = OverflowMenuActionItem
        func.__discord_ui_model_kwargs__ = {
            'style': style,
            'custom_id': custom_id,
            'url': None,
            'disabled': disabled,
            'label': label,
            'emoji': emoji,
            'id': id,
            'description': description,
        }
        return func

    return decorator  # type: ignore
