from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .forms import LoginForm, RegisterForm
from .models import User


def login_view(request):
    """Dedicated SWAPO authentication page (Sign In)."""
    if request.user.is_authenticated:
        if not request.user.has_completed_onboarding:
            return redirect("profiles:onboarding")
        return redirect("matching:dashboard")

    form = LoginForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        user = form.cleaned_data["user"]
        login(request, user)
        if not user.has_completed_onboarding:
            return redirect("profiles:onboarding")
        next_url = request.GET.get("next") or request.POST.get("next")
        if next_url and next_url.startswith("/"):
            return redirect(next_url)
        return redirect("matching:dashboard")

    return render(request, "authentication/login.html", {"form": form})


def register_view(request):
    """Register a new Woxsen University student account and start onboarding."""
    if request.user.is_authenticated:
        return redirect("matching:dashboard")

    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"]
        password = form.cleaned_data["password"]

        user = User.objects.create_user(
            email=email,
            password=password,
            is_active=True,
            is_email_verified=True,
        )
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(
            request,
            "Account created! Let's set up your SWAPO student profile.",
        )
        return redirect("profiles:onboarding")

    return render(request, "authentication/register.html", {"form": form})


@login_required
@require_POST
def logout_view(request):
    """Sign out the current student."""
    logout(request)
    messages.info(request, "You have been signed out.")
    return redirect("accounts:login")
