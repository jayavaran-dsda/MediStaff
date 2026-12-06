import csv, hashlib
from datetime import date, timedelta
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction, IntegrityError
from django.db.models import Q, Count
from django.db.models.deletion import ProtectedError
from django.http import HttpResponse, FileResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils import timezone
from .models import Staff, Department, Attendance, Leave, Schedule, Activity, LoginAttempt
from .forms import StaffForm, DepartmentForm, AttendanceForm, LeaveForm, ScheduleForm, ProfileForm, AccountForm
from .permissions import is_manager, require_manager, require_admin, role
from .services import review_leave, csv_safe

MODULES={
 'staff':(Staff,StaffForm,'Staff directory','People behind exceptional care.'),
 'departments':(Department,DepartmentForm,'Departments','Specialist teams. One connected hospital.'),
 'attendance':(Attendance,AttendanceForm,'Attendance','A clear picture of every working day.'),
 'leaves':(Leave,LeaveForm,'Leave requests','Space to recharge. Coverage you can count on.'),
 'schedules':(Schedule,ScheduleForm,'Shift planner','The right people, in the right place.')}

class SecureLoginView(LoginView):
    template_name='registration/login.html'
    redirect_authenticated_user=True
    def post(self,request,*args,**kwargs):
        # A shared database counter works across WSGI workers; do not trust forwarded IP headers.
        self.attempt_key=hashlib.sha256(request.POST.get('username','').strip().lower().encode()).hexdigest()
        with transaction.atomic():
            attempt,_=LoginAttempt.objects.select_for_update().get_or_create(key=self.attempt_key)
            if timezone.now()-attempt.since > timedelta(minutes=15):
                attempt.count=0; attempt.since=timezone.now()
            if attempt.count >= 8:
                form=self.get_form(); form.add_error(None,'Too many attempts. Try again in 15 minutes.')
                return self.form_invalid(form)
            attempt.count+=1; attempt.save()
        return super().post(request,*args,**kwargs)
    def form_valid(self,form):
        LoginAttempt.objects.filter(key=self.attempt_key).delete()
        return super().form_valid(form)

def home(request): return render(request,'home.html')
def scope(request,kind):
    model=MODULES[kind][0]
    qs=model.objects.all()
    if kind=='staff': qs=qs.select_related('department','user')
    elif kind=='departments': qs=qs.annotate(employee_count=Count('staff')).order_by('name')
    else: qs=qs.select_related('staff','staff__department')
    if not is_manager(request.user):
        if kind=='departments': raise PermissionDenied
        qs=qs.filter(**({'user':request.user} if kind=='staff' else {'staff__user':request.user}))
    return qs

def filters(request,kind,qs):
    p=request.GET; q=p.get('q','').strip()
    if q:
        if kind=='departments': qs=qs.filter(Q(name__icontains=q)|Q(description__icontains=q))
        else:
            prefix='' if kind=='staff' else 'staff__'
            qs=qs.filter(Q(**{prefix+'first_name__icontains':q})|Q(**{prefix+'last_name__icontains':q})|Q(**{prefix+'employee_id__icontains':q}))
    dep=p.get('department','')
    if dep.isdigit() and kind!='departments': qs=qs.filter(**{('department_id' if kind=='staff' else 'staff__department_id'):dep})
    if p.get('status') and kind not in ('departments','schedules'): qs=qs.filter(status=p['status'])
    if p.get('shift') and kind=='schedules': qs=qs.filter(shift_type=p['shift'])
    field={'attendance':'date','leaves':'start_date','schedules':'shift_date','staff':'joining_date'}.get(kind)
    for key,lookup in [('from', 'gte'),('to','lte')]:
        if field and p.get(key):
            try: value=date.fromisoformat(p[key]); qs=qs.filter(**{field+'__'+lookup:value})
            except ValueError: pass
    if p.get('date') and kind in ('attendance','schedules'):
        try: qs=qs.filter(**{field:date.fromisoformat(p['date'])})
        except ValueError: pass
    allowed={'staff':['first_name','-first_name','employee_id','-joining_date'],'departments':['name','-name'],'attendance':['-date','date'],'leaves':['-created_at','start_date'],'schedules':['shift_date','-shift_date']}
    if p.get('sort') in allowed[kind]: qs=qs.order_by(p['sort'])
    return qs

