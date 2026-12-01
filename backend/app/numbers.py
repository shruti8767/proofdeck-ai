"""One numeric policy for chart JSON, claims and editable Office workbooks."""

from decimal import Decimal, localcontext
import math


def chart_decimal(value):
    # Excel supports 15 significant decimal digits. str(float) avoids importing
    # binary representation noise before applying that common precision.
    with localcontext() as ctx:
        ctx.prec = 15
        n = +Decimal(str(value))
    if not n.is_finite() or not math.isfinite(float(n)):
        raise ValueError("Chart values must be finite spreadsheet numbers.")
    return n if n else Decimal(0)


def chart_text(value):
    text = format(chart_decimal(value), "f")
    return text.rstrip("0").rstrip(".") if "." in text else text
