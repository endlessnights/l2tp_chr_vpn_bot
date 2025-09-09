import re
import string
import ros_api
import secrets
from ...models import Accounts


def extract_tg_id(input_string):
    match = re.search(r'tg-(\d+)-id', input_string)

    if match:
        tg_id_value = match.group(1)
        return tg_id_value
    else:
        return None


def password_gen(chat_count):
    alphabet = string.ascii_letters + string.digits
    password = ''.join(secrets.choice(alphabet) for i in range(chat_count))
    return password


def get_settings_api(username, rateclass):
    router = ros_api.Api('chr_server_address',
                         user='chr_username',
                         password='chr_password',
                         port='your_api_port',
                         use_ssl=True,
                         timeout=1)
    user_tgid = extract_tg_id(username)
    p = Accounts.objects.get(tgid=user_tgid)
    if rateclass == 'plus':
        profile = 'l2tp_plus'
    elif rateclass == 'pro':
        profile = 'l2tp_pro'
    elif rateclass == 'prem':
        profile = 'l2tp_prem'
    vpn_password = password_gen(12)
    try:
        router.talk(f'/ppp/secret/add\n=name={username}\n=password={vpn_password}\n=service=l2tp\n=profile={profile}')

        return username, vpn_password
    except Exception as e:
        if 'secret with the same name already exists' in str(e):
            print('Secret with the same name already exists')
        else:
            print(e)


def get_stats_api(p):
    pass


#   Testing
def change_rateclass_api(user_tgid, new_rateclass):
    p = Accounts.objects.get(tgid=user_tgid)
    if new_rateclass == 'plus':
        rateclass = 'l2tp_plus'
    elif new_rateclass == 'pro':
        rateclass = 'l2tp_pro'
    elif new_rateclass == 'prem':
        rateclass = 'l2tp_prem'
    router = ros_api.Api('chr_server_address',
                         user='chr_username',
                         password='chr_password',
                         port='your_api_port',
                         use_ssl=True,
                         timeout=1)
    try:
        router.talk(f'/ppp/secret/set\n=numbers={p.vpn_name}\n=profile={rateclass}')
        p.rateclass = new_rateclass
        p.save()

        return new_rateclass
    except Exception as e:
        if 'Profile with the same name already exists' in str(e):
            print('Secret with the same name already exists')
        else:
            print(e)

