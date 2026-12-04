from django.contrib import admin
from django import forms
from django.contrib import messages
from django.db import transaction
from django.utils import timezone

# Register your models here.
from .cancellation_services import CancellationError, cancel_booking_record, record_completed_refund
from .forms import BookingRefundAdminForm
from .models import AdvancePaymentSetting, AcademyBatch, Attendance, AuditLog, Booking, BookingNotification, BookingRefund, Customer, Expense, Facility, MaintenanceBlock, Payment, Student

class FacilityAdminForm(forms.ModelForm):
	available_sports = forms.MultipleChoiceField(
		choices=Facility.Sport.choices,
		widget=forms.CheckboxSelectMultiple,
	)

	class Meta:
		model = Facility
		fields = "__all__"

	def clean_available_sports(self):
		sports = self.cleaned_data["available_sports"]
		if not sports:
			raise forms.ValidationError("Select at least one sport for this ground.")
		return sports


@admin.register(Facility)
class FacilityAdmin(admin.ModelAdmin):
	form = FacilityAdminForm
	list_display = ["name", "get_available_sports_display", "hourly_rate", "opening_time", "closing_time", "is_active"]
	list_filter = ["sport", "is_active"]
	search_fields = ["name"]

	def get_available_sports_display(self, obj):
		return ", ".join(obj.available_sport_labels)
	get_available_sports_display.short_description = "Available sports"

class PaymentInline(admin.TabularInline):
	model = Payment
	extra = 0
	can_delete = False
	fields = ["received_at", "direction", "amount", "method", "reference", "recorded_by"]
	readonly_fields = fields

	def has_add_permission(self, request, obj=None):
		return False


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
	list_display = ["booking_id", "customer", "facility", "sport", "start_at", "source", "status", "total_amount", "advance_paid", "balance_due", "next_payment_amount", "payment_method"]
	list_filter = ["source", "status", "facility", "sport", "start_at"]
	search_fields = ["booking_id", "customer__name", "customer__mobile", "facility__name", "payment_reference"]
	ordering = ["-created_at"]
	date_hierarchy = "start_at"
	list_per_page = 50
	readonly_fields = ["booking_id", "created_at", "balance_due"]
	inlines = [PaymentInline]
	actions = ["cancel_selected_bookings"]

	def has_add_permission(self, request):
		return False

	def has_delete_permission(self, request, obj=None):
		return False

	def get_readonly_fields(self, request, obj=None):
		return [
			field.name for field in self.model._meta.fields
			if field.name != "next_payment_amount"
		] + ["balance_due"]

	@admin.action(description="Cancel selected future bookings")
	def cancel_selected_bookings(self, request, queryset):
		cancelled = 0
		for booking in queryset:
			try:
				outcome = cancel_booking_record(booking_id=booking.booking_id, cancelled_by=request.user)
			except CancellationError as error:
				self.message_user(request, f"{booking.booking_id}: {error}", level=messages.ERROR)
				continue
			cancelled += 1
			if outcome.refund_eligible:
				if not outcome.refundable_amount:
					self.message_user(
						request,
						f"{booking.booking_id} cancelled; no payment has been received.",
						level=messages.SUCCESS,
					)
				elif outcome.online_refund_failed or outcome.online_refund_attention:
					self.message_user(
						request,
						f"{booking.booking_id} cancelled; an online refund needs attention in Booking refunds.",
						level=messages.WARNING,
					)
				elif outcome.offline_refund_pending:
					self.message_user(
						request,
						f"{booking.booking_id} cancelled; manually process its pending refund in Booking refunds.",
						level=messages.WARNING,
					)
				else:
					self.message_user(
						request,
						f"{booking.booking_id} cancelled; refund processing has started.",
						level=messages.SUCCESS,
					)
			else:
				self.message_user(
					request,
					f"{booking.booking_id} cancelled; it is within the non-refundable period.",
					level=messages.WARNING,
				)
		if not cancelled:
			self.message_user(request, "No bookings were cancelled.", level=messages.WARNING)


