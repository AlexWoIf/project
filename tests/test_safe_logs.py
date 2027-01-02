from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch

from sqlalchemy.exc import SQLAlchemyError

from app import error_handler, sanitize_event
from queries import create_new_movie_request


class SafeLoggingTests(IsolatedAsyncioTestCase):
    async def test_error_log_omits_exception_text(self):
        context = SimpleNamespace(error=ValueError('private'), bot=AsyncMock(),
                                  bot_data={}, application=SimpleNamespace(
                                      parameters={'storage_chat_id': 1}))
        with patch('app.sentry_sdk.get_client', return_value=None), self.assertLogs('app') as logs:
            await error_handler(None, context)
        self.assertIn('ValueError', str(logs.output))
        self.assertNotIn('private', str(logs.output))

    def test_sentry_keeps_location_without_payload(self):
        frame = {'function': 'handler', 'lineno': 12, 'vars': {'text': 'private'}}
        error = {'type': 'ValueError', 'value': 'private',
                 'stacktrace': {'frames': [frame]}}
        event = {'exception': {'values': [error]}, 'user': {'id': 'private'},
                 'breadcrumbs': ['private'], 'request': {'data': 'private'}}
        clean = sanitize_event(event, {})
        self.assertNotIn('private', str(clean))
        self.assertIn('handler', str(clean))
        self.assertIsNone(sanitize_event({'message': 'private'}, {}))

    def test_database_error_omits_parameters(self):
        db = Mock()
        db.commit.side_effect = SQLAlchemyError('private')
        with self.assertLogs(level='ERROR') as logs:
            create_new_movie_request(db, 1, 'private')
        db.rollback.assert_called_once()
        self.assertNotIn('private', str(logs.output))
