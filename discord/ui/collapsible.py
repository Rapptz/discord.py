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

from typing import TYPE_CHECKING, Any, Generator, List, Literal, Optional, TypeVar

from .item import Item
from .collapsible_item import CollapsibleItem
from ..enums import ComponentType
from ..utils import get as _utils_get

if TYPE_CHECKING:
    from typing_extensions import Self

    from ..components import CollapsibleComponent
    from ..types.components import CollapsibleComponent as CollapsibleComponentPayload
    from .view import LayoutView
    from .dynamic import DynamicItem

V = TypeVar('V', bound='LayoutView', covariant=True)

__all__ = ('Collapsible',)


class Collapsible(Item[V]):
    r"""Represents a UI collapsible.

    Can contain up to 10 :class:`.CollapsibleItem`\s.

    This can only be used in a :class:`.LayoutView` or :class:`discord.ui.Container`.

    .. versionadded:: 2.8

    Parameters
    ----------
    \*items: :class:`.CollapsibleItem`
        The initial items of this collapsible.
    id: Optional[:class:`int`]
        The ID of this component. This must be unique across the view.
    """

    __item_repr_attributes__ = (
        'items',
        'id',
    )

    def __init__(
        self,
        *items: CollapsibleItem[V],
        id: Optional[int] = None,
    ) -> None:
        super().__init__()
        self.id = id
        self._items: List[CollapsibleItem[V]] = []
        for item in items:
            self.add_item(item)

    def __repr__(self) -> str:
        return f'<{self.__class__.__name__} items={len(self._items)}>'

    @property
    def _total_count(self) -> int:
        # 1 for self and all children
        return 1 + len(tuple(self.walk_children()))

    @property
    def items(self) -> List[CollapsibleItem[V]]:
        """List[:class:`.CollapsibleItem`]: The items in this collapsible."""
        return self._items.copy()

    @items.setter
    def items(self, value: List[CollapsibleItem[V]]) -> None:
        if len(value) > 10:
            raise ValueError('collapsible only accepts up to 10 items')

        if not all(isinstance(item, CollapsibleItem) for item in value):
            raise TypeError('all items must be CollapsibleItem instances')

        old_count = len(tuple(self.walk_children()))
        new_count = sum(item._total_count for item in value)
        if self._view:
            self._view._add_count(new_count - old_count)

        for old in self._items:
            old._update_view(None)
            old._update_parent(None)

        self._items = list(value)
        for item in self._items:
            item._update_parent(self)
            item._update_view(self._view)

    def copy(self) -> Collapsible[V]:
        new = self.__class__(id=self.id)
        new._parent = self._parent
        new._items = [item.copy() for item in self._items]
        for item in new._items:
            item._update_parent(new)
        new._update_view(self.view)
        return new

    def to_component_dict(self) -> CollapsibleComponentPayload:
        base: CollapsibleComponentPayload = {
            'type': self.type.value,
            'items': [item.to_dict() for item in self._items],
        }
        if self.id is not None:
            base['id'] = self.id
        return base

    def _has_children(self) -> bool:
        return True

    def _is_v2(self) -> bool:
        return True

    def _update_view(self, view: Optional[V]) -> None:
        self._view = view
        for item in self._items:
            item._update_view(view)

    def _swap_item(self, base: Item[Any], new: DynamicItem[Any], custom_id: str) -> None:
        for item in self._items:
            if base in item._children:
                item._swap_item(base, new, custom_id)
                return
        raise ValueError

    def walk_children(self) -> Generator[Item[V], None, None]:
        """An iterator that recursively walks through all the children of this collapsible
        and its children, if applicable.

        Yields
        ------
        :class:`Item`
            An item in the collapsible.
        """
        for item in self._items:
            yield from item.walk_children()

    def content_length(self) -> int:
        """:class:`int`: Returns the total length of all text content in this collapsible."""
        from .text_display import TextDisplay

        return sum(len(item.content) for item in self.walk_children() if isinstance(item, TextDisplay))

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

    def add_item(
        self,
        item: CollapsibleItem[V],
    ) -> Self:
        """Adds an item to this collapsible.

        This function returns the class instance to allow for fluent-style
        chaining.

        Parameters
        ----------
        item: :class:`.CollapsibleItem`
            The item to add to the collapsible.

        Raises
        ------
        TypeError
            A :class:`.CollapsibleItem` was not passed.
        ValueError
            Maximum number of items has been exceeded (10).
        """
        if not isinstance(item, CollapsibleItem):
            raise TypeError(f'expected CollapsibleItem not {item.__class__.__name__}')

        if len(self._items) >= 10:
            raise ValueError('collapsible only accepts up to 10 items')

        if self._view:
            self._view._add_count(item._total_count)

        item._update_parent(self)
        item._update_view(self._view)
        self._items.append(item)
        return self

    def remove_item(self, item: CollapsibleItem[Any]) -> Self:
        """Removes an item from the collapsible.

        This function returns the class instance to allow for fluent-style
        chaining.

        Parameters
        ----------
        item: :class:`.CollapsibleItem`
            The item to remove from the collapsible.
        """
        try:
            self._items.remove(item)
        except ValueError:
            pass
        else:
            if self._view:
                self._view._add_count(-item._total_count)
            item._update_view(None)
            item._update_parent(None)
        return self

    def clear_items(self) -> Self:
        """Removes all items from the collapsible.

        This function returns the class instance to allow for fluent-style
        chaining.
        """
        if self._view:
            self._view._add_count(-len(tuple(self.walk_children())))
        for item in self._items:
            item._update_view(None)
            item._update_parent(None)
        self._items.clear()
        return self

    @property
    def type(self) -> Literal[ComponentType.collapsible]:
        return ComponentType.collapsible

    @classmethod
    def from_component(cls, component: CollapsibleComponent) -> Self:
        self = cls(id=component.id)
        self._items = [CollapsibleItem.from_component(item, self) for item in component.items]
        return self