@login_required
def dashboard(request):
    today=timezone.localdate(); people=scope(request,'staff'); att=scope(request,'attendance'); leaves=scope(request,'leaves'); shifts=scope(request,'schedules')
    eligible=people.filter(status='Active',joining_date__lte=today)
    recorded=att.filter(date=today,staff__in=eligible)
    onleave=leaves.filter(status='Approved',start_date__lte=today,end_date__gte=today,staff__in=eligible)
    covered=set(recorded.values_list('staff_id',flat=True))|set(onleave.values_list('staff_id',flat=True))
    present=recorded.filter(status__in=['Present','Late']).count()
    total=eligible.count(); trend=[]; labels=[]
    for i in range(6,-1,-1):
        day=today-timedelta(days=i); labels.append(day.strftime('%a'))
        trend.append(att.filter(date=day,status__in=['Present','Late']).count())
    distribution=list(people.values('department__name').annotate(n=Count('id')).order_by('department__name'))
    chart={'labels':labels,'attendance':trend,'departments':[d['department__name'] for d in distribution],'counts':[d['n'] for d in distribution],'leaveLabels':['Pending','Approved','Rejected','Cancelled'],'leaveCounts':[leaves.filter(status=s).count() for s in ['Pending','Approved','Rejected','Cancelled']]}
    return render(request,'workforce/dashboard.html',{'title':'Workforce overview','today':today,'total':people.count(),'active':people.filter(status='Active').count(),'inactive':people.filter(status='Inactive').count(),'department_count':people.values('department').distinct().count(),'present':present,'absent':recorded.filter(status='Absent').count(),'late':recorded.filter(status='Late').count(),'on_leave':onleave.count(),'unrecorded':max(0,total-len(covered)),'pending':leaves.filter(status='Pending').count(),'attendance_rate':round(present/total*100) if total else 0,'eligible':total,'chart_data':chart,'recent':people.order_by('-created_at')[:5],'upcoming':shifts.filter(shift_date__gte=today)[:5],'activities':Activity.objects.select_related('actor')[:6] if is_manager(request.user) else [],'departments':Department.objects.annotate(employee_count=Count('staff')) if is_manager(request.user) else []})

@login_required
def listing(request,kind):
    if kind not in MODULES: raise Http404
    if kind=='staff' and not is_manager(request.user): return redirect('profile')
    qs=filters(request,kind,scope(request,kind)); count=qs.count()
    page=Paginator(qs,12).get_page(request.GET.get('page'))
    params=request.GET.copy(); params.pop('page',None)
    statuses={'staff':['Active','Inactive'],'attendance':['Present','Absent','Late','Leave'],'leaves':['Pending','Approved','Rejected','Cancelled']}.get(kind,[])
    week=[]
    if kind=='schedules':
        try: anchor=date.fromisoformat(request.GET.get('week',''))
        except ValueError: anchor=timezone.localdate()
        start=anchor-timedelta(days=anchor.weekday())
        for i in range(7):
            day=start+timedelta(days=i)
            week.append({'date':day,'shifts':list(qs.filter(shift_date=day)[:25]),'count':qs.filter(shift_date=day).count()})
        params_prev=request.GET.copy(); params_prev['week']=(start-timedelta(days=7)).isoformat();params_prev.pop('page',None)
        params_next=request.GET.copy(); params_next['week']=(start+timedelta(days=7)).isoformat();params_next.pop('page',None)
    return render(request,'workforce/list.html',{'title':MODULES[kind][2],'subtitle':MODULES[kind][3],'kind':kind,'page_obj':page,'count':count,'query_string':params.urlencode(),'statuses':statuses,'record_summary':list(qs.order_by().values('status').annotate(total=Count('pk'))) if kind in ('attendance','leaves') else [],'departments':Department.objects.all() if is_manager(request.user) else [],'week':week,'previous_week':params_prev.urlencode() if week else '', 'next_week':params_next.urlencode() if week else ''})

