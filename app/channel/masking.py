"""Hide personal data before it is written to logs."""


def mask_phone(phone: str) -> str:
    """Keep only the last 4 characters: "94771234567" -> "*******4567"."""
    phone = phone.strip()
    if len(phone) <= 4:
        return "****"
    return "*" * (len(phone) - 4) + phone[-4:]
