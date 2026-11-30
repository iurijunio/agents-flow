"""What an earlier install left in a shared file, as the manifest records it."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType

from agents_flow.install.merge.result import CHOICE_KIT, CHOICE_USER, MergeError, OwnedEntry

CHOICES = (CHOICE_USER, CHOICE_KIT)


@dataclass(frozen=True)
class PriorState:
    """The entries the kit wrote before, the user's conflict choices and whether the kit made the file.

    The default is a first install: nothing owned, every conflict keeps the user's value.
    """

    entries: tuple[OwnedEntry, ...] = ()
    choices: Mapping[str, str] = field(default_factory=lambda: MappingProxyType({}))
    created: bool = False

    def __post_init__(self) -> None:
        bad = [pointer for pointer, choice in self.choices.items() if choice not in CHOICES]
        if bad:
            raise MergeError(f"conflict choice must be one of {CHOICES}: {', '.join(bad)}")

    def choice(self, pointer: str) -> str:
        """The user's choice for a conflict at `pointer`; the default keeps the user's value."""
        return self.choices.get(pointer, CHOICE_USER)

    def owned_value(self, pointer: str) -> tuple[bool, object]:
        """(True, value) when the kit wrote a key at `pointer` before, else (False, None)."""
        for entry in self.entries:
            if entry.pointer == pointer and not entry.in_array:
                return True, entry.value
        return False, None

    def owns_item(self, pointer: str, item: object) -> bool:
        """True when the kit wrote `item` into the array at `pointer` before."""
        return any(e.in_array and e.pointer == pointer and e.value == item for e in self.entries)


FIRST_INSTALL = PriorState()