@login_required
def edit(request,kind,pk=None):
    if kind not in MODULES: raise Http404
    if kind=='departments': require_admin(request.user)
    elif kind!='leaves': require_manager(request.user)
    model,formclass,title,_=MODULES[kind]
    obj=get_object_or_404(scope(request,kind),pk=pk) if pk else None
    if kind=='leaves' and obj and obj.status!='Pending': raise PermissionDenied('Only pending requests can be edited.')
    if kind=='staff' and obj and obj.user_id and role(obj.user)=='Administrator' and role(request.user)!='Administrator': raise PermissionDenied
    if request.method=='POST':
        form=formclass(request.POST,request.FILES,instance=obj)
    else: form=formclass(instance=obj)
    if kind=='leaves' and not is_manager(request.user):
        own=Staff.objects.filter(user=request.user,status='Active').first()
        if not own: raise PermissionDenied('Your account needs an active linked employee profile.')
        form.fields['staff'].queryset=Staff.objects.filter(pk=own.pk)
        form.fields['staff'].initial=own; form.fields['staff'].disabled=True
    if request.method=='POST' and form.is_valid():
        try:
            with transaction.atomic():
                record=form.save(commit=False)
                if kind in ('attendance','leaves','schedules'):
                    Staff.objects.select_for_update().get(pk=record.staff_id)
                    if obj and kind=='leaves' and Leave.objects.get(pk=obj.pk).status!='Pending': raise ValidationError('This leave has already been reviewed.')
                if kind=='staff' and record.user_id==request.user.pk and record.status=='Inactive': raise ValidationError('You cannot deactivate your own linked employee.')
                record.full_clean(); record.save(); form.save_m2m()
                if kind=='staff' and record.user_id and record.status=='Inactive':
                    record.user.is_active=False; record.user.save(update_fields=['is_active'])
                Activity.objects.create(actor=request.user,message=f'{"Updated" if pk else "Created"} {kind}: {record}')
            messages.success(request,f'{title.rstrip("s")} saved successfully.')
            return redirect('listing',kind=kind)
        except (ValidationError,IntegrityError) as exc:
            form.add_error(None,' '.join(exc.messages) if isinstance(exc,ValidationError) else 'A matching record already exists. Please check the fields.')
    return render(request,'workforce/form.html',{'title':f'{"Edit" if pk else "New"} { {"staff":"employee","departments":"department","attendance":"attendance record","leaves":"leave request","schedules":"shift"}[kind]}','form':form,'kind':kind})

@login_required
def detail(request,pk):
    staff=get_object_or_404(scope(request,'staff'),pk=pk)
    recorded=staff.attendance.exclude(status='Leave').count()
    present=staff.attendance.filter(status__in=['Present','Late']).count()
    return render(request,'workforce/detail.html',{'title':str(staff),'employee':staff,'attendance':staff.attendance.all()[:7],'leaves':staff.leaves.all()[:5],'shifts':staff.schedules.filter(shift_date__gte=timezone.localdate())[:5],'rate':round(present/recorded*100) if recorded else None,'recorded':recorded})

