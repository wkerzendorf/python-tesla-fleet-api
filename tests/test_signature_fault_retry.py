"""Tests that a signed command is re-signed and re-sent on an invalid-signature fault.

Tesla's universal_message.proto says of MESSAGEFAULT_ERROR_INVALID_SIGNATURE:
"Use included session info to update session and try again", the same remedy
as the epoch and counter faults, which ``_command`` already retries. A vehicle
that has just woken can answer the first signed command with this fault; the
reply's session info is taken up in ``validate_msg`` before the fault is
raised, so a re-signed resend succeeds.
"""

from __future__ import annotations

from tesla_fleet_api.exceptions import TeslaFleetMessageFaultInvalidSignature

from ble_mocked_transport import (
    MockedBleTransportTestCase,
    infotainment_action_ok_reply,
)


class InvalidSignatureRetryTests(MockedBleTransportTestCase):
    async def test_invalid_signature_is_retried(self) -> None:
        vehicle, send = self.make_vehicle()
        send.side_effect = [
            TeslaFleetMessageFaultInvalidSignature(),
            infotainment_action_ok_reply(),
        ]

        result = await vehicle.charge_start()

        self.assertEqual(result, {"response": {"result": True, "reason": ""}})
        self.assertEqual(send.await_count, 2)

    async def test_invalid_signature_gives_up_after_three_retries(self) -> None:
        vehicle, send = self.make_vehicle()
        send.side_effect = TeslaFleetMessageFaultInvalidSignature()

        with self.assertRaises(TeslaFleetMessageFaultInvalidSignature):
            await vehicle.charge_start()

        self.assertEqual(send.await_count, 4)