@admin.register(AdvancePaymentSetting)
class AdvancePaymentSettingAdmin(admin.ModelAdmin):
	list_display = ["mode", "value"]
	fields = ["mode", "value"]

	def has_add_permission(self, request):
		return super().has_add_permission(request) and not AdvancePaymentSetting.objects.exists()

	def has_delete_permission(self, request, obj=None):
		return False

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
	list_display = ["name", "mobile", "email", "created_at"]
	search_fields = ["name", "mobile", "email"]

@admin.register(MaintenanceBlock)
class MaintenanceBlockAdmin(admin.ModelAdmin):
	list_display = ["facility", "start_at", "end_at", "reason", "created_by"]
	list_filter = ["facility"]

	def has_add_permission(self, request):
		return False

	def get_readonly_fields(self, request, obj=None):
		return [field.name for field in self.model._meta.fields]

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
	list_display = ["received_at", "booking", "customer", "direction", "purpose", "amount", "method", "reference", "recorded_by"]
	list_filter = ["direction", "purpose", "method", "received_at"]
	search_fields = ["booking__booking_id", "customer__name", "customer__mobile", "reference", "recorded_by__username"]
	readonly_fields = ["received_at"]


@admin.register(BookingRefund)
class BookingRefundAdmin(admin.ModelAdmin):
	form = BookingRefundAdminForm
	list_display = ["booking", "original_payment", "amount", "method", "status", "created_at", "processed_at"]
	list_filter = ["status", "method", "created_at"]
	search_fields = ["booking__booking_id", "booking__customer__name", "reference", "gateway_refund_id"]
	readonly_fields = [
		"booking",
		"original_payment",
		"amount",
		"method",
		"gateway_refund_id",
		"ledger_payment",
		"created_at",
		"processed_at",
		"processed_by",
	]

	def has_add_permission(self, request):
		return False

	def has_delete_permission(self, request, obj=None):
		return False

	def get_readonly_fields(self, request, obj=None):
		if obj and obj.status == BookingRefund.Status.PROCESSED:
			return [field.name for field in self.model._meta.fields]
		return self.readonly_fields

	def save_model(self, request, obj, form, change):
		previous_status = (
			BookingRefund.objects.get(pk=obj.pk).status
			if change
			else None
		)
		with transaction.atomic():
			if obj.status == BookingRefund.Status.PROCESSED and previous_status != BookingRefund.Status.PROCESSED:
				obj.processed_at = timezone.now()
				obj.processed_by = request.user
			super().save_model(request, obj, form, change)
			if obj.status == BookingRefund.Status.PROCESSED:
				record_completed_refund(obj, processed_by=request.user)


@admin.register(BookingNotification)
class BookingNotificationAdmin(admin.ModelAdmin):
	list_display = ["title", "user", "booking", "created_at", "read_at"]
	list_filter = ["created_at", "read_at"]
	search_fields = ["title", "message", "user__username", "booking__booking_id"]
	readonly_fields = ["user", "booking", "title", "message", "created_at", "read_at"]

	def has_add_permission(self, request):
		return False

	def has_delete_permission(self, request, obj=None):
		return False


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
	list_display = ["spent_at", "category", "description", "amount", "method", "entered_by"]
	list_filter = ["category", "method", "spent_at"]
	search_fields = ["description"]

@admin.register(AcademyBatch)
class AcademyBatchAdmin(admin.ModelAdmin):
	list_display = ["name", "sport", "coach_name", "monthly_fee", "capacity", "is_active"]
	list_filter = ["sport", "is_active"]
	search_fields = ["name", "coach_name"]

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
	list_display = ["name", "batch", "contact_number", "joined_on", "status"]
	list_filter = ["batch", "status"]
	search_fields = ["name", "guardian_name", "contact_number"]

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
	list_display = ["date", "student", "status", "marked_by"]
	list_filter = ["date", "status", "student__batch"]
	search_fields = ["student__name"]

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
	list_display = ["created_at", "user", "action", "entity", "record_id"]
	list_filter = ["action", "entity", "created_at"]
	search_fields = ["record_id", "user__username"]
	readonly_fields = ["user", "action", "entity", "record_id", "previous_value", "new_value", "created_at"]

	def has_add_permission(self, request):
		return False
