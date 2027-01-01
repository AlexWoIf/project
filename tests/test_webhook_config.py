import os
import unittest
from unittest.mock import patch

from config import Config


class WebhookConfigTests(unittest.TestCase):
    def setUp(self):
        env = {
            'DB_NAME': 'test', 'DB_USER': 'test', 'DB_PASSWORD': 'test',
            'TG_BOT_TOKEN': 'test', 'STORAGE_CHAT_ID': '1',
        }
        self.enterContext(patch.dict(os.environ, env, clear=True))
        self.enterContext(patch('config.load_dotenv'))

    def test_polling_without_secret(self):
        self.assertIsNone(Config().tg_webhook_secret)

    def test_webhook_accepts_valid_secret(self):
        os.environ['TG_WEBHOOK_URL'] = 'http://bot:5000'
        for secret in ('Az0_' * 8, '-' * 256):
            with self.subTest(length=len(secret)):
                os.environ['TG_WEBHOOK_SECRET'] = secret
                self.assertEqual(Config().tg_webhook_secret, secret)

    def test_webhook_rejects_missing_or_invalid_secret(self):
        os.environ['TG_WEBHOOK_URL'] = 'http://bot:5000'
        for secret in (None, '', 'a' * 31, 'a' * 257, 'a' * 32 + '!'):
            with self.subTest(secret=secret):
                if secret is not None:
                    os.environ['TG_WEBHOOK_SECRET'] = secret
                with self.assertRaisesRegex(ValueError, 'TG_WEBHOOK_SECRET'):
                    Config()
