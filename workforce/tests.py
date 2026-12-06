from datetime import timedelta, datetime, time
from io import BytesIO, StringIO
import csv, tempfile
from pathlib import Path
from PIL import Image
from django.test import TestCase, Client, override_settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone
from .models import Department, Staff, Attendance, Leave, Schedule, Activity
from .services import review_leave, csv_safe
from .forms import StaffForm

class WorkforceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.today=timezone.localdate()
        cls.dep=Department.objects.create(name='Cardiology')
        cls.other_dep=Department.objects.create(name='Neurology')
        User=get_user_model()
        cls.admin=User.objects.create_user('admin',password='Testing-only!4827')
        cls.hr=User.objects.create_user('hr',password='Testing-only!4827')
        cls.user=User.objects.create_user('staff',password='Testing-only!4827')
        for user,role in [(cls.admin,'Administrator'),(cls.hr,'HR Manager'),(cls.user,'Staff Member')]:
            group,_=Group.objects.get_or_create(name=role);user.groups.add(group)
        cls.staff=Staff.objects.create(user=cls.user,employee_id='EMP-001',first_name='Riya',last_name='Patel',email='riya@example.invalid',department=cls.dep,designation='Consultant',joining_date=cls.today-timedelta(days=100),salary=100000)
        cls.other=Staff.objects.create(employee_id='EMP-002',first_name='Arjun',last_name='Rao',email='arjun@example.invalid',department=cls.other_dep,designation='Nurse',joining_date=cls.today-timedelta(days=100))
    def login(self,user=None):self.client.force_login(user or self.admin)
    def make_leave(self,staff=None,offset=1,status='Pending',days=1):
        return Leave.objects.create(staff=staff or self.staff,leave_type='Annual Leave',start_date=self.today+timedelta(days=offset),end_date=self.today+timedelta(days=offset+days-1),reason='Family time',status=status)
    def staff_payload(self,**changes):
        result={'employee_id':'EMP-NEW','first_name':'New','last_name':'Person','email':'new@example.invalid','department':self.dep.pk,'designation':'Doctor','years_of_experience':2,'joining_date':str(self.today),'salary':'50000','status':'Active'}
        result.update(changes);return result
    def test_public_and_protected_pages(self):
        self.assertEqual(self.client.get('/').status_code,200)
        self.assertEqual(self.client.get('/login/').status_code,200)
        for url in ['/dashboard/','/profile/','/reports/','/administration/','/manage/staff/']:
            self.assertEqual(self.client.get(url).status_code,302)
    def test_login_and_post_logout(self):
        response=self.client.post('/login/',{'username':'staff','password':'Testing-only!4827'})
        self.assertRedirects(response,'/dashboard/')
        self.assertEqual(self.client.get('/logout/').status_code,405)
        self.assertRedirects(self.client.post('/logout/'),'/')
    def test_failed_login_and_throttling(self):
        for _ in range(8):self.client.post('/login/',{'username':'staff','password':'wrong'})
        self.assertContains(self.client.post('/login/',{'username':'staff','password':'Testing-only!4827'}),'Too many attempts')
    def test_all_admin_pages_render(self):
        self.login()
        for path in ['/dashboard/','/profile/','/administration/','/reports/','/profile/password/']:
            with self.subTest(path=path):self.assertEqual(self.client.get(path).status_code,200)
        for kind in ['staff','departments','attendance','leaves','schedules']:
            with self.subTest(kind=kind):
                self.assertEqual(self.client.get(f'/manage/{kind}/').status_code,200)
                self.assertEqual(self.client.get(f'/manage/{kind}/new/').status_code,200)
                self.assertEqual(self.client.get('/reports/',{'report':kind}).status_code,200)
        self.assertEqual(self.client.get(f'/staff/{self.staff.pk}/').status_code,200)
    def test_staff_privacy_and_role_enforcement(self):
        self.login(self.user)
        for path in ['/reports/','/administration/','/manage/departments/','/manage/attendance/new/','/manage/schedules/new/','/manage/staff/new/']:
            with self.subTest(path=path):self.assertEqual(self.client.get(path).status_code,403)
        self.assertEqual(self.client.get(f'/staff/{self.other.pk}/').status_code,404)
        response=self.client.get(f'/staff/{self.staff.pk}/')
        self.assertEqual(response.status_code,200);self.assertNotContains(response,'Monthly salary')
        self.assertNotContains(self.client.get('/dashboard/'),'Arjun Rao')
    def test_hr_cannot_manage_departments_or_accounts(self):
        self.login(self.hr)
        self.assertEqual(self.client.get('/manage/departments/').status_code,200)
        self.assertEqual(self.client.get('/manage/departments/new/').status_code,403)
        self.assertEqual(self.client.post('/manage/departments/new/',{'name':'X'}).status_code,403)
        self.assertEqual(self.client.get('/administration/').status_code,403)
        self.assertEqual(self.client.get('/reports/').status_code,200)
    def test_staff_create_edit_archive_and_delete_empty(self):
        self.login()
        response=self.client.post('/manage/staff/new/',self.staff_payload())
        self.assertEqual(response.status_code,302)
        new=Staff.objects.get(employee_id='EMP-NEW')
        self.client.post(f'/manage/staff/{new.pk}/edit/',self.staff_payload(first_name='Updated'))
        new.refresh_from_db();self.assertEqual(new.first_name,'Updated')
        self.client.get(f'/manage/staff/{new.pk}/archive/');new.refresh_from_db();self.assertEqual(new.status,'Active')
        self.client.post(f'/manage/staff/{new.pk}/archive/');new.refresh_from_db();self.assertEqual(new.status,'Inactive')
        self.client.post(f'/manage/staff/{new.pk}/delete/');self.assertFalse(Staff.objects.filter(pk=new.pk).exists())
    def test_archive_disables_linked_login(self):
        self.login();self.client.post(f'/manage/staff/{self.staff.pk}/archive/')
        self.user.refresh_from_db();self.assertFalse(self.user.is_active)
    def test_staff_duplicate_id_and_email_case_insensitive(self):
        form=StaffForm(data=self.staff_payload(employee_id='emp-001',email='RIYA@EXAMPLE.INVALID'))
        self.assertFalse(form.is_valid());self.assertIn('employee_id',form.errors)
        form=StaffForm(data=self.staff_payload(email='RIYA@EXAMPLE.INVALID'))
        self.assertFalse(form.is_valid());self.assertIn('email',form.errors)
    def test_department_crud_and_protected_delete(self):
        self.login();self.client.post('/manage/departments/new/',{'name':'Empty','description':'Demo','icon':'heart-pulse'})
        empty=Department.objects.get(name='Empty')
        self.client.post(f'/manage/departments/{empty.pk}/edit/',{'name':'Renamed','description':'Demo','icon':'heart-pulse'})
        empty.refresh_from_db();self.assertEqual(empty.name,'Renamed')
        self.client.post(f'/manage/departments/{empty.pk}/delete/');self.assertFalse(Department.objects.filter(pk=empty.pk).exists())
        response=self.client.post(f'/manage/departments/{self.dep.pk}/delete/')
        self.assertEqual(response.status_code,200);self.assertTrue(Department.objects.filter(pk=self.dep.pk).exists())
    def test_staff_with_history_cannot_be_deleted(self):
        Attendance.objects.create(staff=self.staff,date=self.today,status='Present')
        self.staff.status='Inactive';self.staff.save();self.login()
        self.client.post(f'/manage/staff/{self.staff.pk}/delete/');self.assertTrue(Staff.objects.filter(pk=self.staff.pk).exists())
    def test_attendance_crud_and_duplicate(self):
        self.login();payload={'staff':self.staff.pk,'date':str(self.today),'status':'Present'}
        self.assertEqual(self.client.post('/manage/attendance/new/',payload).status_code,302)
        att=Attendance.objects.get(staff=self.staff)
        self.assertEqual(self.client.post('/manage/attendance/new/',payload).status_code,200)
        self.assertEqual(Attendance.objects.filter(staff=self.staff).count(),1)
        payload['status']='Late';self.client.post(f'/manage/attendance/{att.pk}/edit/',payload)
        att.refresh_from_db();self.assertEqual(att.status,'Late')
        self.client.post(f'/manage/attendance/{att.pk}/delete/');self.assertFalse(Attendance.objects.exists())
    def test_attendance_database_unique(self):
        Attendance.objects.create(staff=self.staff,date=self.today,status='Present')
        with self.assertRaises(IntegrityError),transaction.atomic():Attendance.objects.create(staff=self.staff,date=self.today,status='Late')
    def test_attendance_invalid_dates(self):
        for day in [self.today+timedelta(days=1),self.staff.joining_date-timedelta(days=1)]:
            with self.subTest(day=day),self.assertRaises(ValidationError):Attendance(staff=self.staff,date=day,status='Present').full_clean()
    def test_overnight_attendance_and_time_validation(self):
        day=self.today-timedelta(days=2);start=timezone.make_aware(datetime.combine(day,time(22)))
        att=Attendance(staff=self.staff,date=day,status='Present',check_in=start,check_out=start+timedelta(hours=8));att.full_clean()
        att.check_out=start-timedelta(hours=1)
        with self.assertRaises(ValidationError):att.full_clean()
        att.check_out=start+timedelta(hours=25)
        with self.assertRaises(ValidationError):att.full_clean()
        att.check_out=None;att.status='Absent'
        with self.assertRaises(ValidationError):att.full_clean()
    def test_dashboard_does_not_infer_absence(self):
        Attendance.objects.create(staff=self.staff,date=self.today,status='Late')
        self.login();response=self.client.get('/dashboard/')
        self.assertEqual(response.context['present'],1);self.assertEqual(response.context['late'],1)
        self.assertEqual(response.context['absent'],0);self.assertEqual(response.context['unrecorded'],1)
        self.assertEqual(response.context['attendance_rate'],50)
    def test_leave_approval_generates_elapsed_attendance(self):
        leave=self.make_leave(offset=-1,days=2);review_leave(leave.pk,self.admin,'approve');leave.refresh_from_db()
        self.assertEqual(leave.status,'Approved');self.assertEqual(Attendance.objects.filter(staff=self.staff,status='Leave').count(),2)
        with self.assertRaises(ValidationError):Attendance(staff=self.staff,date=self.today,status='Present').clean()
    def test_leave_attendance_requires_approved_leave(self):
        with self.assertRaises(ValidationError):Attendance(staff=self.staff,date=self.today,status='Leave').full_clean()
    def test_leave_overlap_and_dates(self):
        existing=self.make_leave();overlap=Leave(staff=self.staff,leave_type='Sick Leave',start_date=existing.start_date,end_date=existing.end_date,reason='Rest')
        with self.assertRaises(ValidationError):overlap.full_clean()
        overlap.end_date=overlap.start_date-timedelta(days=1)
        with self.assertRaises(ValidationError):overlap.full_clean()
    def test_leave_reject_cancel_and_staff_submit(self):
        self.login(self.user)
        payload={'staff':self.other.pk,'leave_type':'Sick Leave','start_date':str(self.today),'end_date':str(self.today),'reason':'Rest'}
        self.assertEqual(self.client.post('/manage/leaves/new/',payload).status_code,302)
        leave=Leave.objects.get();self.assertEqual(leave.staff_id,self.staff.pk)
        self.assertEqual(self.client.post(f'/manage/leaves/{leave.pk}/approve/').status_code,403)
        self.client.post(f'/manage/leaves/{leave.pk}/cancel/');leave.refresh_from_db();self.assertEqual(leave.status,'Cancelled')
        leave=self.make_leave();self.login(self.hr)
        self.client.post(f'/manage/leaves/{leave.pk}/reject/');leave.refresh_from_db();self.assertEqual(leave.status,'Rejected')
    def test_approved_leave_immutable_and_idor(self):
        leave=self.make_leave(status='Approved');other=self.make_leave(staff=self.other)
        self.login(self.user)
        self.assertEqual(self.client.get(f'/manage/leaves/{leave.pk}/edit/').status_code,403)
        self.assertEqual(self.client.post(f'/manage/leaves/{other.pk}/cancel/').status_code,404)
    def test_manager_cannot_review_own_leave(self):
        self.staff.user=self.hr;self.staff.save();leave=self.make_leave()
        with self.assertRaises(ValidationError):review_leave(leave.pk,self.hr,'approve')
    def test_leave_conflicts_with_attendance(self):
        Attendance.objects.create(staff=self.staff,date=self.today,status='Present');leave=self.make_leave(offset=0)
        with self.assertRaises(ValidationError):review_leave(leave.pk,self.admin,'approve')
        leave.refresh_from_db();self.assertEqual(leave.status,'Pending')
    def test_future_leave_no_future_attendance(self):
        leave=self.make_leave(offset=3);review_leave(leave.pk,self.admin,'approve');self.assertFalse(Attendance.objects.exists())
    def test_night_shift_overlap_next_day_and_leave(self):
        first=Schedule.objects.create(staff=self.staff,shift_date=self.today,shift_type='Night',start_time=time(22),end_time=time(6))
        overlap=Schedule(staff=self.staff,shift_date=self.today+timedelta(days=1),shift_type='Morning',start_time=time(5),end_time=time(13))
        with self.assertRaises(ValidationError):overlap.full_clean()
        overlap.start_time=time(6);overlap.full_clean()
        leave=self.make_leave(offset=1)
        with self.assertRaises(ValidationError):review_leave(leave.pk,self.admin,'approve')
        first.delete();review_leave(leave.pk,self.admin,'approve')
        with self.assertRaises(ValidationError):overlap.full_clean()
    def test_shift_crud_and_equal_times(self):
        self.login();payload={'staff':self.staff.pk,'shift_date':str(self.today),'shift_type':'Morning','start_time':'06:00','end_time':'14:00'}
        self.assertEqual(self.client.post('/manage/schedules/new/',payload).status_code,302)
        shift=Schedule.objects.get();payload['start_time']='07:00';self.client.post(f'/manage/schedules/{shift.pk}/edit/',payload)
        shift.refresh_from_db();self.assertEqual(shift.start_time,time(7))
        self.client.post(f'/manage/schedules/{shift.pk}/delete/');self.assertFalse(Schedule.objects.exists())
        shift.pk=None;shift.start_time=shift.end_time
        with self.assertRaises(ValidationError):shift.full_clean()
    def test_inactive_employee_cannot_receive_shift(self):
        self.staff.status='Inactive';self.staff.save()
        with self.assertRaises(ValidationError):Schedule(staff=self.staff,shift_date=self.today,shift_type='Morning',start_time=time(6),end_time=time(14)).full_clean()
    def test_reports_filters_csv_and_formula_protection(self):
        self.staff.first_name='=HYPERLINK("evil")';self.staff.save()
        Attendance.objects.create(staff=self.staff,date=self.today,status='Present');Attendance.objects.create(staff=self.other,date=self.today,status='Absent')
        self.login();response=self.client.get('/reports/',{'report':'attendance','department':self.dep.pk,'from':str(self.today),'to':str(self.today),'export':'csv'})
        self.assertEqual(response.status_code,200);rows=list(csv.reader(StringIO(response.content.decode('utf-8-sig'))))
        self.assertEqual(len(rows),2);self.assertTrue(rows[1][1].startswith("'="));self.assertNotIn('Arjun',response.content.decode())
        for value in ['=1+1',' +cmd','\tformula','@sum']:
            self.assertTrue(csv_safe(value).startswith("'"))
    def test_search_sort_filter_pagination(self):
        for i in range(14):Staff.objects.create(employee_id=f'T-{i}',first_name=f'Person {i}',last_name='Test',email=f'{i}@example.invalid',department=self.dep,designation='Nurse',joining_date=self.today)
        self.login();response=self.client.get('/manage/staff/',{'q':'Person','department':self.dep.pk,'status':'Active','sort':'-first_name','page':'2'})
        self.assertEqual(response.context['count'],14);self.assertEqual(len(response.context['page_obj']),2)
        self.assertNotContains(response,'Arjun Rao')
    def test_invalid_filters_do_not_crash(self):
        self.login()
        for kind in ['staff','departments','attendance','leaves','schedules']:
            self.assertEqual(self.client.get(f'/manage/{kind}/',{'department':'bad','date':'bad','from':'bad','to':'bad','page':'bad','sort':'malicious'}).status_code,200)
    def test_photo_upload_and_private_access(self):
        buffer=BytesIO();Image.new('RGB',(32,32),'teal').save(buffer,format='PNG')
        with tempfile.TemporaryDirectory() as temp,override_settings(MEDIA_ROOT=temp):
            self.login(self.user);response=self.client.post('/profile/',{'phone':'1234567890','address':'Fictional address','photo':SimpleUploadedFile('portrait.png',buffer.getvalue(),content_type='image/png')})
            self.assertEqual(response.status_code,302);self.staff.refresh_from_db();self.assertTrue(self.staff.photo.name)
            self.assertEqual(self.client.get(f'/staff/{self.staff.pk}/portrait/').status_code,200)
            stranger=get_user_model().objects.create_user('stranger');self.login(stranger)
            self.assertEqual(self.client.get(f'/staff/{self.staff.pk}/portrait/').status_code,404)
    def test_reject_fake_and_oversized_images(self):
        self.login(self.user)
        for image in [SimpleUploadedFile('bad.png',b'not an image',content_type='image/png'),SimpleUploadedFile('huge.png',b'x'*(2*1024*1024+1),content_type='image/png')]:
            response=self.client.post('/profile/',{'phone':'123','photo':image});self.assertEqual(response.status_code,200);self.assertTrue(response.context['form'].errors)
    def test_profile_cannot_change_salary_or_department(self):
        self.login(self.user);self.client.post('/profile/',{'phone':'1234567890','address':'New address','salary':'1','department':self.other_dep.pk})
        self.staff.refresh_from_db();self.assertEqual(self.staff.salary,100000);self.assertEqual(self.staff.department_id,self.dep.pk)
    def test_password_change_and_csrf(self):
        self.login(self.user);response=self.client.post('/profile/password/',{'old_password':'Testing-only!4827','new_password1':'Another-only!98241','new_password2':'Another-only!98241'})
        self.assertEqual(response.status_code,302);self.user.refresh_from_db();self.assertTrue(self.user.check_password('Another-only!98241'))
        client=Client(enforce_csrf_checks=True);client.force_login(self.admin)
        self.assertEqual(client.post('/manage/staff/new/',self.staff_payload()).status_code,403)
    def test_admin_account_creation_and_role_update(self):
        self.login();response=self.client.post('/administration/',{'username':'newhr','first_name':'New','last_name':'HR','email':'hr@example.invalid','role':'HR Manager','password1':'Brand-new-only!98241','password2':'Brand-new-only!98241'})
        self.assertEqual(response.status_code,302);created=get_user_model().objects.get(username='newhr')
        self.assertTrue(created.groups.filter(name='HR Manager').exists());self.assertFalse(created.is_superuser)
        self.client.post(f'/administration/{created.pk}/',{'role':'Administrator','active':'on'});created.refresh_from_db();self.assertTrue(created.groups.filter(name='Administrator').exists())
        self.assertEqual(self.client.post(f'/administration/{self.admin.pk}/',{'role':'Staff Member'}).status_code,403)
    @override_settings(DEBUG=False,SECURE_SSL_REDIRECT=False)
    def test_custom_errors(self):
        self.assertContains(self.client.get('/not-a-page/'),'A little off the rounds',status_code=404)
        self.login(self.user);self.assertContains(self.client.get('/reports/'),'This space needs permission',status_code=403)
    def test_seed_idempotent_refresh_preserves_other_data(self):
        output=StringIO();call_command('seed_demo',stdout=output)
        self.assertEqual(Staff.objects.filter(is_demo=True).count(),60)
        before=(Staff.objects.count(),Attendance.objects.count(),Leave.objects.count(),Schedule.objects.count())
        call_command('seed_demo',stdout=output);self.assertEqual(before,(Staff.objects.count(),Attendance.objects.count(),Leave.objects.count(),Schedule.objects.count()))
        own=Attendance.objects.create(staff=self.staff,date=self.today,status='Present')
        call_command('seed_demo',refresh=True,stdout=output)
        self.assertTrue(Attendance.objects.filter(pk=own.pk,staff=self.staff).exists());self.assertTrue(Staff.objects.filter(pk=self.staff.pk,is_demo=False).exists())
    def test_sync_leave_attendance_idempotent(self):
        self.make_leave(offset=-2,status='Approved',days=3)
        call_command('sync_leave_attendance',stdout=StringIO());call_command('sync_leave_attendance',stdout=StringIO())
        self.assertEqual(Attendance.objects.count(),3)

    def test_invalid_required_fields_return_form_errors(self):
        self.login()
        response=self.client.post('/manage/staff/new/',{'date_of_birth':'1990-01-01'})
        self.assertEqual(response.status_code,200)
        self.assertTrue(response.context['form'].errors)
    def test_portrait_path_is_protected(self):
        self.staff.photo='portraits/example.png';self.staff.save()
        self.assertEqual(self.client.get('/private-media/portraits/example.png').status_code,302)
        stranger=get_user_model().objects.create_user('other-viewer')
        self.login(stranger)
        self.assertEqual(self.client.get('/private-media/portraits/example.png').status_code,404)
