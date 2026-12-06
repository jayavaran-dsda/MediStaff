from datetime import datetime, timedelta
from uuid import uuid4
from django.db import models
from django.db.models import Q
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator, FileExtensionValidator, RegexValidator
from django.utils import timezone

def portrait_path(instance, filename):
    return f'portraits/{uuid4().hex}.{filename.rsplit(".",1)[-1].lower()}'

def validate_portrait(file):
    if file.size > 2 * 1024 * 1024: raise ValidationError('Use an image smaller than 2 MB.')
    from PIL import Image
    try:
        file.seek(0)
        im = Image.open(file)
        if im.format not in ('JPEG','PNG','WEBP') or im.width * im.height > 16000000:
            raise ValidationError('Use a JPEG, PNG or WebP image up to 16 megapixels.')
        im.verify()
    except ValidationError: raise
    except Exception: raise ValidationError('The uploaded file is not a valid image.')
    finally: file.seek(0)

class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=30, choices=[(v,v.title()) for v in ['heart-pulse','brain','bone','siren','baby','scan','pill','stethoscope','cross','building-2']], default='heart-pulse')
    is_demo = models.BooleanField(default=False, editable=False)
    class Meta: ordering = ['name']
    def __str__(self): return self.name

class Staff(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='staff_profile')
    employee_id = models.CharField(max_length=30, unique=True)
    first_name = models.CharField(max_length=60)
    last_name = models.CharField(max_length=60)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True, validators=[RegexValidator(r'^[+0-9() -]{7,20}$','Enter 7–20 phone characters using digits, spaces, +, - or parentheses.')])
    gender = models.CharField(max_length=20, choices=[('Female','Female'),('Male','Male'),('Other','Other'),('Prefer not to say','Prefer not to say')], blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    address = models.TextField(blank=True)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name='staff')
    designation = models.CharField(max_length=100)
    qualification = models.CharField(max_length=150, blank=True)
    years_of_experience = models.PositiveSmallIntegerField(default=0, validators=[MaxValueValidator(70)])
    joining_date = models.DateField(default=timezone.localdate)
    salary = models.DecimalField(max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    status = models.CharField(max_length=10, choices=[('Active','Active'),('Inactive','Inactive')], default='Active')
    photo = models.ImageField(upload_to=portrait_path, blank=True, validators=[FileExtensionValidator(['jpg','jpeg','png','webp']),validate_portrait])
    is_demo = models.BooleanField(default=False, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ['first_name','last_name']
        indexes = [models.Index(fields=['status','department'])]
    def __str__(self): return f'{self.first_name} {self.last_name}'
    @property
    def initials(self): return (self.first_name[:1]+self.last_name[:1]).upper()
    def clean(self):
        self.email = self.email.lower().strip()
        self.employee_id = self.employee_id.upper().strip()
        if Staff.objects.exclude(pk=self.pk).filter(email__iexact=self.email).exists(): raise ValidationError({'email':'This email is already assigned.'})
        if Staff.objects.exclude(pk=self.pk).filter(employee_id__iexact=self.employee_id).exists(): raise ValidationError({'employee_id':'This employee ID already exists.'})
        if self.date_of_birth and (self.date_of_birth >= timezone.localdate() or (self.joining_date and self.date_of_birth >= self.joining_date)):
            raise ValidationError({'date_of_birth':'Birth date must precede today and joining date.'})

class Attendance(models.Model):
    staff = models.ForeignKey(Staff, on_delete=models.PROTECT, related_name='attendance')
    date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=10, choices=[(v,v) for v in ['Present','Absent','Late','Leave']])
    check_in = models.DateTimeField(null=True, blank=True)
    check_out = models.DateTimeField(null=True, blank=True)
    remarks = models.CharField(max_length=250, blank=True)
    class Meta:
        ordering = ['-date','staff__first_name']
        constraints = [models.UniqueConstraint(fields=['staff','date'], name='unique_staff_attendance_day')]
        indexes = [models.Index(fields=['date','status'])]
    def __str__(self): return f'{self.staff} · {self.date}'
    def clean(self):
        if not self.date or not self.staff_id: return
        if self.date > timezone.localdate(): raise ValidationError({'date':'Attendance cannot be recorded in the future.'})
        if self.date < self.staff.joining_date: raise ValidationError({'date':'Date precedes the employee joining date.'})
        approved = Leave.objects.filter(staff_id=self.staff_id,status='Approved',start_date__lte=self.date,end_date__gte=self.date).exists()
        if approved and self.status != 'Leave': raise ValidationError({'status':'An approved leave covers this date.'})
        if self.status == 'Leave' and not approved: raise ValidationError({'status':'Approve a leave request for this date first.'})
        if self.status in ('Leave','Absent') and (self.check_in or self.check_out): raise ValidationError('Absent / leave records cannot have check-in or check-out times.')
        if self.check_out and not self.check_in: raise ValidationError({'check_out':'Enter check-in first.'})
        if self.check_in:
            if timezone.localtime(self.check_in).date() != self.date: raise ValidationError({'check_in':'Check-in must be on the attendance date.'})
            if self.check_in > timezone.now(): raise ValidationError({'check_in':'Check-in cannot be in the future.'})
        if self.check_out:
            if self.check_out <= self.check_in or self.check_out-self.check_in > timedelta(hours=24): raise ValidationError({'check_out':'Check-out must follow check-in by no more than 24 hours; next-day checkout is supported.'})
            if self.check_out > timezone.now(): raise ValidationError({'check_out':'Check-out cannot be in the future.'})

class Leave(models.Model):
    staff = models.ForeignKey(Staff, on_delete=models.PROTECT, related_name='leaves')
    leave_type = models.CharField(max_length=20, choices=[(v,v) for v in ['Sick Leave','Casual Leave','Annual Leave','Emergency Leave','Other']])
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField(max_length=1000)
    status = models.CharField(max_length=12, choices=[(v,v) for v in ['Pending','Approved','Rejected','Cancelled']], default='Pending')
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='reviewed_leaves')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['start_date','end_date','status'])]
    def __str__(self): return f'{self.staff} · {self.leave_type}'
    @property
    def duration(self): return (self.end_date-self.start_date).days+1
    def clean(self):
        if not self.start_date or not self.end_date or not self.staff_id: return
        if self.end_date < self.start_date: raise ValidationError({'end_date':'End date must be on or after start date.'})
        if self.start_date < self.staff.joining_date: raise ValidationError({'start_date':'Leave cannot precede joining date.'})
        if self.duration > 366: raise ValidationError('A single leave request cannot exceed 366 days.')
        if self.status in ('Pending','Approved') and Leave.objects.filter(staff_id=self.staff_id,status__in=['Pending','Approved'],start_date__lte=self.end_date,end_date__gte=self.start_date).exclude(pk=self.pk).exists():
            raise ValidationError('This employee already has an overlapping pending or approved leave.')
        if self.status == 'Approved':
            if Attendance.objects.filter(staff_id=self.staff_id,date__range=(self.start_date,self.end_date),status__in=['Present','Late']).exists(): raise ValidationError('Recorded attendance conflicts with this leave. Resolve it before approving.')
            lower = timezone.make_aware(datetime.combine(self.start_date,datetime.min.time()))
            upper = timezone.make_aware(datetime.combine(self.end_date+timedelta(days=1),datetime.min.time()))
            for shift in Schedule.objects.filter(staff_id=self.staff_id,shift_date__range=(self.start_date-timedelta(days=1),self.end_date)):
                if shift.starts_at < upper and shift.ends_at > lower: raise ValidationError('A scheduled shift overlaps this leave. Reassign or remove the shift before approving.')

