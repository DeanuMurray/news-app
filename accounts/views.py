"""Views for user registration and logout."""
from django.shortcuts import render, redirect
from django.contrib.auth import logout
from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser


class RegisterForm(UserCreationForm):
    """Registration form that includes the role field."""

    role = forms.ChoiceField(
        choices=[('reader', 'Reader'), ('journalist', 'Journalist')],
        help_text='Editors are assigned by administrators.',
    )

    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'role', 'password1', 'password2')


def register(request):
    """Register a new user with a chosen role."""
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('accounts:login')
    else:
        form = RegisterForm()
    return render(request, 'registration/register.html', {'form': form})


def logout_view(request):
    """Log the current user out and redirect to the article list."""
    if request.method == 'POST':
        logout(request)
    return redirect('news:article_list')
