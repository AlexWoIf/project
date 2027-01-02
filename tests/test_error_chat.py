from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, patch

from app import error_handler


class ErrorNotificationTests(IsolatedAsyncioTestCase):
    async def test_only_configured_chat_receives_notifications(self):
        for params in ({'storage_chat_id': -123}, {}):
            with self.subTest(params=params):
                context = SimpleNamespace(
                    application=SimpleNamespace(parameters=params),
                    bot_data={'storage_chat_id': 456}, bot=AsyncMock(),
                    error=RuntimeError('test'))
                with patch('app.sentry_sdk.get_client', return_value=None), self.assertLogs('app'):
                    await error_handler(None, context)
                send = context.bot.send_message
                if params:
                    send.assert_awaited_once()
                    self.assertEqual(send.await_args.kwargs['chat_id'], -123)
                else:
                    send.assert_not_awaited()
