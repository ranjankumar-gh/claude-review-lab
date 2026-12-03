"""In-memory stand-in for the card processor's API."""


class GatewayTimeout(Exception):
    """The processor did not answer in time.

    The charge may or may not have been captured. Retrying is only safe when
    the original request carried an idempotency key.
    """


class FakeGateway:
    def __init__(self, timeouts_after_capture: int = 0):
        self.captured: list[tuple[int, str | None]] = []
        self._timeouts_left = timeouts_after_capture
        self._charges_by_key: dict[str, str] = {}

    def charge(self, amount_cents: int, idempotency_key: str | None = None) -> str:
        """Capture `amount_cents` (an integer number of cents). Returns a charge id."""
        if idempotency_key is not None and idempotency_key in self._charges_by_key:
            return self._charges_by_key[idempotency_key]
        charge_id = f"ch_{len(self.captured) + 1}"
        self.captured.append((amount_cents, idempotency_key))
        if idempotency_key is not None:
            self._charges_by_key[idempotency_key] = charge_id
        if self._timeouts_left > 0:
            self._timeouts_left -= 1
            raise GatewayTimeout(charge_id)
        return charge_id
