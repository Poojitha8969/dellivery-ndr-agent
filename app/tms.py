import asyncio
import time
import random
import httpx
import json

from pathlib import Path
from urllib.parse import parse_qs

from app.config import TMS_BASE_URL, TMS_API_KEY, TMS_MODE


class TMSClient:
    """TMS client with sandbox and local mock modes."""
    def _mock_event(self, awb):
        if awb in self.ndr_events:
            return self.ndr_events[awb]

        return {
        "ndr_id": f"MOCK-{awb}",
        "awb": awb,
        "brand": "Default",
        "reason_code": "CUSTOMER_UNAVAILABLE",
        "courier_remark": "Customer unavailable",
        "attempt_no": 1,
        "payment_mode": "COD",
        "cod_amount": 500,
        "customer": {
            "name": "Test Customer",
            "phone": "9000000000",
            "preferred_language": "en"
        },
        "address": {
            "line1": "Test Address",
            "city": "Hyderabad",
            "pincode": "500001"
        },
        "items": []
    }

    def __init__(self, base_url=TMS_BASE_URL, key=TMS_API_KEY):
        self.base = base_url
        self.key = key
        self.mode = TMS_MODE

        self.client = httpx.AsyncClient(timeout=20)

        self._last = 0
        self._lock = asyncio.Lock()

        # Local mock state
        self.mock_writes = {}
                # Load NDR dataset for local mock mode
        self.dataset_path = (
            Path(__file__).resolve().parent.parent
            / "ndr_events.jsonl"
        )

        self.ndr_events = {}

        if self.dataset_path.exists():
            with open(
                self.dataset_path,
                "r",
                encoding="utf-8"
            ) as file:
                for line in file:
                    if line.strip():
                        event = json.loads(line)
                        awb = event.get("awb")

                        if awb:
                            self.ndr_events[awb] = event

            print(
                f"[MOCK DATASET] Loaded "
                f"{len(self.ndr_events)} NDR events"
            )
        else:
            print(
                f"[MOCK DATASET] File not found: "
                f"{self.dataset_path}"
            )

    async def _pace(self):
        async with self._lock:
            wait = max(
                0,
                2.05 - (time.monotonic() - self._last)
            )

            if wait:
                await asyncio.sleep(wait)

            self._last = time.monotonic()

        def _mock_event(self, awb):
        # Return the real dataset event if AWB exists
            if awb in self.ndr_events:
                return self.ndr_events[awb]

        # Fallback for AWBs not present in dataset
            return {
            "awb": awb,
            "ndr_id": f"MOCK-NDR-{awb}",
            "brand": "default",
            "language": "en",
            "reason_code": "CUSTOMER_UNAVAILABLE",
            "customer": {
                "name": "Test Customer",
                "preferred_language": "en"
            },
            "address": {
                "line1": "12 Test Street",
                "landmark": "Near Test Market",
                "pincode": "500001"
            }
        }

    async def request(self, method, path, **kwargs):

        # Never contact the external sandbox in mock mode
        if self.mode == "mock":

            if method == "GET" and path.startswith("/v1/ndr?awb="):
                awb = path.split("awb=", 1)[1]
                return {
                    "item": self._mock_event(awb)
                }

            if method == "GET" and path.startswith("/v1/ndr?"):
                query_string = path.split("?", 1)[1]
                query = parse_qs(query_string)

                page = int(query.get("page", ["1"])[0])
                per_page = int(query.get("per_page", ["50"])[0])

                events = list(self.ndr_events.values())

                start = (page - 1) * per_page
                end = start + per_page

                items = events[start:end]

                next_page = (
                    page + 1
                    if end < len(events)
                    else None
                )

                return {
                    "items": items,
                    "next_page": next_page
                }

            if method == "GET" and path.startswith("/v1/pincodes/"):
                pincode = path.rsplit("/", 1)[-1]

                return {
                    "pincode": pincode,
                    "valid": len(pincode) == 6,
                    "serviceable": len(pincode) == 6,
                    "is_serviceable": len(pincode) == 6
                }

            if method == "GET" and path.startswith("/v1/shipments/"):
                awb = path.split("/v1/shipments/", 1)[1]

                return {
                    "awb": awb,
                    "status": "out_for_delivery"
                }

            if method == "POST":
                headers = kwargs.get("headers", {})
                idempotency_key = headers.get("Idempotency-Key")

                if not idempotency_key:
                    raise RuntimeError(
                        "Mock TMS write rejected: missing Idempotency-Key"
                    )

                if idempotency_key in self.mock_writes:
                    return self.mock_writes[idempotency_key]

                result = {
                    "success": True,
                    "mock": True,
                    "endpoint": path,
                    "payload": kwargs.get("json", {})
                }

                self.mock_writes[idempotency_key] = result

                print(f"[MOCK TMS WRITE] {path}")
                print(f"[MOCK IDEMPOTENCY KEY] {idempotency_key}")

                return result

            raise RuntimeError(
                f"Mock TMS does not support: {method} {path}"
            )

        # Real sandbox mode
        headers = kwargs.pop("headers", {})
        headers["Authorization"] = f"Bearer {self.key}"

        for attempt in range(5):
            await self._pace()

            try:
                r = await self.client.request(
                    method,
                    self.base + path,
                    headers=headers,
                    **kwargs
                )

                if r.status_code == 429:
                    delay = float(r.headers.get("Retry-After", "3"))
                    await asyncio.sleep(min(delay, 30))
                    continue

                if r.status_code >= 500:
                    await asyncio.sleep(
                        min(2 ** attempt + random.random(), 20)
                    )
                    continue

                r.raise_for_status()
                return r.json() if r.content else {}

            except (httpx.TimeoutException, httpx.NetworkError):
                await asyncio.sleep(
                    min(2 ** attempt + random.random(), 20)
                )

        raise RuntimeError(
            f"TMS request failed after retries: {method} {path}"
        )

    async def list_ndrs(self, status="open"):
        page = 1
        all_items = []

        while page:
            data = await self.request(
                "GET",
                f"/v1/ndr?status={status}&page={page}&per_page=50"
            )

            items = data.get(
                "items",
                data.get("ndr_events", data.get("data", []))
            )

            all_items.extend(items)
            page = data.get("next_page")

        return all_items

    async def get_ndr(self, awb):
        return await self.request(
            "GET",
            f"/v1/ndr?awb={awb}"
        )

    async def shipment(self, awb):
        return await self.request(
            "GET",
            f"/v1/shipments/{awb}"
        )

    async def pincode(self, pincode):
        return await self.request(
            "GET",
            f"/v1/pincodes/{pincode}"
        )

    async def write(self, awb, endpoint, payload, key):
        return await self.request(
            "POST",
            f"/v1/shipments/{awb}/{endpoint}",
            json=payload,
            headers={"Idempotency-Key": key}
        )