@login_required
def action(request,kind,pk,operation):
    if kind not in MODULES: raise Http404
    obj=get_object_or_404(scope(request,kind),pk=pk)
    if kind=='leaves' and operation in ('approve','reject','cancel'):
        if operation!='cancel': require_manager(request.user)
        if obj.status!='Pending': raise PermissionDenied('Only pending requests can change status.')
    elif kind=='staff' and operation in ('archive','delete'):
        require_manager(request.user)
        if operation=='delete': require_admin(request.user)
        if obj.user_id and (obj.user_id==request.user.pk or (role(obj.user)=='Administrator' and role(request.user)!='Administrator')): raise PermissionDenied
    elif kind in ('departments','attendance','schedules') and operation=='delete':
        require_manager(request.user)
        if kind=='departments': require_admin(request.user)
    else: raise PermissionDenied
    if request.method=='POST':
        try:
            with transaction.atomic():
                # Serialize all operations affecting one employee on databases supporting row locks.
                if kind in ('attendance','leaves','schedules'): Staff.objects.select_for_update().get(pk=obj.staff_id)
                obj=MODULES[kind][0].objects.select_for_update().get(pk=pk)
                if kind=='leaves':
                    if operation in ('approve','reject'): review_leave(pk,request.user,operation)
                    else:
                        if obj.status!='Pending': raise ValidationError('This request is no longer pending.')
                        obj.status='Cancelled'; obj.save(update_fields=['status'])
                elif operation=='archive':
                    obj.status='Inactive'; obj.save(update_fields=['status'])
                    if obj.user_id:
                        obj.user.is_active=False; obj.user.save(update_fields=['is_active'])
                else:
                    if kind=='staff' and obj.status!='Inactive': raise ValidationError('Archive this employee before permanent deletion.')
                    if kind=='attendance' and obj.status=='Leave': raise ValidationError('Attendance tied to approved leave is preserved.')
                    obj.delete()
                Activity.objects.create(actor=request.user,message=f'{operation.title()} {kind} record #{pk}')
            messages.success(request,'Change saved.'); return redirect('listing',kind=kind)
        except (ProtectedError,ValidationError) as exc:
            messages.error(request,'Historical or assigned records prevent deletion. Archive employees instead.' if isinstance(exc,ProtectedError) else ' '.join(exc.messages))
    return render(request,'workforce/confirm.html',{'title':f'{operation.title()} record','object':obj,'operation':operation,'kind':kind})

@login_required
def profile(request):
    employee=Staff.objects.filter(user=request.user).first()
    form=ProfileForm(request.POST or None,request.FILES or None,instance=employee) if employee else None
    if request.method=='POST' and form and form.is_valid():
        form.save(); messages.success(request,'Profile updated.'); return redirect('profile')
    return render(request,'workforce/profile.html',{'title':'Your profile','employee':employee,'form':form})

@login_required
def portrait(request,pk):
    employee=get_object_or_404(scope(request,'staff'),pk=pk)
    if not employee.photo: raise Http404
    response=FileResponse(employee.photo.open('rb'),content_type={'jpg':'image/jpeg','jpeg':'image/jpeg','png':'image/png','webp':'image/webp'}[employee.photo.name.rsplit('.',1)[-1]])
    response['Cache-Control']='private, no-store'
    return response

