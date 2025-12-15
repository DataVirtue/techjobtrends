import json
from urllib import request
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from tech_job_trends.forms.user_forms import LoginUserForm, RegisterUserForm
from celery.result import AsyncResult
from celery import current_app
from .models import JobTrend, Job
from .tasks import scrape_linkedin_jobs, run_scrape
import json
import redis
from django.conf import settings
from tech_job_trends.models import Resume,Skill
from tech_job_trends.forms import ResumeUploadForm
from django.contrib import messages
from .llm_handler import LlmHandler
from .utils import process_extracted_skills
import pdfplumber

def index(request):
    items = list(JobTrend.objects.all().values('title', 'count'))
    return JsonResponse({'data': items})



def extract_pdf_text(pdf_path: str) -> str:
    text_blob = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_blob.append(page_text)
    return "\n".join(text_blob)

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


def search_ui(request):
    """Simple UI to submit keywords/location and view scraped jobs."""
    return render(request, "tech_job_trends/search.html")


@csrf_exempt
@require_http_methods(["POST"])
def scrape_now(request):
    """
    Kick off async scrape via Celery and return task_id.
    Accepts form-encoded or JSON body with: keywords, location, limit, use_selenium.
    """
    try:
        if request.content_type == "application/json":
            data = json.loads(request.body or "{}")
        else:
            data = request.POST
        keywords = data.get('keywords', '').strip() or 'software engineer'
        location = data.get('location', '').strip()

        # Safely parse limit with sensible defaults and bounds
        raw_limit = data.get('limit', 25)
        try:
            limit = int(raw_limit) if raw_limit not in ("", None) else 25
        except (TypeError, ValueError):
            limit = 25
        limit = max(1, min(limit, 200))

        use_selenium = data.get('use_selenium')
        # Normalize checkbox values: "true"/"on" -> True
        if isinstance(use_selenium, str):
            use_selenium = use_selenium.lower() in ["1", "true", "on", "yes"]
        elif use_selenium is None:
            use_selenium = None

        # Trigger async task
        task = scrape_linkedin_jobs.delay(keywords, location, limit, use_selenium)
        return JsonResponse({
            'status': 'queued',
            'task_id': task.id,
            'keywords': keywords,
            'location': location,
            'limit': limit,
        })
    except json.JSONDecodeError:
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


@require_http_methods(["GET"])
def scrape_status(request):
    """
    Poll Celery task status.
    Query param: task_id
    """
    task_id = request.GET.get("task_id")
    if not task_id:
        return JsonResponse({'status': 'error', 'message': 'task_id is required'}, status=400)
    print('Checking status for task_id:', task_id)
    res = AsyncResult(task_id)
    data = {
        'task_id': task_id,
        'state': res.state,
    }
    if res.state == 'PROGRESS' and isinstance(res.info, dict):
        data['progress'] = res.info
    if res.state == 'SUCCESS':
        result = res.result or {}
        data['result'] = result
    if res.state == 'FAILURE':
        data['error'] = str(res.info)

    return JsonResponse(data)


@require_http_methods(["POST"])
def scrape_cancel(request):
    """
    Cancel a running Celery task.
    Body (JSON or form): task_id
    """
    try:
        if request.content_type == "application/json":
            data = json.loads(request.body or "{}")
        else:
            data = request.POST
        task_id = data.get('task_id')
        if not task_id:
            return JsonResponse({'status': 'error', 'message': 'task_id is required'}, status=400)
        current_app.control.revoke(task_id, terminate=True)
        return JsonResponse({'status': 'canceled', 'task_id': task_id})
    except json.JSONDecodeError:
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


