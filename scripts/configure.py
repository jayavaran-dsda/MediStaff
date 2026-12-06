"""Create a private .env exactly once; never print or replace credentials."""
import argparse
import getpass
import json
import re
import secrets
from pathlib import Path
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--production',action='store_true')
parser.add_argument('--host',default='')
parser.add_argument('--mysql',action='store_true',help='Prompt for local MySQL connection details')
args=parser.parse_args()
root=Path(__file__).resolve().parent.parent
target=root/'.env'
if target.exists():raise SystemExit('.env already exists and was left unchanged. Edit it manually if necessary.')
if args.production and not re.fullmatch(r'[a-zA-Z0-9.-]+',args.host):raise SystemExit('Production requires --host YOUR_USERNAME.pythonanywhere.com (hostname only).')
values={'DJANGO_DEBUG':'False' if args.production else 'True','DJANGO_SECRET_KEY':secrets.token_urlsafe(64),'DJANGO_ALLOWED_HOSTS':args.host if args.production else 'localhost,127.0.0.1','DJANGO_CSRF_TRUSTED_ORIGINS':f'https://{args.host}' if args.production else '', 'DB_ENGINE':'mysql' if args.mysql else 'sqlite','DJANGO_TIME_ZONE':'Asia/Kolkata'}
if args.mysql:
    values.update({'DB_NAME':input('Database name [medistaff]: ').strip() or 'medistaff','DB_USER':input('Database user [medistaff]: ').strip() or 'medistaff','DB_PASSWORD':getpass.getpass('Database password (hidden): '),'DB_HOST':input('Database host [127.0.0.1]: ').strip() or '127.0.0.1','DB_PORT':input('Database port [3306]: ').strip() or '3306'})
with target.open('x',encoding='utf-8') as output:
    for key,value in values.items():output.write(f'{key}={json.dumps(value)}\n')
try:target.chmod(0o600)
except OSError:pass
print('Private .env created. Next: python manage.py migrate')
