"""T1.4: PIN hash, easy PINs and the lock rule. No database here."""

from datetime import UTC, datetime, timedelta

import pytest

from app.core.pin import PinRefused, after_try, check_new_pin, hash_pin, is_locked, verify_pin

PIN = "2580"


def test_P1_U1_pin_is_hashed_and_can_be_verified() -> None:
    first, second = hash_pin(PIN), hash_pin(PIN)

    assert first.startswith("$argon2id$")
    assert PIN not in first.split("$")
    assert first != second  # a random salt: equal PINs do not look equal
    assert verify_pin(first, PIN)
    assert not verify_pin(first, "2581")


def test_P1_U2_third_wrong_pin_locks_for_30_minutes() -> None:
    now = datetime(2026, 1, 5, 9, 0, tzinfo=UTC)

    assert after_try(False, 0, None, now) == (1, None)
    assert after_try(False, 1, None, now) == (2, None)
    wrong, locked_until = after_try(False, 2, None, now)

    assert (wrong, locked_until) == (3, now + timedelta(minutes=30))
    assert is_locked(locked_until, now + timedelta(minutes=29, seconds=59))
    assert not is_locked(locked_until, now + timedelta(minutes=30))
    # After the lock the count starts again; a correct PIN clears it.
    later = now + timedelta(minutes=30)
    assert after_try(False, 3, locked_until, later) == (1, None)
    assert after_try(True, 2, None, now) == (0, None)


@pytest.mark.parametrize("pin", ["", "123", "12345", "12a4", " 258", "２５８０"])
def test_T1_4_pin_must_be_4_digits(pin: str) -> None:
    with pytest.raises(PinRefused) as refused:
        check_new_pin(pin)
    assert refused.value.result == "bad_pin"


@pytest.mark.parametrize("pin", ["0000", "9999", "0123", "1234", "6789", "4321", "9876"])
def test_T1_4_easy_pin_is_refused(pin: str) -> None:
    with pytest.raises(PinRefused) as refused:
        check_new_pin(pin)
    assert refused.value.result == "easy_pin"


@pytest.mark.parametrize("pin", [PIN, "1235", "0001", "8901"])
def test_T1_4_other_pins_are_accepted(pin: str) -> None:
    check_new_pin(pin)