@require_http_methods(["GET"])
def stream_jobs(request):
    """
    Stream job updates for a given task from Redis.
    Query params:
      - task_id: celery task id
      - last_index: optional integer index to start from (default 0)
    Returns JSON: { jobs: [..], next_index: N }
    """
    task_id = request.GET.get('task_id')
    if not task_id:
        return JsonResponse({'status': 'error', 'message': 'task_id is required'}, status=400)
    try:
        last_index = int(request.GET.get('last_index', 0))
    except (TypeError, ValueError):
        last_index = 0

    redis_url = getattr(settings, 'CELERY_BROKER_URL', None) or getattr(settings, 'REDIS_URL', 'redis://redis:6379/0')
    try:
        r = redis.Redis.from_url(redis_url)
    except Exception:
        r = None

    list_key = f"scrape:{task_id}:jobs"
    jobs = []
    next_index = last_index
    try:
        if r:
            length = r.llen(list_key) or 0
            if last_index < 0:
                last_index = 0
            if last_index < length:
                # lrange start,end (inclusive). Get from last_index to end
                raw = r.lrange(list_key, last_index, -1)
                for b in raw:
                    try:
                        jobs.append(json.loads(b))
                    except Exception:
                        continue
                next_index = last_index + len(raw)
            else:
                next_index = length
    except Exception:
        return JsonResponse({'status': 'error', 'message': 'redis error'}, status=500)

    return JsonResponse({'jobs': jobs, 'next_index': next_index})


@csrf_exempt
@require_http_methods(["POST"])
def clear_task_jobs(request):
    """Delete Redis keys for a given task_id (clears queued streamed jobs).
    Body: { task_id: "..." }
    """
    try:
        if request.content_type == 'application/json':
            data = json.loads(request.body or '{}')
        else:
            data = request.POST
        task_id = data.get('task_id')
        if not task_id:
            return JsonResponse({'status': 'error', 'message': 'task_id is required'}, status=400)

        redis_url = getattr(settings, 'CELERY_BROKER_URL', None) or getattr(settings, 'REDIS_URL', 'redis://redis:6379/0')
        try:
            r = redis.Redis.from_url(redis_url)
            list_key = f"scrape:{task_id}:jobs"
            set_key = f"scrape:{task_id}:jobids"
            r.delete(list_key)
            r.delete(set_key)
        except Exception:
            return JsonResponse({'status': 'error', 'message': 'redis error'}, status=500)

        return JsonResponse({'status': 'ok', 'task_id': task_id})
    except json.JSONDecodeError:
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


def upload_resume(request):
    """Simple UI to upload a resume file."""
    # use forms to handle file upload in real implementation
    form = ResumeUploadForm()
    if request.method == "POST":
        form = ResumeUploadForm(request.POST, request.FILES)
        if form.is_valid():
            resume = form.save()
            resume_file = form.cleaned_data.get('file')
            resume_text = extract_pdf_text(resume_file)
            handler = LlmHandler()
            skills = handler.extract_skills(resume_text)

            process_extracted_skills(resume,'resume', skills)
            messages.success(request, "Resume uploaded successfully.")
            return render(request, "tech_job_trends/upload_resume.html", {'form': form, 'message': 'Resume uploaded successfully.','llm_response':skills})
    
    # process pdf to text blob 
    #extract skills, experience, etc.
    # store in Resume model linked to User

    return render(request, "tech_job_trends/upload_resume.html", {'form': form})

def register_user(request):
    """Simple UI to register a new user."""
    form = RegisterUserForm()
    if request.method == "POST":
        form = RegisterUserForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "User registered successfully.")
            return render(request, "tech_job_trends/register.html", {'form': form, 'message': 'User registered successfully.'})
        
    return render(request, "tech_job_trends/register.html", {'form': form})

def login_user(request):
    """Simple UI to login a user."""
    form = LoginUserForm()
    if request.method == "POST":
        form = LoginUserForm(request.POST)
        if form.is_valid():
            # Perform login logic here (e.g., set session)
            request.session['user_id'] = form.cleaned_data['username']
            messages.success(request, "User logged in successfully.")
            return render(request, "tech_job_trends/login.html", {'form': form, 'message': 'User logged in successfully.'})
    
    return render(request, "tech_job_trends/login.html", {'form': form})
