from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.db.models import Case, IntegerField, Value, When

from .customer_services import find_customers_by_mobile
from .models import AcademyBatch, Attendance, Booking, BookingRefund, Expense, Facility, MaintenanceBlock


class RegistrationForm(UserCreationForm):
    username = forms.CharField(required=False, widget=forms.HiddenInput)
    name = forms.CharField(max_length=120)
    mobile = forms.CharField(max_length=20)
    email = forms.EmailField(required=False)

    class Meta:
        model = User
        fields = ["username", "name", "mobile", "email", "password1", "password2"]

    def clean_mobile(self):
        mobile = self.cleaned_data["mobile"].strip()
        matching_customers = find_customers_by_mobile(mobile)
        if User.objects.filter(username=mobile).exists() or any(customer.user_id for customer in matching_customers):
            raise forms.ValidationError("An account using this mobile number already exists.")
        return mobile


class CustomerBookingForm(forms.Form):
    facility = forms.ModelChoiceField(
        queryset=Facility.objects.filter(is_active=True).order_by(
            Case(
                When(sport=Facility.Sport.FOOTBALL_6V6, then=Value(0)),
                When(sport=Facility.Sport.BOX_CRICKET_10V10, then=Value(1)),
                When(sport=Facility.Sport.MINI_BOX_CRICKET_1, then=Value(2)),
                default=Value(3),
                output_field=IntegerField(),
            ),
            "name",
        ),
        empty_label="Choose a ground",
    )
    sport = forms.ChoiceField(
        choices=[("", "Choose a sport")] + list(Facility.Sport.choices),
    )
    start_at = forms.DateTimeField(
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
    )
    duration_minutes = forms.IntegerField(min_value=30, initial=60, widget=forms.NumberInput(attrs={"step": 30}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        sport_labels = dict(Facility.Sport.choices)
        self.facility_sports = {
            str(facility.pk): [
                {"value": sport, "label": sport_labels[sport]}
                for sport in facility.booking_sports
                if sport in sport_labels
            ]
            for facility in self.fields["facility"].queryset
        }
        selected_facility_id = self.data.get("facility") or self.initial.get("facility")
        if selected_facility_id:
            selected_facility = self.fields["facility"].queryset.filter(pk=selected_facility_id).first()
            if selected_facility:
                self.fields["sport"].choices = [("", "Choose a sport")] + [
                    (sport, sport_labels[sport])
                    for sport in selected_facility.booking_sports
                    if sport in sport_labels
                ]

    def clean_sport(self):
        sport = self.cleaned_data["sport"]
        facility = self.cleaned_data.get("facility")
        if facility and sport not in facility.booking_sports:
            raise forms.ValidationError("Choose a sport available at this ground.")
        return sport


class OfflineBookingForm(CustomerBookingForm):
    customer_name = forms.CharField(max_length=120)
    customer_mobile = forms.CharField(max_length=20)
    customer_email = forms.EmailField(required=False)
    advance_paid = forms.DecimalField(min_value=0, decimal_places=2, max_digits=9, initial=0)
    payment_method = forms.ChoiceField(choices=[("", "Not collected")] + list(Booking.PaymentMethod.choices), required=False)
    payment_reference = forms.CharField(max_length=100, required=False)
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}))


class MaintenanceBlockForm(forms.ModelForm):
    start_at = forms.DateTimeField(input_formats=["%Y-%m-%dT%H:%M"], widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"))
    end_at = forms.DateTimeField(input_formats=["%Y-%m-%dT%H:%M"], widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"))

    class Meta:
        model = MaintenanceBlock
        fields = ["facility", "start_at", "end_at", "reason"]
        widgets = {
            "start_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "end_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        }

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("start_at") and cleaned.get("end_at") and cleaned["end_at"] <= cleaned["start_at"]:
            self.add_error("end_at", "End time must be after start time.")
        return cleaned


class PaymentForm(forms.Form):
    amount = forms.DecimalField(min_value=0.01, decimal_places=2, max_digits=9)
    method = forms.ChoiceField(choices=Booking.PaymentMethod.choices)
    reference = forms.CharField(max_length=100, required=False)


class BookingRefundAdminForm(forms.ModelForm):
    class Meta:
        model = BookingRefund
        fields = ["booking", "original_payment", "amount", "method", "status", "gateway_refund_id", "reference", "failure_reason", "ledger_payment", "processed_at", "processed_by"]

    def clean(self):
        cleaned = super().clean()
        if (
            cleaned.get("status") == BookingRefund.Status.PROCESSED
            and not cleaned.get("reference")
            and not cleaned.get("gateway_refund_id")
        ):
            self.add_error("reference", "Add the refund transaction reference before marking it processed.")
        return cleaned


class ExpenseForm(forms.ModelForm):
    spent_at = forms.DateTimeField(input_formats=["%Y-%m-%dT%H:%M"], widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"))

    class Meta:
        model = Expense
        fields = ["category", "amount", "method", "description", "spent_at"]
        widgets = {"spent_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M")}


class AttendanceForm(forms.Form):
    student_id = forms.IntegerField(widget=forms.HiddenInput)
    date = forms.DateField(widget=forms.HiddenInput)
    status = forms.ChoiceField(choices=Attendance.Status.choices)


class BatchForm(forms.ModelForm):
    class Meta:
        model = AcademyBatch
        fields = ["name", "sport", "age_group", "coach_name", "schedule", "monthly_fee", "capacity"]