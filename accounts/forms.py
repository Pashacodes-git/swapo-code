from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password

from .models import User, validate_woxsen_email


class RegisterForm(forms.Form):
    """Registration form enforcing @woxsen.edu.in domain and password rules."""

    email = forms.EmailField(
        label="Official Woxsen Email",
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "placeholder": "student@woxsen.edu.in",
                "autocomplete": "email",
                "pattern": r".+@woxsen\.edu\.in$",
                "title": "Please use your official @woxsen.edu.in email address.",
            }
        ),
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Create a strong password (min 8 characters)",
                "autocomplete": "new-password",
            }
        ),
    )
    confirm_password = forms.CharField(
        label="Confirm Password",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Re-enter your password",
                "autocomplete": "new-password",
            }
        ),
    )

    def clean_email(self):
        email = validate_woxsen_email(self.cleaned_data.get("email", ""))
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError(
                "An account with this Woxsen email already exists. Please sign in."
            )
        return email

    def clean_password(self):
        password = self.cleaned_data.get("password")
        validate_password(password)
        return password

    def clean(self):
        cleaned = super().clean()
        pw = cleaned.get("password")
        cpw = cleaned.get("confirm_password")
        if pw and cpw and pw != cpw:
            self.add_error("confirm_password", "Passwords do not match.")
        return cleaned


class LoginForm(forms.Form):
    """Login form validating Woxsen domain and credentials."""

    email = forms.EmailField(
        label="Official Woxsen Email",
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "placeholder": "student@woxsen.edu.in",
                "autocomplete": "email",
                "pattern": r".+@woxsen\.edu\.in$",
                "title": "Please use your official @woxsen.edu.in email address.",
            }
        ),
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Enter your password",
                "autocomplete": "current-password",
            }
        ),
    )

    def clean_email(self):
        return validate_woxsen_email(self.cleaned_data.get("email", ""))

    def clean(self):
        cleaned = super().clean()
        email = cleaned.get("email")
        password = cleaned.get("password")
        if email and password:
            user = authenticate(email=email, password=password)
            if user is None:
                raise forms.ValidationError("Invalid email or password.")
            cleaned["user"] = user
        return cleaned


class VerifyEmailCodeForm(forms.Form):
    """Form for entering the 6-digit email verification code."""

    email = forms.EmailField(
        label="Official Woxsen Email",
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "placeholder": "student@woxsen.edu.in",
            }
        ),
    )
    code = forms.CharField(
        label="6-Digit Verification Code",
        max_length=6,
        min_length=6,
        widget=forms.TextInput(
            attrs={
                "class": "form-control text-center fw-semibold",
                "placeholder": "000000",
                "maxlength": "6",
                "inputmode": "numeric",
                "autocomplete": "one-time-code",
            }
        ),
    )

    def clean_email(self):
        return validate_woxsen_email(self.cleaned_data.get("email", ""))

    def clean_code(self):
        code = (self.cleaned_data.get("code") or "").strip()
        if not code.isdigit() or len(code) != 6:
            raise forms.ValidationError("Enter the 6-digit numeric verification code.")
        return code
