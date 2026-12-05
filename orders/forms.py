import re

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

User = get_user_model()


class RegisterForm(UserCreationForm):
    first_name = forms.CharField(max_length=50, label="Your name")
    email = forms.EmailField(label="Email address")

    class Meta:
        model = User
        fields = ("first_name", "username", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"]
        if commit:
            user.save()
        return user


class CheckoutForm(forms.Form):
    full_name = forms.CharField(max_length=100, label="Full name")
    phone = forms.CharField(max_length=10, label="Mobile number", help_text="10-digit Indian mobile number")
    address_line = forms.CharField(
        max_length=255, label="Delivery address", widget=forms.Textarea(attrs={"rows": 3})
    )
    city = forms.CharField(max_length=80)
    pincode = forms.CharField(max_length=6, label="PIN code")
    notes = forms.CharField(max_length=255, required=False, label="Delivery notes (optional)")

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()
        if not re.fullmatch(r"[6-9]\d{9}", phone):
            raise forms.ValidationError("Enter a valid 10-digit mobile number starting with 6, 7, 8 or 9.")
        return phone

    def clean_pincode(self):
        pin = self.cleaned_data["pincode"].strip()
        if not re.fullmatch(r"[1-9]\d{5}", pin):
            raise forms.ValidationError("Enter a valid 6-digit PIN code.")
        return pin
