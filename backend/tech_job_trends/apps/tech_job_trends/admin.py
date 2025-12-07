from django.contrib import admin
from .models import JobTrend


@admin.register(JobTrend)
class JobTrendAdmin(admin.ModelAdmin):
    list_display = ('title', 'count')
