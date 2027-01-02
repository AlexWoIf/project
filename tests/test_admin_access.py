from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, patch

from telegram import CallbackQuery, Chat, Message, Update, User
from telegram.ext import CommandHandler

import app


class AdminAccessTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.callbacks = {}
        for action in ('include', 'exclude', 'update'):
            self.callbacks[action] = self.enterContext(
                patch.object(app, f'handle_{action}_callback', new_callable=AsyncMock))
        config = self.enterContext(patch('app.Config')).return_value
        config.parameters = {'storage_chat_id': -1, 'debug': False}
        config.sentry_dsn = config.tg_webhook_url = None
        self.enterContext(patch('app.Database'))
        self.enterContext(patch('app.Application'))
        conversation = self.enterContext(patch('app.ConversationHandler'))
        app.main()
        self.handlers = conversation.call_args.kwargs['entry_points']

    def test_command_filters(self):
        commands = {next(iter(h.commands)): h for h in self.handlers
                    if isinstance(h, CommandHandler)}
        for name in ('add', 'get', 'update'):
            for chat_id in (-1, -2):
                message = Message(1, None, Chat(chat_id, 'group'), text='/' + name)
                update = Update(1, message=message)
                self.assertEqual(bool(commands[name].filters.check_update(update)),
                                 chat_id == -1)

    async def test_callback_routing(self):
        user = User(1, 'Test', False)
        for action, callback in self.callbacks.items():
            for chat_id in (-1, -2, None):
                with self.subTest(action=action, chat_id=chat_id):
                    message = Message(1, None, Chat(chat_id, 'group')) if chat_id else None
                    query = CallbackQuery('1', user, '1', message=message,
                                          data=f'{action}_1_1')
                    update = Update(1, callback_query=query)
                    handler = next(h for h in self.handlers if h.check_update(update))
                    context = SimpleNamespace()
                    with patch.object(CallbackQuery, 'answer') as answer:
                        await handler.handle_update(update, None, handler.check_update(update), context)
                    if chat_id == -1:
                        callback.assert_awaited_once_with(update, context)
                        answer.assert_not_awaited()
                    else:
                        answer.assert_awaited_once()
                    for target in self.callbacks.values():
                        self.assertEqual(target.await_count, int(target is callback and chat_id == -1))
                        target.reset_mock()
