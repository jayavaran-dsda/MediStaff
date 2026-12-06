from datetime import timedelta, datetime, time
from decimal import Decimal
import random
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from workforce.models import Department, Staff, Attendance, Leave, Schedule, Activity

class Command(BaseCommand):
    help='Create fictional demonstration records. Re-running is idempotent; --refresh rebuilds only DEMO-owned operational records.'
    def add_arguments(self,parser): parser.add_argument('--refresh',action='store_true',help='Refresh only records belonging to marked DEMO employees. Never deletes employee accounts or unrelated records.')
    @transaction.atomic
    def handle(self,*args,**options):
        today=timezone.localdate(); rng=random.Random(42)
        definitions=[('Cardiology','heart-pulse','Supporting heart health through a connected specialist team.'),('Neurology','brain','A collaborative team supporting neurological care.'),('Orthopedics','bone','Coordinating the people behind movement and recovery.'),('Emergency','siren','Round-the-clock workforce coordination for urgent care.'),('Pediatrics','baby','A dedicated team supporting children and their families.'),('Radiology','scan','Connecting imaging professionals and daily operations.'),('Pharmacy','pill','A coordinated pharmacy team supporting hospital services.'),('General Medicine','stethoscope','People-centred coordination across general medicine.'),('Nursing','cross','Supporting the nursing professionals at the heart of care.'),('Administration','building-2','Keeping hospital teams organised, supported and connected.')]
        departments=[]
        for name,icon,description in definitions:
            dep,created=Department.objects.get_or_create(name=name,defaults={'icon':icon,'description':description,'is_demo':True});departments.append(dep)
        first=['Aarav','Riya','Arjun','Ananya','Vihaan','Diya','Aditya','Ishita','Kabir','Meera','Rohan','Kavya','Vikram','Priya','Sanjay','Nisha','Akash','Pooja','Rahul','Sneha','Kiran','Anjali','Dev','Neha','Varun','Tanvi','Ishan','Sana','Arun','Tara']
        last=['Sharma','Patel','Rao','Nair','Iyer','Menon','Singh','Reddy','Das','Kumar','Joshi','Pillai']
        clinical=[('Consultant','MBBS, MD'),('Staff Nurse','B.Sc Nursing'),('Medical Officer','MBBS')]
        specialty_roles={6:[('Pharmacist','B.Pharm'),('Pharmacy Assistant','D.Pharm'),('Pharmacy Coordinator','M.Pharm')],5:[('Radiologist','MBBS, MD Radiology'),('Radiology Technician','B.Sc Imaging Technology'),('Imaging Coordinator','B.Sc Radiography')],8:[('Staff Nurse','B.Sc Nursing'),('Nursing Supervisor','M.Sc Nursing'),('Nursing Educator','M.Sc Nursing')],9:[('HR Executive','MBA Human Resources'),('Operations Coordinator','MBA Hospital Administration'),('Administrative Officer','BBA')]} 
        employees=[]
        for i in range(60):
            employee_id=f'DEMO-{i+1:03}'
            designation,qualification=specialty_roles.get(i%10,clinical)[(i//10)%3]
            existing=Staff.objects.filter(employee_id=employee_id).first()
            if existing and not existing.is_demo: raise CommandError(f'{employee_id} belongs to an unmarked record; refusing to modify it.')
            employee,created=Staff.objects.get_or_create(employee_id=employee_id,defaults={'first_name':first[i%30],'last_name':last[(i//5+i+i//30)%12],'email':f'demo.employee{i+1}@example.invalid','phone':'','gender':'Prefer not to say','date_of_birth':today-timedelta(days=10000+i*70),'department':departments[i%10],'designation':designation,'qualification':qualification,'years_of_experience':2+i%14,'joining_date':today-timedelta(days=400+i*7),'salary':Decimal(35000+i*1500),'status':'Inactive' if i>=58 else 'Active','is_demo':True})
            employees.append(employee)
        if options['refresh']:
            # Explicit flag only. Other employees and all account credentials remain untouched.
            Attendance.objects.filter(staff__in=employees).delete();Schedule.objects.filter(staff__in=employees).delete();Leave.objects.filter(staff__in=employees).delete()
        if Attendance.objects.filter(staff__in=employees).exists() and not options['refresh']:
            self.stdout.write('Demo already populated. No operational records changed. Use --refresh to rebuild demo history relative to today.');return
        for i in range(35):
            employee=employees[i]
            status=['Approved','Pending','Rejected','Cancelled','Pending'][i%5]
            start=today+timedelta(days=(-8 if status=='Approved' else 2)+(i%4))
            if i==0:start=today
            leave=Leave(staff=employee,leave_type=['Sick Leave','Casual Leave','Annual Leave','Emergency Leave','Other'][i%5],start_date=start,end_date=start+timedelta(days=i%3),reason='Fictional demonstration request for a planned personal commitment.',status=status)
            leave.full_clean();leave.save()
        for employee in employees[:58]:
            for back in range(30):
                day=today-timedelta(days=back)
                if day<employee.joining_date:continue
                approved=Leave.objects.filter(staff=employee,status='Approved',start_date__lte=day,end_date__gte=day).exists()
                if not approved and rng.random()<.035:continue
                status='Leave' if approved else rng.choices(['Present','Late','Absent'],weights=[85,9,6])[0]
                # Today has status only; no fictional future timestamps.
                check_in=check_out=None
                if back>0 and status in ('Present','Late'):
                    check_in=timezone.make_aware(datetime.combine(day,time(9,20) if status=='Late' else time(8,0)))
                    check_out=check_in+timedelta(hours=8)
                Attendance.objects.get_or_create(staff=employee,date=day,defaults={'status':status,'check_in':check_in,'check_out':check_out,'remarks':'Fictional demonstration record'})
        for day_offset in range(14):
            day=today+timedelta(days=day_offset)
            # Stable time of day per person keeps adjacent overnight shifts separate.
            for i,employee in enumerate(employees[:58]):
                if (i+day_offset)%5==0:continue
                kind,start,end=[('Morning',time(6),time(14)),('Evening',time(14),time(22)),('Night',time(22),time(6))][i%3]
                shift=Schedule(staff=employee,shift_date=day,shift_type=kind,start_time=start,end_time=end)
                try:shift.full_clean()
                except Exception as exc:
                    from django.core.exceptions import ValidationError
                    if isinstance(exc,ValidationError):continue
                    raise
                shift.save()
        Activity.objects.create(actor=None,message='Fictional demonstration workforce prepared: 60 employees across 10 departments')
        self.stdout.write(self.style.SUCCESS('Demo ready. No passwords created. Run setup_demo_users for private role accounts.'))
