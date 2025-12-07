from django.http import JsonResponse
from .models import JobTrend


def index(request):
    items = list(JobTrend.objects.all().values('title', 'count'))
    return JsonResponse({'data': items})
