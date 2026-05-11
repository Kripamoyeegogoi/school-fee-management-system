from django.contrib import admin
from .models import FeeType, FeeStructure, FeeAssignment, FeePayment, FeePaymentItem


@admin.register(FeeType)
class FeeTypeAdmin(admin.ModelAdmin):
    list_display = ['name']


@admin.register(FeeStructure)
class FeeStructureAdmin(admin.ModelAdmin):
    list_display = ['fee_class', 'fee_type', 'academic_year', 'amount', 'due_date']
    list_filter = ['fee_class', 'academic_year']


@admin.register(FeeAssignment)
class FeeAssignmentAdmin(admin.ModelAdmin):
    list_display = ['student', 'fee_structure', 'total_amount', 'paid_amount', 'is_paid']
    list_filter = ['is_paid']


@admin.register(FeePayment)
class FeePaymentAdmin(admin.ModelAdmin):
    list_display = ['receipt_no', 'student', 'date', 'payment_mode', 'total_amount']
    list_filter = ['payment_mode', 'date']
    search_fields = ['receipt_no', 'student__name']


@admin.register(FeePaymentItem)
class FeePaymentItemAdmin(admin.ModelAdmin):
    list_display = ['payment', 'fee_type', 'amount_paid']
