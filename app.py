import logging

import sentry_sdk
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler,
                          ConversationHandler, MessageHandler, filters)

from admin import (handle_add_command, handle_exclude_callback,
                   handle_get_command, handle_include_callback,
                   handle_update_callback, handle_update_command)
from basic_handlers import (handle_alphabet_callback, handle_alphabet_command,
                            handle_delete_callback, handle_details_callback,
                            handle_details_command, handle_episodes_callback,
                            handle_help_command, handle_history_callback,
                            handle_history_command, handle_play_callback,
                            handle_rating_callback, handle_rating_command,
                            handle_search_callback, handle_search_command,
                            handle_search_text, handle_seasons_callback,
                            handle_serial_command, handle_start_command,
                            handle_text_callback, handle_unknown_callback,
                            handle_urls)
from config import Config
from db import Database

BASIC_MODE, = range(1)

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
for name in ('telegram', 'httpx', 'httpcore', 'sqlalchemy'):
    logging.getLogger(name).setLevel(logging.WARNING)


def sanitize_event(event, hint):
    """Keep exception types and code locations only, without request data."""
    errors = []
    for error in event.get('exception', {}).get('values', []):
        frames = error.get('stacktrace', {}).get('frames', [])
        errors.append({
            'type': error.get('type'),
            'stacktrace': {'frames': [
                {key: frame[key] for key in ('module', 'function', 'lineno')
                 if key in frame}
                for frame in frames
            ]},
        })
    if not errors:
        return None
    clean = {key: event[key] for key in ('event_id', 'timestamp', 'level',
                                         'environment', 'platform') if key in event}
    clean['exception'] = {'values': errors}
    return clean


async def error_handler(update, context):
    """
        Handle errors thrown by the dispatcher. Log them and send a message
        to the bot admin.
    """
    logger = logging.getLogger(__name__)
    logger.error("Error during message processing: %s", type(context.error).__name__)
    client = sentry_sdk.get_client()
    if client and client.dsn:
        with sentry_sdk.isolation_scope():
            sentry_sdk.capture_exception(context.error)

    message = ('Возникло исключение при обработке сообщения.\n')
    chat_id = context.bot_data.get('storage_chat_id', '382219005')
    await context.bot.send_message(
        chat_id=chat_id,
        text=message,
        parse_mode=ParseMode.HTML)


def main():
    """Run the bot."""
    app_config = Config()

    if app_config.sentry_dsn:
        sentry_sdk.init(
            dsn=app_config.sentry_dsn,
            environment=app_config.environment,
            before_send=sanitize_event,
            auto_session_tracking=False,
            default_integrations=False,
        )

    logging.getLogger().setLevel(
        logging.DEBUG if app_config.parameters['debug'] else logging.INFO
    )

    conversation_handler = ConversationHandler(
        entry_points=[
            CommandHandler('start', handle_start_command),
            CommandHandler('alphabet', handle_alphabet_command),
            CommandHandler('details', handle_details_command),
            CommandHandler('help', handle_help_command),
            CommandHandler('history', handle_history_command),
            CommandHandler('rating', handle_rating_command),
            CommandHandler('search', handle_search_command),
            CommandHandler('serial', handle_serial_command),
            CommandHandler(
                'add', handle_add_command,
                filters.Chat(app_config.parameters.get('storage_chat_id')),),
            CommandHandler(
                'get', handle_get_command,
                filters.Chat(app_config.parameters.get('storage_chat_id')),),
            CommandHandler(
                'update', handle_update_command,
                filters.Chat(app_config.parameters.get('storage_chat_id')),),
            MessageHandler(
                filters.TEXT & (~filters.COMMAND) &
                (filters.Entity("url") | filters.Entity("text_link")),
                handle_urls),
            MessageHandler(
                filters.TEXT & (~filters.COMMAND) & (~filters.Entity("url"))
                & (~filters.Entity("text_link")), handle_search_text, ),
            CallbackQueryHandler(handle_alphabet_callback, r'alphabet_'),
            CallbackQueryHandler(handle_delete_callback, r'delete_'),
            CallbackQueryHandler(handle_details_callback, r'details_'),
            CallbackQueryHandler(handle_episodes_callback, r'episodes_'),
            CallbackQueryHandler(handle_exclude_callback, r'exclude_'),
            CallbackQueryHandler(handle_include_callback, r'include_'),
            CallbackQueryHandler(handle_play_callback, r'play_'),
            CallbackQueryHandler(handle_rating_callback, r'rating_'),
            CallbackQueryHandler(handle_search_callback, r'search_'),
            CallbackQueryHandler(handle_seasons_callback, r'seasons_'),
            CallbackQueryHandler(handle_text_callback, r'text_'),
            CallbackQueryHandler(handle_history_callback, r'history_'),
            CallbackQueryHandler(handle_update_callback, r'update_'),
            CallbackQueryHandler(handle_unknown_callback),
        ],
        states={
            BASIC_MODE: [],
        },
        fallbacks=[],
        name='main_conversation',
        persistent=False,
    )

    # persistence = PicklePersistence(filepath='persistence.pickle')
    # Для включения добавить в инициализацию    .persistence(persistence)
    application = Application.builder() \
        .token(app_config.tg_bot_token) \
        .base_url(app_config.tg_base_url) \
        .build()

    application.database = Database(app_config.db_url, )
    application.parameters = app_config.parameters

    application.add_handler(conversation_handler)
    application.add_error_handler(error_handler)

    if app_config.tg_webhook_port and app_config.tg_webhook_url:
        application.run_webhook(
            listen='0.0.0.0',
            port=app_config.tg_webhook_port,
            secret_token=app_config.tg_webhook_secret,
            webhook_url=app_config.tg_webhook_url,
        )
    else:
        application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
