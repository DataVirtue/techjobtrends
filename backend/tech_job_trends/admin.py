from django.contrib import admin
from .models import JobTrend, Job


@admin.register(JobTrend)
class JobTrendAdmin(admin.ModelAdmin):
    list_display = ('title', 'count')


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ('job_title', 'company_name', 'created_at')
    list_filter = ('company_name', 'created_at')
    search_fields = ('job_title', 'company_name', 'job_description')
    readonly_fields = ('created_at', 'updated_at')
