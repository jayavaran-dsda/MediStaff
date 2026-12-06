import getpass
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.management.base import BaseCommand, CommandError
from django.core.exceptions import ValidationError
from django.db import transaction
from workforce.models import Staff

class Command(BaseCommand):
    help='Interactively create demo_admin, demo_hr and demo_staff. Existing passwords and users are never overwritten.'
    @transaction.atomic
    def handle(self,*args,**options):
        User=get_user_model()
        employee=Staff.objects.filter(employee_id='DEMO-001',is_demo=True).first()
        if not employee:raise CommandError('Run seed_demo first.')
        for username,role in [('demo_admin','Administrator'),('demo_hr','HR Manager'),('demo_staff','Staff Member')]:
            if User.objects.filter(username=username).exists():
                self.stdout.write(f'{username} already exists; left unchanged.');continue
            self.stdout.write(f'Create private {role} account: {username}')
            password=getpass.getpass('Choose a strong password (hidden): ')
            confirmation=getpass.getpass('Repeat password (hidden): ')
            if password!=confirmation:raise CommandError('Passwords do not match; no accounts created.')
            user=User(username=username,first_name={'demo_admin':'Aarav','demo_hr':'Meera','demo_staff':employee.first_name}[username])
            try:validate_password(password,user)
            except ValidationError as exc:raise CommandError(' '.join(exc.messages))
            user.set_password(password);user.save();group,_=Group.objects.get_or_create(name=role);user.groups.add(group)
            if role=='Staff Member':
                if employee.user_id:raise CommandError('DEMO-001 is already linked to another user. No changes saved.')
                employee.user=user;employee.save(update_fields=['user'])
        self.stdout.write(self.style.SUCCESS('Private demo accounts are ready. Do not publish their passwords.'))
