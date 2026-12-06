from django.core.exceptions import PermissionDenied

def role(user):
    if not user.is_authenticated: return 'Guest'
    if user.is_superuser or user.groups.filter(name='Administrator').exists(): return 'Administrator'
    if user.groups.filter(name='HR Manager').exists(): return 'HR Manager'
    return 'Staff Member'

def is_manager(user): return role(user) in ('Administrator','HR Manager')
def require_manager(user):
    if not is_manager(user): raise PermissionDenied

def require_admin(user):
    if role(user) != 'Administrator': raise PermissionDenied

def navigation(request):
    from .models import Leave
    current_role=role(request.user)
    manager=current_role in ('Administrator','HR Manager')
    pending=Leave.objects.filter(status='Pending') if request.user.is_authenticated else Leave.objects.none()
    if request.user.is_authenticated and not manager: pending=pending.filter(staff__user=request.user)
    return {'user_role':current_role,'is_manager':manager,'is_administrator':current_role=='Administrator','pending_notifications':pending.count()}
