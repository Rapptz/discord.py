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

from typing import (
    TYPE_CHECKING,
    Any,
    Dict,
    Generator,
    Generic,
    List,
    Optional,
    TypeVar,
)

from .item import Item
from .view import _component_to_item, LayoutView
from ..utils import get as _utils_get

if TYPE_CHECKING:
    from typing_extensions import Self

    from ..components import CollapsibleItem as APICollapsibleItem
    from ..types.components import CollapsibleItem as CollapsibleItemPayload
    from .collapsible import Collapsible
    from .dynamic import DynamicItem

V = TypeVar('V', bound='LayoutView', covariant=True)

__all__ = ('CollapsibleItem',)


class CollapsibleItem(Generic[V]):
    r"""Represents an item that can be used in a :class:`.Collapsible`.

    This can only be used in a :class:`.Collapsible` and can contain
    :class:`ActionRow`\s, :class:`Section`\s, :class:`TextDisplay`\s,
    :class:`MediaGallery`\s, :class:`File`\s, and :class:`Separator`\s in it.

    .. versionadded:: 2.8

    Parameters
    ----------
    \*children: :class:`Item`
        The initial children of this item.
    label: :class:`str`
        The label of this item. Must be between 1 and 100 characters.
    description: Optional[:class:`str`]
        The description of this item. Up to 100 characters.
    expanded: :class:`bool`
        Whether this item is expanded by default. Defaults to ``False``.
    """

    def __init__(
        self,
        *children: Item[V],
        label: str,
        description: Optional[str] = None,
        expanded: bool = False,
    ) -> None:
        self._parent: Optional[Collapsible[V]] = None
        self._children: List[Item[V]] = []
        for child in children:
            self.add_item(child)

        self.label: str = label
        self.description: Optional[str] = description
        self.expanded: bool = expanded

    def __repr__(self) -> str:
        return (
            f'<{self.__class__.__name__} label={self.label!r} description={self.description!r} '
            f'expanded={self.expanded!r} children={len(self._children)}>'
        )

    @property
    def parent(self) -> Optional[Collapsible[V]]:
        """Optional[:class:`.Collapsible`]: The collapsible that owns this item, if attached."""
        return self._parent

    @property
    def view(self) -> Optional[V]:
        """Optional[:class:`LayoutView`]: The underlying view for this collapsible item."""
        return self._parent.view if self._parent else None

    @property
    def children(self) -> List[Item[V]]:
        """List[:class:`Item`]: The children of this collapsible item."""
        return self._children.copy()

    @property
    def _total_count(self) -> int:
        return len(tuple(self.walk_children()))

    def _update_view(self, view: Optional[V]) -> None:
        for child in self._children:
            child._update_view(view)

    def _update_parent(self, parent: Optional[Collapsible[V]]) -> None:
        self._parent = parent
        for child in self._children:
            child._parent = parent

    def _swap_item(self, base: Item[Any], new: DynamicItem[Any], custom_id: str) -> None:
        child_index = self._children.index(base)
        self._children[child_index] = new  # type: ignore
        base._detach_view()
        new._update_view(self.view)
        new._parent = self._parent

    def copy(self) -> CollapsibleItem[V]:
        new = self.__class__(
            label=self.label,
            description=self.description,
            expanded=self.expanded,
        )
        new._parent = self._parent
        new._children = [child.copy() for child in self._children]
        for child in new._children:
            child._parent = new._parent
        new._update_view(self.view)
        return new

    def to_components(self) -> List[Dict[str, Any]]:
        return [i.to_component_dict() for i in self._children]

    def to_dict(self) -> CollapsibleItemPayload:
        base: CollapsibleItemPayload = {
            'label': self.label,
            'expanded': self.expanded,
            'components': self.to_components(),  # type: ignore
        }
        if self.description:
            base['description'] = self.description
        return base

    @classmethod
    def from_component(cls, component: APICollapsibleItem, parent: Optional[Collapsible[V]] = None) -> Self:
        self = cls(
            label=component.label,
            description=component.description,
            expanded=component.expanded,
        )
        self._parent = parent
        self._children = [_component_to_item(cmp, parent) for cmp in component.children]
        return self

    def walk_children(self) -> Generator[Item[V], None, None]:
        """An iterator that recursively walks through all the children of this collapsible item
        and its children, if applicable.

        Yields
        ------
        :class:`Item`
            An item in the collapsible item.
        """
        for child in self.children:
            yield child

            if child._has_children():
                yield from child.walk_children()  # type: ignore

    def content_length(self) -> int:
        """:class:`int`: Returns the total length of all text content in this collapsible item."""
        from .text_display import TextDisplay

        return sum(len(item.content) for item in self.walk_children() if isinstance(item, TextDisplay))

    def add_item(self, item: Item[Any]) -> Self:
        """Adds an item to this collapsible item.

        This function returns the class instance to allow for fluent-style
        chaining.

        Parameters
        ----------
        item: :class:`Item`
            The item to append.

        Raises
        ------
        TypeError
            An :class:`Item` was not passed.
        ValueError
            Maximum number of children has been exceeded (40) for the entire view.
        """
        if not isinstance(item, Item):
            raise TypeError(f'expected Item not {item.__class__.__name__}')

        view = self.view
        if view:
            view._add_count(item._total_count)

        self._children.append(item)
        item._update_view(view)
        item._parent = self._parent
        return self

    def remove_item(self, item: Item[Any]) -> Self:
        """Removes an item from this collapsible item.

        This function returns the class instance to allow for fluent-style
        chaining.

        Parameters
        ----------
        item: :class:`Item`
            The item to remove from the collapsible item.
        """
        try:
            self._children.remove(item)
        except ValueError:
            pass
        else:
            view = self.view
            if view:
                view._add_count(-item._total_count)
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

    def clear_items(self) -> Self:
        """Removes all the items from this collapsible item.

        This function returns the class instance to allow for fluent-style
        chaining.
        """
        view = self.view
        if view:
            view._add_count(-self._total_count)
        for item in self._children:
            item._detach_view()
        self._children.clear()
        return self
