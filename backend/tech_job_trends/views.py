from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
import json
from .models import JobTrend, Job
from .tasks import scrape_linkedin_jobs


def index(request):
    items = list(JobTrend.objects.all().values('title', 'count'))
    return JsonResponse({'data': items})


@csrf_exempt
@require_http_methods(["POST"])
def trigger_scraping(request):
    """
    API endpoint to trigger LinkedIn job scraping
    Expected JSON body:
    {
        "keywords": "software engineer",
        "location": "San Francisco",
        "limit": 25,
        "use_selenium": true
    }
    """
    try:
        data = json.loads(request.body)
        keywords = data.get('keywords', 'software engineer')
        location = data.get('location', '')
        limit = data.get('limit', 25)
        use_selenium = data.get('use_selenium', None)
        
        # Trigger async task
        task = scrape_linkedin_jobs.delay(keywords, location, limit, use_selenium)
        
        return JsonResponse({
            'status': 'success',
            'message': 'Scraping task queued',
            'task_id': task.id,
            'keywords': keywords,
            'location': location,
            'limit': limit,
        })
    except json.JSONDecodeError:
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


def list_jobs(request):
    """
    API endpoint to list scraped jobs
    Query parameters:
    - limit: Number of jobs to return (default: 50)
    - offset: Offset for pagination (default: 0)
    - company: Filter by company name
    """
    limit = int(request.GET.get('limit', 50))
    offset = int(request.GET.get('offset', 0))
    company = request.GET.get('company', '')
    
    queryset = Job.objects.all()
    
    if company:
        queryset = queryset.filter(company_name__icontains=company)
    
    total = queryset.count()
    jobs = queryset[offset:offset + limit]
    
    jobs_data = [{
        'id': job.id,
        'job_title': job.job_title,
        'company_name': job.company_name,
        'url': job.url,
        'job_description': job.job_description[:500] + '...' if len(job.job_description) > 500 else job.job_description,
        'created_at': job.created_at.isoformat(),
    } for job in jobs]
    
    return JsonResponse({
        'total': total,
        'offset': offset,
        'limit': limit,
        'jobs': jobs_data,
    })