@login_required
def reports(request):
    require_manager(request.user)
    kind=request.GET.get('report','attendance')
    if kind not in MODULES: kind='attendance'
    qs=filters(request,kind,scope(request,kind))
    columns={
        'staff':['ID','Name','Department','Designation','Status','Joined'],
        'departments':['Department','Employees','Description'],
        'attendance':['ID','Employee','Department','Date','Status','Check-in','Check-out'],
        'leaves':['ID','Employee','Department','Type','From','To','Days','Status'],
        'schedules':['ID','Employee','Department','Date','Shift','Start','End','Overnight']}
    def row(x):
        if kind=='staff': return [x.employee_id,str(x),str(x.department),x.designation,x.status,x.joining_date]
        if kind=='departments': return [x.name,x.employee_count,x.description]
        common=[x.staff.employee_id,str(x.staff),str(x.staff.department)]
        if kind=='attendance': return common+[x.date,x.status,timezone.localtime(x.check_in).isoformat() if x.check_in else '',timezone.localtime(x.check_out).isoformat() if x.check_out else '']
        if kind=='leaves': return common+[x.leave_type,x.start_date,x.end_date,x.duration,x.status]
        return common+[x.shift_date,x.shift_type,x.start_time,x.end_time,'Yes' if x.overnight else 'No']
    if request.GET.get('export')=='csv':
        response=HttpResponse(content_type='text/csv; charset=utf-8'); response['Content-Disposition']=f'attachment; filename="medistaff-{kind}.csv"'
        response.write('\ufeff'); writer=csv.writer(response); writer.writerow(columns[kind])
        for item in qs.iterator(): writer.writerow([csv_safe(v) for v in row(item)])
        return response
    params=request.GET.copy();params['export']='csv';params.pop('page',None)
    page=Paginator(qs,25).get_page(request.GET.get('page'))
    paging=request.GET.copy();paging.pop('page',None)
    group_field='department__name' if kind=='staff' else 'name' if kind=='departments' else 'staff__department__name'
    grouped=list(qs.order_by().values(group_field).annotate(n=Count('pk')))
    statuses={'staff':['Active','Inactive'],'attendance':['Present','Absent','Late','Leave'],'leaves':['Pending','Approved','Rejected','Cancelled']}.get(kind,[])
    return render(request,'workforce/reports.html',{'title':'Reports & insights','kind':kind,'departments':Department.objects.all(),'statuses':statuses,'columns':columns[kind],'rows':[row(x) for x in page],'page_obj':page,'query_string':paging.urlencode(),'total':qs.count(),'export_query':params.urlencode(),'report_chart':{'labels':[x[group_field] for x in grouped],'values':[x['n'] for x in grouped]}})

@login_required
def accounts(request):
    require_admin(request.user)
    form=AccountForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        with transaction.atomic():
            user=form.save(); group,_=Group.objects.get_or_create(name=form.cleaned_data['role']);user.groups.add(group)
            if form.cleaned_data.get('employee'):
                employee=Staff.objects.select_for_update().get(pk=form.cleaned_data['employee'].pk)
                if employee.user_id: raise ValidationError('This employee was already linked.')
                employee.user=user;employee.save(update_fields=['user'])
            Activity.objects.create(actor=request.user,message=f'Created {form.cleaned_data["role"]} account {user.username}')
        messages.success(request,'Account created. Share its password privately.'); return redirect('accounts')
    return render(request,'workforce/accounts.html',{'title':'Access & administration','form':form,'accounts':get_user_model().objects.prefetch_related('groups').order_by('username')})

@login_required
def account_edit(request,pk):
    require_admin(request.user)
    user=get_object_or_404(get_user_model(),pk=pk)
    if user.pk==request.user.pk or user.is_superuser: raise PermissionDenied('Change your password in Profile. Superusers are managed through the Django administration console.')
    if request.method=='POST':
        selected=request.POST.get('role'); active=request.POST.get('active')=='on'
        if selected in ('Administrator','HR Manager','Staff Member'):
            if selected=='Staff Member' and not Staff.objects.filter(user=user).exists():
                messages.error(request,'A staff role requires a linked employee profile.')
            else:
                with transaction.atomic():
                    user.groups.clear();group,_=Group.objects.get_or_create(name=selected);user.groups.add(group)
                    user.is_active=active;user.save(update_fields=['is_active'])
                    Activity.objects.create(actor=request.user,message=f'Updated account access for {user.username}')
                messages.success(request,'Account permissions updated.');return redirect('accounts')
    return render(request,'workforce/account_edit.html',{'title':'Edit account access','account':user,'account_role':role(user)})

def error403(request,exception=None): return render(request,'error.html',{'code':'403','heading':'This space needs permission.','description':'Your role does not have access to this record or action.'},status=403)
def error404(request,exception=None): return render(request,'error.html',{'code':'404','heading':'A little off the rounds.','description':'We could not find that page. Let’s get you back to care.'},status=404)
def error500(request):
    from django.template.loader import get_template
    return HttpResponse(get_template('error.html').render({'code':'500','heading':'A brief interruption.','description':'Something went wrong. Please try again shortly.'}),status=500)

@login_required
def protected_media(request,name):
    employee=get_object_or_404(scope(request,'staff'),photo=name)
    return portrait(request,employee.pk)
