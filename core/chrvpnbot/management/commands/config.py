import requests
from telebot import types
from ...models import Accounts

start_text_new = '''
Привет, {}
Этот Бот выдает настройки L2TP+IPsec.
'''

start_text = '''
Привет, {}
Этот Бот выдает настройки L2TP+IPsec.
'''

password_is_wrong = 'Пароль введен неверно, нажмите /start , чтобы начать сначала.'

get_settings_button = 'Получить настройки VPN'
my_settings_button = 'Мои настройки VPN'

keyboard_settings = 'Мои настройки'
keyboard_change_rateclass = 'Сменить тарифный план'
keyboard_admin = 'Администрирование'


def change_rateclass_text(p):
    text = f'''
Отправьте в ЛС админа следующие данные для смены тарифа
<code>
TGID: {p.tgid}
VPN_Name: {p.vpn_name}
Rate: {p.rateclass}
</code>

А также укажите желаемый тарифный план на который хотите перейти:

Plus - 80 Мбит/с - 600 руб/год
Pro - 200 Мбит/с - 1200 руб/год
Premium - 500 Мбит/с - 2400 руб/год
Варианты оплаты: СБП, YooMoney (Яндекс.Деньги), TonCoin, USDT
'''
    return text


def show_vpn_settings(p):
    vpn_settings = f'''
Настройки L2TP+IPsec:
    
Ваш тарифный план: {p.rateclass} 
Адрес сервера: <code>example.com</code>
Логин: <code>{p.vpn_name}</code>
Пароль: <code>{p.vpn_password}</code>
Общий ключ: <code>shared_key</code>

Нажмите на содержимое и оно автоматически скопируется в буфер обмена.
'''
    return vpn_settings


def show_vpn_stats(p):
    vpn_stats = 'nothing'
    return vpn_stats


def show_admin_stats(message, bot, bot_admin):
    server_ip = ''
    if message.chat.id == bot_admin:
        url = 'https://ifconfig.me/ip'
        response = requests.get(url)
        if response.status_code == 200:
            server_ip = response.text
        else:
            if response.status_code == 200:
                response = requests.get('http://api.ipify.org')
                server_ip = response.text
        show_text = f'''
Привет, <i>админ</i>!

Пользователей: <b>{Accounts.objects.all().count()}</b>
Plus: <b>{Accounts.objects.filter(rateclass='plus').count()}</b>
Pro: <b>{Accounts.objects.filter(rateclass='pro').count()}</b>
Premium: <b>{Accounts.objects.filter(rateclass='prem').count()}</b>
Без доступа: <b>{Accounts.objects.filter(has_access=False).count()}</b>
    '''

        return show_text, server_ip


friends_password = 'friends_password'
