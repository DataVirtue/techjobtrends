from django import forms
from tech_job_trends.models import Resume

class ResumeUploadForm(forms.ModelForm):
    class Meta:
        model = Resume
        fields = ['user', 'file']
