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
from typing import TYPE_CHECKING, Any, Callable, Dict, Generator, List, Optional, TypeVar, Union

from ...enums import ComponentType, OverflowMenuActionItemStyle
from ...utils import get as _utils_get, MISSING
from ..item import Item, _ItemCallback
from .action_item import OverflowMenuActionItem, action_item as _action_item

if TYPE_CHECKING:
    from typing_extensions import Self

    from ...components import OverflowMenuGroup as OverflowMenuGroupComponent
    from ...emoji import Emoji, PartialEmoji
    from ..action_row import ActionRow
    from ..container import Container
    from ..dynamic import DynamicItem
    from ..item import ContainedItemCallbackType
    from ..view import LayoutView
    from .menu import OverflowMenu


S = TypeVar('S', bound='Union[ActionRow, Container, LayoutView, OverflowMenu, OverflowMenuGroup]', covariant=True)
V = TypeVar('V', bound='LayoutView', covariant=True)

__all__ = ('OverflowMenuGroup',)


class OverflowMenuGroup(Item[V]):
    """Represents an overflow menu group that can be added to :class:`discord.ui.OverflowMenu`.

    Use :func:`discord.ui.action_item` to declare callbacks in a group subclass.

    .. versionadded:: 2.8

    Parameters
    ------------
    *children: :class:`OverflowMenuActionItem`
        The actions to add to the group.
        Can only be up to 8.
    label: Optional[:class:`str`]
        An optional label for the group.
        Can only be up to 80 characters.

        This can also be set by subclassing
        and using the ``label`` keyword argument in the class definition.
    """

    __overflow_menu_group_label__: Optional[str] = None
    __overflow_menu_group_children_items__ = {}

    def __init__(
        self,
        *children: Item[V],
        label: Optional[str] = MISSING,
    ) -> None:
        super().__init__()
        self.label = self.__overflow_menu_group_label__ if label is MISSING else label
        self._children: List[Item[V]] = self._init_children()
        for child in children:
            self.add_item(child)

        if len(self._children) > 8:
            raise ValueError(f'{self.__class__.__name__} cannot have more than 8 action items')

    def __init_subclass__(cls, *, label: Optional[str] = MISSING) -> None:
        super().__init_subclass__()
        if label is not MISSING:
            cls.__overflow_menu_group_label__ = label

        children: Dict[str, ContainedItemCallbackType[Self, Any]] = {}
        for base in reversed(cls.__mro__):
            for name, member in base.__dict__.items():
                if hasattr(member, '__discord_ui_model_type__'):
                    children[name] = member

        if len(children) > 8:
            raise TypeError(f'{cls.__name__} cannot have more than 8 action items')

        cls.__overflow_menu_group_children_items__ = list(children.values())

    def __repr__(self) -> str:
        return f'<{self.__class__.__name__} children={len(self._children)}>'

    def _init_children(self) -> List[Item[Any]]:
        children = []

        for func in self.__overflow_menu_group_children_items__:
            item: Item = func.__discord_ui_model_type__(**func.__discord_ui_model_kwargs__)
            item.callback = _ItemCallback(func, self, item)  # type: ignore
            item._parent = self
            setattr(self, func.__name__, item)
            children.append(item)
        return children

    def _update_view(self, view) -> None:
        self._view = view
        for child in self._children:
            child._view = view

    def copy(self) -> Self:
        new = copy.copy(self)
        children = []
        for child in new._children:
            newch = child.copy()
            newch._parent = new
            if isinstance(newch.callback, _ItemCallback) and newch.callback.parent is self:
                newch.callback.parent = new
                name = newch.callback.callback.__name__
                if getattr(self, name, None) is child:
                    setattr(new, name, newch)
            children.append(newch)
        new._children = children
        new._parent = self._parent
        new._update_view(self.view)
        return new

    def __deepcopy__(self, memo) -> Self:
        return self.copy()

    def _has_children(self):
        return True

    def _is_v2(self) -> bool:
        return True

    def _swap_item(self, base: Item, new: DynamicItem, custom_id: str) -> None:
        child_index = self._children.index(base)
        self._children[child_index] = new  # type: ignore
        base._detach_view()
        new._update_view(self.view)
        new._parent = self

    @property
    def _total_count(self) -> int:
        return len(self._children)

    @property
    def children(self) -> list[Item[Any]]:
        """List[:class:`Item`]: The children in this overflow menu group."""
        return self._children.copy()

    def add_item(self, item: Item[Any], /) -> Self:
        """Adds an item to this overflow menu group.

        Parameters
        -----------
        item: :class:`Item`
            The item to add to this group.

        Raises
        ------
        TypeError
            An :class:`Item` was not passed.
        ValueError
            Maximum number of items (8) has been exceeded, or the overflow menu this
            group is in would have more than 8 action items in total, or (40) for the entire view.
        """
        if not isinstance(item, Item):
            raise TypeError(f'expected Item not {item.__class__.__name__}')

        if len(self._children) >= 8:
            raise ValueError(f'{self.__class__.__name__} cannot have more than 8 action items')

        # the 8 action limit is per menu, across all of its groups
        menu = self._parent
        if menu is not None and getattr(menu, 'type', None) is ComponentType.overflow_menu:
            if menu._action_count + item._total_count > 8:  # type: ignore # it's an OverflowMenu
                raise ValueError(f'{menu.__class__.__name__} cannot have more than 8 action items in total')

        if self._view:
            self._view._add_count(item._total_count)

        item._update_view(self.view)
        item._parent = self
        self._children.append(item)
        return self

    def remove_item(self, item: Item[V], /) -> Self:
        """Removes an item from this overflow menu group.

        Parameters
        -----------
        action_item: :class:'Item`
            The item to remove from this group.
        """
        try:
            self._children.remove(item)
        except ValueError:
            pass
        else:
            if self._view:
                self._view._add_count(-item._total_count)
            item._detach_view()

        return self

    def find_item(self, id: int, /) -> Optional[Item[V]]:
        """Gets an item with :attr:`Item.id` set as ``id``, or ``None`` if
        not found.

        .. warning::

            This is **not the same** as ``custom_id``.

        Parameters
        ----------
        id: :class:`int`
            The ID of the component.

        Returns
        -------
        Optional[:class:`Item`]
            The item found, or ``None``.
        """
        return _utils_get(self.walk_children(), id=id)

    def walk_children(self) -> Generator[Item[V], None, None]:
        """Walks through all the action items in this overflow menu group.

        .. note::
            This will yield all children of this group, but not the group itself.

        Yields
        -------
        :class:`Item`
            The chikdren in this overflow menu group.
        """
        yield from self._children

    def clear_items(self) -> Self:
        """Removes all items from the overflow menu group

        This function returns the class instance to allow for fluent-style
        chaining.
        """
        if self._view:
            self._view._add_count(-self._total_count)
        for item in self._children:
            item._detach_view()
        self._children.clear()
        return self

    def to_component_dict(self) -> Dict[str, Any]:
        return {'label': self.label, 'components': [c.to_component_dict() for c in self._children]}

    @classmethod
    def from_component(cls, component: OverflowMenuGroupComponent) -> OverflowMenuGroup:
        from ..view import _component_to_item

        self = cls(label=component.label)
        for cmp in component.children:
            self.add_item(_component_to_item(cmp, self))

        return self

    def action_item(
        self,
        *,
        label: str,
        custom_id: Optional[str] = None,
        disabled: bool = False,
        style: OverflowMenuActionItemStyle = OverflowMenuActionItemStyle.default,
        emoji: Optional[Union[str, Emoji, PartialEmoji]] = None,
        id: Optional[int] = None,
        description: Optional[str] = None,
    ) -> Callable[[ContainedItemCallbackType[S, OverflowMenuActionItem[V]]], OverflowMenuActionItem[V]]:
        """A decorator that attaches an action item to this group.

        This is used in a :class:`discord.ui.OverflowMenu` subclass that has this
        group as a class attribute.

        The function being decorated should have three parameters, ``self`` representing
        the :class:`discord.ui.OverflowMenu`, the :class:`discord.Interaction` you receive and
        the :class:`discord.ui.OverflowMenuActionItem` being used.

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
            ret = _action_item(
                label=label,
                custom_id=custom_id,
                disabled=disabled,
                style=style,
                emoji=emoji,
                id=id,
                description=description,
            )(func)
            ret.__discord_ui_parent__ = self  # type: ignore
            return ret  # type: ignore

        return decorator  # type: ignore