class Schedule(models.Model):
    staff = models.ForeignKey(Staff, on_delete=models.PROTECT, related_name='schedules')
    shift_date = models.DateField(default=timezone.localdate)
    shift_type = models.CharField(max_length=10, choices=[(v,v) for v in ['Morning','Evening','Night']])
    start_time = models.TimeField()
    end_time = models.TimeField()
    class Meta:
        ordering = ['shift_date','start_time']
        indexes = [models.Index(fields=['shift_date','shift_type'])]
    def __str__(self): return f'{self.staff} · {self.shift_type}'
    @property
    def starts_at(self): return timezone.make_aware(datetime.combine(self.shift_date,self.start_time))
    @property
    def ends_at(self):
        end = datetime.combine(self.shift_date,self.end_time)
        if self.end_time < self.start_time: end += timedelta(days=1)
        return timezone.make_aware(end)
    @property
    def overnight(self): return self.end_time < self.start_time
    def clean(self):
        if not all([self.staff_id,self.shift_date,self.start_time,self.end_time]): return
        if self.start_time == self.end_time: raise ValidationError('Shift start and end must differ.')
        if self.staff.status != 'Active': raise ValidationError('Only active employees can receive shifts.')
        if self.shift_date < self.staff.joining_date: raise ValidationError('Shift cannot precede joining date.')
        for other in Schedule.objects.filter(staff_id=self.staff_id,shift_date__range=(self.shift_date-timedelta(days=1),self.shift_date+timedelta(days=1))).exclude(pk=self.pk):
            if self.starts_at < other.ends_at and self.ends_at > other.starts_at: raise ValidationError('This shift overlaps another assignment, including an overnight shift.')
        for leave in Leave.objects.filter(staff_id=self.staff_id,status='Approved',start_date__lte=self.ends_at.date(),end_date__gte=self.shift_date):
            lo=timezone.make_aware(datetime.combine(leave.start_date,datetime.min.time()))
            hi=timezone.make_aware(datetime.combine(leave.end_date+timedelta(days=1),datetime.min.time()))
            if self.starts_at < hi and self.ends_at > lo: raise ValidationError('This shift conflicts with approved leave.')

class Activity(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL,null=True,on_delete=models.SET_NULL)
    message = models.CharField(max_length=250)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering=['-created_at']

class LoginAttempt(models.Model):
    key = models.CharField(max_length=64,unique=True)
    count = models.PositiveIntegerField(default=0)
    since = models.DateTimeField(default=timezone.now)
