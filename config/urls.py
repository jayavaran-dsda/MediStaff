from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import path
from workforce import views
urlpatterns=[
 path('',views.home,name='home'),path('login/',views.SecureLoginView.as_view(),name='login'),path('logout/',auth.LogoutView.as_view(),name='logout'),
 path('dashboard/',views.dashboard,name='dashboard'),path('profile/',views.profile,name='profile'),
 path('profile/password/',auth.PasswordChangeView.as_view(template_name='registration/password_change.html',success_url='/profile/password/done/'),name='password_change'),
 path('profile/password/done/',auth.PasswordChangeDoneView.as_view(template_name='registration/password_done.html'),name='password_change_done'),
 path('reports/',views.reports,name='reports'),path('administration/',views.accounts,name='accounts'),path('administration/<int:pk>/',views.account_edit,name='account_edit'),
 path('staff/<int:pk>/',views.detail,name='staff_detail'),path('staff/<int:pk>/portrait/',views.portrait,name='portrait'),
 path('manage/<str:kind>/',views.listing,name='listing'),path('manage/<str:kind>/new/',views.edit,name='create'),path('manage/<str:kind>/<int:pk>/edit/',views.edit,name='edit'),path('manage/<str:kind>/<int:pk>/<str:operation>/',views.action,name='action'),
 path('private-media/<path:name>',views.protected_media,name='protected_media'),
 path('system-admin/',admin.site.urls),
]
handler403='workforce.views.error403'
handler404='workforce.views.error404'
handler500='workforce.views.error500'
