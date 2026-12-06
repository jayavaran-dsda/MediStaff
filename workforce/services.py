from datetime import timedelta
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from .models import Staff, Leave, Attendance, Activity
from .permissions import require_manager

@transaction.atomic
def review_leave(leave_id, actor, action):
    require_manager(actor)
    initial=Leave.objects.get(pk=leave_id)
    Staff.objects.select_for_update().get(pk=initial.staff_id)
    leave=Leave.objects.select_for_update().get(pk=leave_id)
    if leave.status != 'Pending': raise ValidationError('Only pending requests can be reviewed.')
    if leave.staff.user_id == actor.pk: raise ValidationError('A manager cannot approve or reject their own leave; another manager must review it.')
    leave.status={'approve':'Approved','reject':'Rejected'}[action]
    leave.reviewed_by=actor; leave.reviewed_at=timezone.now()
    leave.full_clean(); leave.save()
    if action=='approve':
        day=leave.start_date
        while day <= min(leave.end_date,timezone.localdate()):
            Attendance.objects.update_or_create(staff=leave.staff,date=day,defaults={'status':'Leave','check_in':None,'check_out':None,'remarks':'Approved leave'})
            day += timedelta(days=1)
    Activity.objects.create(actor=actor,message=f'{leave.status} leave for {leave.staff.employee_id}')
    return leave

def csv_safe(value):
    value=str(value if value is not None else '')
    if value.startswith(('\t','\r','\n')) or value.lstrip().startswith(('=','+','-','@')): return "'"+value
    return value
