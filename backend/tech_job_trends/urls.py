from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('jobs/', views.list_jobs, name='list_jobs'),
    path('scrape/', views.trigger_scraping, name='trigger_scraping'),
    path('ui/', views.search_ui, name='search_ui'),
    path('ui/scrape/', views.scrape_now, name='scrape_now'),
    path('ui/status/', views.scrape_status, name='scrape_status'),
    path('ui/cancel/', views.scrape_cancel, name='scrape_cancel'),
    path('ui/stream_jobs/', views.stream_jobs, name='stream_jobs'),
    path('ui/clear_jobs/', views.clear_task_jobs, name='clear_task_jobs'),
    path('upload_resume/', views.upload_resume, name='upload_resume'),
    path('register/', views.register_user, name='register_user'),
    path('login/', views.login_user, name='login_user'),

]
