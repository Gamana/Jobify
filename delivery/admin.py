from django.contrib import admin
from .models import Customer, JobNotification, SavedJob, JobApplication, Restaurant, Item, Cart

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('username', 'email', 'mobile', 'role')
    list_filter = ('role',)
    search_fields = ('username', 'email')

@admin.register(JobNotification)
class JobNotificationAdmin(admin.ModelAdmin):
    list_display = ('job_title', 'company_name', 'job_role', 'job_location', 'employment_type', 'salary_package', 'job_status', 'posted_date')
    list_filter = ('job_status', 'employment_type', 'job_location')
    search_fields = ('job_title', 'company_name', 'required_skills')

@admin.register(SavedJob)
class SavedJobAdmin(admin.ModelAdmin):
    list_display = ('user', 'job', 'saved_at')
    search_fields = ('user__username', 'job__job_title', 'job__company_name')

@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ('applicant_name', 'user', 'job', 'status', 'applied_at')
    list_filter = ('status',)
    search_fields = ('applicant_name', 'applicant_email', 'job__job_title', 'job__company_name')

admin.site.register(Restaurant)
admin.site.register(Item)
admin.site.register(Cart)
