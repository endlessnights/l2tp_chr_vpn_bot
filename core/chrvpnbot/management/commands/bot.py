import os
import re
import time
import requests
from django.core.management import BaseCommand
from django.utils import timezone
from telebot import TeleBot, types
from telebot.types import CallbackQuery
from .get_vpn_api import get_settings_api, change_rateclass_api
from .config import show_admin_stats
from . import config
from ...models import Accounts

try:
    production = os.environ['PROD_CHRVPN_BOT']
except KeyError:
    print('NO PROD_OUTLINE_BOT')
try:
    tg_token = os.environ['TELEGRAM_BOT_SECRET_CHRVPN']
except KeyError:
    print('NO TELEGRAM_BOT_SECRET_CHRVPN')

bot = TeleBot(tg_token, threaded=False)
bot_admin = 12345678


last_user_message = {}


def delete_prev_message(message):
    if message.chat.id in last_user_message:
        bot.delete_message(message.chat.id, last_user_message[message.chat.id])
    bot.delete_message(message.chat.id, message.message_id)


def get_settings_inline_button(message, name):
    p = Accounts.objects.get(tgid=message.chat.id)
    markup = types.InlineKeyboardMarkup()
    if not p.vpn_password:
        button = types.InlineKeyboardButton(
            text=f'{config.get_settings_button}',
            callback_data=f"get_settings,{message.chat.id}"
        )
    else:
        button = types.InlineKeyboardButton(
            text=f'{config.my_settings_button}',
            callback_data=f"get_settings,{message.chat.id}"
        )
    markup.add(button)
    bot.send_message(message.chat.id, config.start_text.format(name), reply_markup=markup)


def show_keyboard_buttons(message):
    keyboard = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    my_settings = types.KeyboardButton(text=config.keyboard_settings)
    change_rateclass_btn = types.KeyboardButton(text=config.keyboard_change_rateclass)
    if message.chat.id == bot_admin:
        admin_button = types.KeyboardButton(text=config.keyboard_admin)
        keyboard.add(my_settings, change_rateclass_btn, admin_button)
    else:
        keyboard.add(my_settings, change_rateclass_btn)

    return keyboard


@bot.message_handler(commands=['start'])
def start_bot(message):
    #   Получаем базовые данные из Телеграм учетки
    try:
        if message.from_user.first_name and message.from_user.last_name:
            name = message.from_user.first_name + message.from_user.last_name
        else:
            name = message.from_user.first_name or message.from_user.last_name
    except AttributeError:
        # Handle the case where message.from_user doesn't have first_name or last_name
        name = None

    try:
        username = message.from_user.username
    except AttributeError:
        # Handle the case where message.from_user doesn't have a username
        username = None

    try:
        p, created = Accounts.objects.update_or_create(
            tgid=message.chat.id,
            defaults={
                'tglogin': username,
                'tgname': name,
                'lastdate': timezone.now(),
            }
        )
    except Exception as e:
        # Handle any exceptions that may occur during UserProfile creation/update
        print(f"An error occurred: {e}")

    p = Accounts.objects.get(tgid=message.chat.id)
    if not p.has_access:
        p = Accounts.objects.get(tgid=message.chat.id)
        p.has_access = True
        p.rateclass = 'plus'
        try:
            p = Accounts.objects.get(tgid=message.chat.id)
            if p.has_access:
                get_settings_inline_button(message, p.tgname)
        except Exception as e:
            print(f'{e}:def start_bot')
    else:
        get_settings_inline_button(message, p.tgname)


@bot.message_handler(content_types=['text'])
def text_message(message):
    try:
        p = Accounts.objects.get(tgid=message.chat.id)
        response_mapping = {
            config.keyboard_settings: config.show_vpn_settings(p),
            config.keyboard_change_rateclass: config.change_rateclass_text(p),
        }
        if message.text in response_mapping:
            response = response_mapping[message.text]
            delete_prev_message(message)
            reply_text = bot.send_message(message.chat.id,
                                          text=response,
                                          disable_web_page_preview=True,
                                          parse_mode='HTML',
                                          reply_markup=show_keyboard_buttons(message))
            last_user_message[message.chat.id] = reply_text.message_id

        elif message.text == config.keyboard_admin:
            if message.chat.id == bot_admin:
                get_admin_stats = show_admin_stats(message, bot, bot_admin)
                show_text, server_ip = get_admin_stats
                markup = types.InlineKeyboardMarkup()
                admin_web = types.InlineKeyboardButton(
                    text='Открыть админку',
                    url=f'http://{server_ip}/admin/chr_vpnbot/'
                )
                admin_change_rateclass = types.InlineKeyboardButton(
                    text='Сменить тариф пользователю',
                    callback_data=f'change_rateclass,{message.chat.id}'
                )

                markup.add(admin_web, admin_change_rateclass)
                delete_prev_message(message)
                admin_stats_reply = bot.send_message(bot_admin,
                                                     show_text,
                                                     disable_web_page_preview=True, parse_mode='HTML',
                                                     reply_markup=markup)
                last_user_message[message.chat.id] = admin_stats_reply.message_id
                bot.send_message(bot_admin, 'Показываю меню', reply_markup=show_keyboard_buttons(message))
    except Exception as e:
        print(e)


