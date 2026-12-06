from django.contrib import admin
from .models import Department, Staff, Attendance, Leave, Schedule, Activity
# Operational writes use the application forms and transactional services.
# Django admin exposes read-only records; user/group management remains superuser-only.
class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self,request): return request.user.is_superuser
    def has_change_permission(self,request,obj=None): return request.user.is_superuser
    def has_delete_permission(self,request,obj=None): return request.user.is_superuser
for model in (Department,Staff,Attendance,Leave,Schedule,Activity): admin.site.register(model,ReadOnlyAdmin)
admin.site.site_header='MediStaff system administration'
