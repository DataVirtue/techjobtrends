
from django import forms
from tech_job_trends.models import User
from django.contrib.auth.hashers import make_password, check_password

class RegisterUserForm(forms.Form):
    """Form for registering a new user."""
    username = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)
    password1 = forms.CharField(widget=forms.PasswordInput, required=True, label="Password")
    password2 = forms.CharField(widget=forms.PasswordInput, required=True, label="Confirm Password")

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")
        username = cleaned_data.get("username")
        email = cleaned_data.get("email")
        if User.objects.filter(username=username).exists(): 
            raise forms.ValidationError({"username": "Username already exists."})
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError({"email": "Email already registered."})

        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Passwords do not match.")

        return cleaned_data

    def save(self):
        """Create a new user."""
        username = self.cleaned_data["username"]
        email = self.cleaned_data["email"]
        password = self.cleaned_data["password1"]
        hashed_password = make_password(password)
        user = User(username=username, email=email, password=hashed_password)
        user.save()
        return user
    

class LoginUserForm(forms.Form):
    """Form for logging in a user."""
    username = forms.CharField(max_length=150, required=True)
    password = forms.CharField(widget=forms.PasswordInput, required=True)

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        if not password:
            raise forms.ValidationError({"password": "Password is required."})
        username = cleaned_data.get("username")
        if not username:
            raise forms.ValidationError({"username": "Username is required."})
        user = User.objects.filter(username=username).first()
        if not user or not check_password(password, user.password):
            raise forms.ValidationError("Invalid username or password.")

        return cleaned_data