@bot.callback_query_handler(func=lambda c: c.data.startswith("change_rateclass"))
def change_rateclass(c: CallbackQuery):
    callback_data = c.data.split(',')
    chat_id = int(callback_data[1])
    get_tgid = bot.send_message(chat_id=chat_id,
                                text='''
Отправь ID и новый тариф через запятую,
например: "12345678,prem"
Варианты:
Plus [club] - 75 Мбит/с
Pro [pro] - 150 Мбит/с
Premium [prem] - 500 Мбит/с
''')
    bot.register_next_step_handler(get_tgid, get_tgid_from_admin_input)
    bot.answer_callback_query(c.id)


def get_tgid_from_admin_input(message):
    try:
        tgid, rate_class = message.text.split(',')
    except Exception as e:
        bot.send_message(message.chat.id, f'def get_tgid_from_admin_input error: {e}')
    try:
        new_rate_class = change_rateclass_api(int(tgid), rate_class)
        new_rate_class_str = new_rate_class
        p = Accounts.objects.get(tgid=tgid)
        bot.send_message(bot_admin, f'''Пользователь
ID: {tgid}
Новый тариф: {new_rate_class_str}

''')
    except Exception as e:
        bot.send_dice(message.chat.id, f'Error in def get_tgid_from_admin_input:\n{e}')


def generate_vpn_settings(username_gen, chat_id, p, keyboard):
    try:
        vpn_settings = get_settings_api(username_gen, p.rateclass)
        p.vpn_name, p.vpn_password = vpn_settings
        p.save()
        bot.send_message(
            chat_id=chat_id,
            text=config.show_vpn_settings(p),
            parse_mode='HTML',
            disable_web_page_preview=True,
            reply_markup=keyboard)
    except Exception as e:
        print(e)
        bot.send_message(bot_admin, f'Ошибка API:\n{e}')


@bot.callback_query_handler(func=lambda c: c.data.startswith("get_settings"))
def get_settings(c: CallbackQuery):
    callback_data = c.data.split(',')
    chat_id = int(callback_data[1])
    try:
        p = Accounts.objects.get(tgid=chat_id)
        if p.has_access:
            if not p.vpn_password:
                if p.userlogin:
                    # Generate username as 'user_userlogin_tg-123456-id_dd_mm_yyyy'
                    username_gen = f'user_{p.userlogin}_tg-{p.tgid}-id_{timezone.now().strftime("%d_%m_%Y")}'
                    generate_vpn_settings(username_gen, chat_id, p, show_keyboard_buttons(c.message))
                else:
                    # Generate username as 'user_-tg-123456-id_dd_mm_yyyy'
                    username_gen = f'user_tg-{p.tgid}-id_{timezone.now().strftime("%d_%m_%Y")}'
                    generate_vpn_settings(username_gen, chat_id, p, show_keyboard_buttons(c.message))
            else:
                delete_prev_message(c.message)
                get_settings_text = bot.send_message(
                    chat_id=chat_id,
                    text=config.show_vpn_settings(p),
                    parse_mode='HTML',
                    disable_web_page_preview=True,
                    reply_markup=show_keyboard_buttons(c.message))
                last_user_message[c.message.chat.id] = get_settings_text.message_id
        else:
            bot.send_message(c.message.chat.id, config.password_is_wrong)
        bot.answer_callback_query(c.id)
    except Exception as e:
        print(f'callback_query: get_settings{e}')


def send_events(new_post, image):
    p = Accounts.objects.all()
    for user in p:
        print(user.tgid)
        try:
            if image:
                photo_path = image.path
                photo = open(photo_path, 'rb')
                bot.send_photo(chat_id=user.tgid, photo=photo, caption=new_post, parse_mode='HTML')
            else:
                bot.send_message(chat_id=user.tgid, text=new_post, disable_web_page_preview=True, parse_mode='HTML')
        except Exception as e:
            print(e)


class Command(BaseCommand):
    help = 'Implemented to Django application telegram bot setup command'
    if production:
        def handle(self, *args, **kwargs):
                while True:
                    try:
                        bot.polling(none_stop=True, timeout=30)
                    except requests.exceptions.ReadTimeout:
                        print('Read timeout exception. Retrying in 10 seconds...')
                        time.sleep(10)
    else:
        def handle(self, *args, **kwargs):
            bot.polling(none_stop=True)

