from django.contrib import admin

from .models import Doctor


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = (
        'get_full_name',
        'specialization',
        'qualification',
        'experience',
        'consultation_fee',
        'city',
        'is_available',
    )
    list_filter = ('specialization', 'is_available', 'city')
    list_editable = ('is_available', 'consultation_fee')
    search_fields = (
        'user__username',
        'user__first_name',
        'user__last_name',
        'user__email',
        'specialization',
        'qualification',
        'clinic_name',
        'city',
    )
    list_select_related = ('user',)
    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        ('Account', {'fields': ('user',)}),
        ('Professional Info', {
            'fields': ('specialization', 'qualification', 'experience', 'consultation_fee', 'is_available', 'bio'),
        }),
        ('Clinic & Schedule', {
            'fields': ('phone', 'clinic_name', 'clinic_address', 'city', 'available_days', 'available_time'),
        }),
        ('Timestamps', {'fields': ('created_at', 'updated_at'), 'classes': ('collapse',)}),
    )

    @admin.display(description='Doctor Name', ordering='user__first_name')
    def get_full_name(self, obj):
        return obj.full_name
