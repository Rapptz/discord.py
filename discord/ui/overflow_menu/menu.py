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
from typing import TYPE_CHECKING, Any, Dict, Iterator, List, Literal, Optional, TypeVar

from ...components import OverflowMenuComponent
from ...enums import ComponentType
from ..item import ContainedItemCallbackType, Item, _ItemCallback
from .group import OverflowMenuGroup

if TYPE_CHECKING:
    from typing_extensions import Self

    from ..dynamic import DynamicItem
    from ..view import LayoutView

V = TypeVar('V', bound='LayoutView', covariant=True)


__all__ = ('OverflowMenu',)


class OverflowMenu(Item[V]):
    """An overflow menu for a :class:`LayoutView`.

    An overflow menu holds up to eight :class:`OverflowMenuGroup` instances,
    with up to eight action items in total across all of its groups.
    It can be placed in an :class:`ActionRow` or used as a :class:`Section` accessory.

    .. versionadded:: 2.8

    Parameters
    ------------
    *groups: :class:`OverflowMenuGroup`
        The groups to add to the menu.
        Can only be up to 8 groups, with up to 8 action items in total.
    id: Optional[:class:`int`]
        The ID of this component, unique within the view.
    """

    __overflow_menu_groups__: Dict[str, OverflowMenuGroup[Any]] = {}
    __overflow_menu_callback_items__: Dict[str, ContainedItemCallbackType[Any, Any]] = {}

    def __init__(
        self,
        *groups: OverflowMenuGroup,
        id: Optional[int] = None,
    ) -> None:
        super().__init__()
        self._id = id
        self._groups: List[OverflowMenuGroup[V]] = self._init_groups()

        for child in groups:
            self.add_item(child)

        if len(self._groups) > 8:
            raise ValueError(f'{self.__class__.__name__} cannot have more than 8 groups')

        if self._action_count > 8:
            raise ValueError(f'{self.__class__.__name__} cannot have more than 8 action items in total')

        self.id = id

    def __init_subclass__(cls) -> None:
        super().__init_subclass__()

        groups: Dict[str, OverflowMenuGroup[V]] = {}
        callbacks: Dict[str, ContainedItemCallbackType[Any, Any]] = {}
        for base in reversed(cls.__mro__):
            for name, member in base.__dict__.items():
                if isinstance(member, OverflowMenuGroup):
                    groups[name] = member
                elif hasattr(member, '__discord_ui_model_type__') and getattr(member, '__discord_ui_parent__', None):
                    callbacks[name] = member

        if len(groups) > 8:
            raise TypeError(f'{cls.__name__} cannot have more than 8 groups')

        if sum(group._total_count for group in groups.values()) + len(callbacks) > 8:
            raise TypeError(f'{cls.__name__} cannot have more than 8 action items in total')

        group_values = list(groups.values())
        for name, func in callbacks.items():
            if not any(func.__discord_ui_parent__ is group for group in group_values):
                raise TypeError(f'the parent group of {name} is not a group of {cls.__name__}')

        cls.__overflow_menu_groups__ = groups
        cls.__overflow_menu_callback_items__ = callbacks

    def __repr__(self) -> str:
        return f'<{self.__class__.__name__} groups={len(self._groups)}>'

    def _init_groups(self) -> List[OverflowMenuGroup[Any]]:
        groups = self._groups = []
        copies: Dict[int, OverflowMenuGroup[Any]] = {}

        for name, raw in self.__overflow_menu_groups__.items():
            group = raw.copy()
            group._parent = self
            setattr(self, name, group)
            groups.append(group)
            copies[id(raw)] = group

        for name, func in self.__overflow_menu_callback_items__.items():
            item: Item = func.__discord_ui_model_type__(**func.__discord_ui_model_kwargs__)
            item.callback = _ItemCallback(func, self, item)  # type: ignore
            setattr(self, name, item)
            copies[id(func.__discord_ui_parent__)].add_item(item)

        return groups

    def _update_view(self, view) -> None:
        self._view = view
        for child in self._groups:
            child._update_view(view)

    def copy(self) -> Self:
        new = copy.copy(self)
        children = []
        # old item id -> its copy, used to rebind attributes and menu-bound callbacks
        copies: Dict[int, Item[Any]] = {}
        for child in new._groups:
            newch = child.copy()
            newch._parent = new
            copies[id(child)] = newch
            for old_item, new_item in zip(child._children, newch._children):
                copies[id(old_item)] = new_item
                if isinstance(new_item.callback, _ItemCallback) and new_item.callback.parent is self:
                    new_item.callback.parent = new

            children.append(newch)
        new._groups = children

        for name, value in list(vars(new).items()):
            if id(value) in copies and value is not None:
                setattr(new, name, copies[id(value)])
        new._parent = self._parent
        new._update_view(self.view)
        return new

    def __deepcopy__(self, memo) -> Self:
        return self.copy()

    def _has_children(self):
        return True

    def _is_v2(self) -> bool:
        return True

    def _swap_item(self, base: OverflowMenuGroup, new: DynamicItem, custom_id: str) -> None:
        child_index = self._groups.index(base)
        self._groups[child_index] = new  # type: ignore
        base._detach_view()
        new._update_view(self.view)
        new._parent = self

    @property
    def _total_count(self) -> int:
        return 1 + sum(group._total_count for group in self._groups)

    @property
    def _action_count(self) -> int:
        # action items across all groups; groups themselves don't count
        return self._total_count - 1

    @property
    def type(self) -> Literal[ComponentType.overflow_menu]:
        return ComponentType.overflow_menu

    @property
    def groups(self) -> List[OverflowMenuGroup]:
        return self._groups.copy()

    def walk_children(self) -> Iterator[Item[Any]]:
        """Walks through all children of this overflow menu.

        .. note::
            This will yield all children of all groups, but not the groups themselves.

        Yields
        ------
        :class:`Item`
            A child of this overflow menu.
        """
        for group in self.groups:
            yield from group.walk_children()

    def add_item(self, item: OverflowMenuGroup[Any]) -> Self:
        """Adds an item to this overflow menu

        This function returns the class instance to allow for fluent-style
        chaining.

        Parameters
        ----------
        item: :class:`Item`
            The item to add to the overflow menu

        Raises
        ------
        TypeError
            An :class:`Item` was not passed.
        ValueError
            Maximum number of groups (8) or action items across all groups (8)
            has been exceeded, or (40) for the entire view.
        """

        if not isinstance(item, Item):
            raise TypeError(f'expected Item not {item.__class__.__name__}')

        if len(self._groups) >= 8:
            raise ValueError(f'{self.__class__.__name__} cannot have more than 8 groups')

        if self._action_count + item._total_count > 8:
            raise ValueError(f'{self.__class__.__name__} cannot have more than 8 action items in total')

        if self._view:
            self._view._add_count(item._total_count)

        item._update_view(self.view)
        item._parent = self
        self._groups.append(item)

        return self

    def remove_item(self, item: OverflowMenuGroup[Any]) -> Self:
        """Removes an item from the overflow menu

        This function returns the class instance to allow for fluent-style
        chaining.

        Parameters
        ----------
        item: :class:`Item`
            The item to remove from the overflow menu
        """

        try:
            self._groups.remove(item)
        except ValueError:
            pass
        else:
            if self._view:
                self._view._add_count(-item._total_count)

            item._detach_view()

        return self

    def clear_items(self) -> Self:
        """Removes all items from the overflow menu

        This function returns the class instance to allow for fluent-style
        chaining.
        """
        if self._view:
            self._view._add_count(1 - self._total_count)
        for item in self._groups:
            item._detach_view()

        self._groups.clear()
        return self

    @classmethod
    def from_component(cls, component: OverflowMenuComponent) -> OverflowMenu:
        self = cls(id=component.id)
        for group in component.groups:
            self.add_item(OverflowMenuGroup.from_component(group))

        return self

    def to_component_dict(self) -> Dict[str, Any]:
        components = []
        for component in self._groups:
            components.append(component.to_component_dict())

        base = {
            'type': self.type.value,
            'groups': components,
        }
        if self.id is not None:
            base['id'] = self.id
        return base

    def create_group(self, *, label: Optional[str] = None) -> OverflowMenuGroup:
        """Creates an empty :class:`OverflowMenuGroup`, adds it to this overflow menu and returns it.

        This is a shortcut for ``menu.add_item(OverflowMenuGroup(label=label))`` when building
        a menu at runtime. Add actions to the returned group with :meth:`OverflowMenuGroup.add_item`.

        Parameters
        ----------
        label: Optional[:class:`str`]
            The optional label of the group.
            Can only be up to 80 characters.

        Raises
        ------
        ValueError
            Maximum number of groups (8) has been exceeded,
            or (40) for the entire view.

        Returns
        -------
        :class:`OverflowMenuGroup`
            The created group.
        """
        group = OverflowMenuGroup(label=label)
        self.add_item(group)
        return group
