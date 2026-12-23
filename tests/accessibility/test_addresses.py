from __future__ import annotations

import pytest

from runtime import axtree
from runtime.host import addresses
from vendor.opendive.mac import ax

ADDRESS = "https://example.com/" + "a" * 300


class NSURL:
    def __init__(self, address: str | None) -> None:
        self._address = address
        self.asked: list[str] = []

    def __getattr__(self, name: str) -> object:
        self.asked.append(name)
        raise AttributeError(name)

    def absoluteString(self) -> str | None:
        """The whole address, as the system gives it."""
        return self._address


class _GoneAddress(NSURL):
    def absoluteString(self) -> str | None:
        """An address whose app is gone."""
        raise RuntimeError("gone")


_GoneAddress.__name__ = "NSURL"


def test_an_address_is_read_whole_without_asking_whether_it_is_an_array() -> None:
    address = NSURL(ADDRESS)

    assert addresses.plain(address) == ADDRESS
    assert address.asked == []


def test_an_address_with_nothing_in_it_is_an_empty_text() -> None:
    assert addresses.plain(NSURL(None)) == ""


def test_an_address_that_cannot_be_read_is_nothing() -> None:
    assert addresses.plain(_GoneAddress(ADDRESS)) is None


@pytest.mark.parametrize(("value", "converted"), [
    (None, None), (True, True), (0, 0), (2.0, 2.0), ("x" * 300, "x" * 200), (("a", 1), ["a", 1])])
def test_any_other_value_is_converted_as_before(value: object, converted: object) -> None:
    assert addresses.plain(value) == converted


def test_the_reader_converts_addresses_the_quick_way_also_inside_a_list() -> None:
    axtree._read_below_the_fold()
    address = NSURL(ADDRESS)

    assert ax.plain([address]) == [ADDRESS]
    assert address.asked == []
