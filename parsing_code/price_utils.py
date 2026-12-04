import re
from decimal import Decimal, InvalidOperation


_UNAVAILABLE_VALUES = {
    "",
    "-",
    "нет в наличии",
    "цена не указана",
}


def parse_price(value: str | None) -> Decimal | None:
    if value is None or value.strip().casefold() in _UNAVAILABLE_VALUES:
        return None

    number = re.sub(r"[^\d,.-]", "", value)
    if not re.search(r"\d", number):
        return None

    if "," in number and "." in number:
        decimal_separator = "," if number.rfind(",") > number.rfind(".") else "."
        thousands_separator = "." if decimal_separator == "," else ","
        number = number.replace(thousands_separator, "")
        number = number.replace(decimal_separator, ".")
    elif "," in number:
        if len(number) - number.rfind(",") - 1 in (1, 2):
            number = number.replace(",", ".")
        else:
            number = number.replace(",", "")
    elif "." in number:
        if number.count(".") > 1:
            parts = number.split(".")
            if len(parts[-1]) in (1, 2):
                number = "".join(parts[:-1]) + "." + parts[-1]
            else:
                number = "".join(parts)
        elif len(number) - number.rfind(".") - 1 == 3:
            number = number.replace(".", "")

    try:
        price = Decimal(number)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid price value: {value!r}") from exc
    if not price.is_finite() or price < 0:
        raise ValueError(f"Price must be a non-negative number: {value!r}")
    return price
