from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Doctor Finder Admin"
admin.site.site_title = "Doctor Finder Admin Portal"
admin.site.index_title = "Welcome to Doctor Finder Administration"

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('doctors.urls')),
    path('accounts/', include('accounts.urls')),
    path('appointments/', include('appointments.urls')),
]
