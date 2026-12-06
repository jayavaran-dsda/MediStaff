from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from .models import Staff, Department, Attendance, Leave, Schedule

class StyledForm(forms.ModelForm):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        for field in self.fields.values():
            field.widget.attrs['class']='form-control'
            if isinstance(field,forms.DateTimeField):
                field.widget=forms.DateTimeInput(format='%Y-%m-%dT%H:%M',attrs={'type':'datetime-local','class':'form-control'})
            elif isinstance(field,forms.DateField): field.widget=forms.DateInput(format='%Y-%m-%d',attrs={'type':'date','class':'form-control'})
            elif isinstance(field,forms.TimeField): field.widget=forms.TimeInput(format='%H:%M',attrs={'type':'time','class':'form-control'})
            elif isinstance(field.widget,forms.Textarea): field.widget.attrs['rows']=3
class StaffForm(StyledForm):
    class Meta:
        model=Staff
        exclude=['user','is_demo','created_at','updated_at']
class DepartmentForm(StyledForm):
    class Meta: model=Department; fields=['name','description','icon']
class AttendanceForm(StyledForm):
    class Meta: model=Attendance; fields=['staff','date','status','check_in','check_out','remarks']
class LeaveForm(StyledForm):
    class Meta: model=Leave; fields=['staff','leave_type','start_date','end_date','reason']
class ScheduleForm(StyledForm):
    class Meta: model=Schedule; fields=['staff','shift_date','shift_type','start_time','end_time']
class ProfileForm(StyledForm):
    class Meta: model=Staff; fields=['phone','address','photo']
class AccountForm(UserCreationForm):
    role=forms.ChoiceField(choices=[(v,v) for v in ['Staff Member','HR Manager','Administrator']])
    employee=forms.ModelChoiceField(queryset=Staff.objects.none(),required=False)
    class Meta: model=get_user_model(); fields=['username','first_name','last_name','email']
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['employee'].queryset=Staff.objects.filter(user__isnull=True)
    def clean(self):
        data=super().clean()
        if data.get('role')=='Staff Member' and not data.get('employee'): self.add_error('employee','Link a staff account to an employee.')
        return data
