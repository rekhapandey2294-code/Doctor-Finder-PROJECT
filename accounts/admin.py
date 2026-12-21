from django.contrib import admin

from .models import Patient


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ('get_full_name', 'get_username', 'get_email', 'phone', 'gender', 'blood_group', 'created_at')
    list_filter = ('gender', 'blood_group', 'created_at')
    search_fields = (
        'user__username',
        'user__first_name',
        'user__last_name',
        'user__email',
        'phone',
        'address',
    )
    list_select_related = ('user',)
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-created_at',)

    fieldsets = (
        ('Account', {'fields': ('user',)}),
        ('Personal Details', {'fields': ('phone', 'date_of_birth', 'gender', 'blood_group', 'address')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at'), 'classes': ('collapse',)}),
    )

    @admin.display(description='Patient Name', ordering='user__first_name')
    def get_full_name(self, obj):
        return obj.full_name

    @admin.display(description='Username', ordering='user__username')
    def get_username(self, obj):
        return obj.user.username

    @admin.display(description='Email', ordering='user__email')
    def get_email(self, obj):
        return obj.user.email
