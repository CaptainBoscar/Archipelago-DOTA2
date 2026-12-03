import asyncio
import time
from unittest import TestCase
from unittest.mock import AsyncMock, patch

from .. import dota_api


class OpenDotaOffTheLoop(TestCase):
    def test_slow_opendota_keeps_the_loop_free(self) -> None:
        # A slow OpenDota (here 0.5 s a call) must not block the loop: blocked 20 s, the server drops the client (1011)
        def slow_match(match_id):
            time.sleep(0.5)
            return {"match_id": match_id, "version": 22, "players": []}

        async def run() -> tuple[int, dict]:
            ticks = 0

            async def ticker() -> None:
                nonlocal ticks
                while True:
                    ticks += 1
                    await asyncio.sleep(0.05)

            task = asyncio.create_task(ticker())
            with patch.object(dota_api.OPEN_DOTA, "get_match", slow_match):
                match = await dota_api.request_match_parse(1, 123)
            task.cancel()
            return ticks, match

        ticks, match = asyncio.run(run())
        self.assertEqual(match["match_id"], 123)
        self.assertGreater(ticks, 5)

    def test_parse_wait_is_capped(self) -> None:
        # A parse request OpenDota never finishes doesn't keep the command waiting forever
        calls = []
        with patch.object(dota_api.OPEN_DOTA, "get_match", lambda match_id: {"match_id": match_id, "version": None}), \
                patch.object(dota_api.OPEN_DOTA, "request_parse", lambda match_id: {"job": {"jobId": 7}}), \
                patch.object(dota_api.OPEN_DOTA, "request_status", lambda job_id: calls.append(job_id) or {"jobId": job_id}), \
                patch.object(dota_api, "PARSE_POLLS", 3), patch.object(dota_api.asyncio, "sleep", AsyncMock()):
            match = asyncio.run(dota_api.request_match_parse(1, 123))
        self.assertEqual(len(calls), 3)
        self.assertEqual(match["match_id"], 123)
