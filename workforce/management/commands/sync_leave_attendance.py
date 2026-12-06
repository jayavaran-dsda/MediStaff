from datetime import timedelta
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from workforce.models import Leave, Attendance
class Command(BaseCommand):
    help='Materialize elapsed approved leave days without overwriting existing attendance. No scheduled worker required.'
    @transaction.atomic
    def handle(self,*args,**kwargs):
        created=0
        for leave in Leave.objects.filter(status='Approved',start_date__lte=timezone.localdate()).select_related('staff'):
            day=leave.start_date
            while day<=min(leave.end_date,timezone.localdate()):
                _,new=Attendance.objects.get_or_create(staff=leave.staff,date=day,defaults={'status':'Leave','remarks':'Approved leave'})
                created+=int(new);day+=timedelta(days=1)
        self.stdout.write(f'{created} leave attendance records created; existing records preserved.')
