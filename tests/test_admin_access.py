from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock

import admin


class AdminAccessTests(IsolatedAsyncioTestCase):
    async def test_denied_before_processing(self):
        for name in ('add_command', 'get_command', 'update_command',
                     'include_callback', 'exclude_callback', 'update_callback'):
            for chat, params in ((SimpleNamespace(id=2), {'storage_chat_id': 1}),
                                 (None, {'storage_chat_id': 1}),
                                 (SimpleNamespace(id=1), {})):
                with self.subTest(handler=name, chat=chat, params=params):
                    query = AsyncMock() if name.endswith('callback') else None
                    update = SimpleNamespace(effective_chat=chat, callback_query=query)
                    context = SimpleNamespace(application=SimpleNamespace(parameters=params))
                    await getattr(admin, 'handle_' + name)(update, context)
                    if query:
                        query.answer.assert_awaited_once()

    async def test_storage_chat_allowed(self):
        chat = SimpleNamespace(id=-1, send_message=AsyncMock())
        app = SimpleNamespace(parameters={'storage_chat_id': -1})
        await admin.handle_add_command(SimpleNamespace(effective_chat=chat),
                                       SimpleNamespace(application=app, args=[]))
        chat.send_message.assert_awaited_once()
