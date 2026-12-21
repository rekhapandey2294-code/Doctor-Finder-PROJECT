from django.contrib import admin

from .models import Appointment


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'get_patient_name',
        'get_doctor_name',
        'appointment_date',
        'appointment_time',
        'status',
        'created_at',
    )
    list_filter = ('status', 'appointment_date', 'doctor__specialization')
    search_fields = (
        'patient__user__first_name',
        'patient__user__last_name',
        'patient__user__username',
        'doctor__user__first_name',
        'doctor__user__last_name',
        'doctor__user__username',
        'doctor__specialization',
        'reason',
    )
    list_select_related = ('patient__user', 'doctor__user')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'appointment_date'
    actions = ['mark_confirmed', 'mark_rejected', 'mark_completed', 'mark_cancelled']

    fieldsets = (
        ('Appointment Details', {
            'fields': ('patient', 'doctor', 'appointment_date', 'appointment_time', 'status'),
        }),
        ('Clinical Info', {'fields': ('reason', 'notes')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at'), 'classes': ('collapse',)}),
    )

    @admin.display(description='Patient', ordering='patient__user__first_name')
    def get_patient_name(self, obj):
        return obj.patient.full_name

    @admin.display(description='Doctor', ordering='doctor__user__first_name')
    def get_doctor_name(self, obj):
        return obj.doctor.full_name

    @admin.action(description='Mark selected appointments as Confirmed')
    def mark_confirmed(self, request, queryset):
        updated = queryset.update(status=Appointment.STATUS_CONFIRMED)
        self.message_user(request, f'{updated} appointment(s) marked as confirmed.')

    @admin.action(description='Mark selected appointments as Rejected')
    def mark_rejected(self, request, queryset):
        updated = queryset.update(status=Appointment.STATUS_REJECTED)
        self.message_user(request, f'{updated} appointment(s) marked as rejected.')

    @admin.action(description='Mark selected appointments as Completed')
    def mark_completed(self, request, queryset):
        updated = queryset.update(status=Appointment.STATUS_COMPLETED)
        self.message_user(request, f'{updated} appointment(s) marked as completed.')

    @admin.action(description='Mark selected appointments as Cancelled')
    def mark_cancelled(self, request, queryset):
        updated = queryset.update(status=Appointment.STATUS_CANCELLED)
        self.message_user(request, f'{updated} appointment(s) marked as cancelled.')
