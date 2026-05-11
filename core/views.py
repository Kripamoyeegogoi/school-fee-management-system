from django.shortcuts import render, redirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.views import View
from django.views.generic import UpdateView, CreateView, ListView, DeleteView
from django.urls import reverse_lazy
from django.utils import timezone
from django.db.models import Sum, Q
from django.db.models.functions import TruncMonth
from django.http import JsonResponse
from datetime import timedelta
import json

from .models import AcademicYear, SchoolSettings
from .forms import AcademicYearForm, SchoolSettingsForm, AdminPasswordChangeForm
from students.models import Student
from fees.models import FeeAssignment, FeePayment


class CustomLoginView(LoginView):
    template_name = 'core/login.html'
    redirect_authenticated_user = True


class CustomLogoutView(LogoutView):
    next_page = 'login'

    def dispatch(self, request, *args, **kwargs):
        # Allow GET requests for sidebar logout link
        if request.method == 'GET':
            request.method = 'POST'
        return super().dispatch(request, *args, **kwargs)


class DashboardView(LoginRequiredMixin, View):
    def get(self, request):
        now = timezone.now()
        current_month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        # Total collected this month
        collected_this_month = FeePayment.objects.filter(
            date__gte=current_month_start.date()
        ).aggregate(total=Sum('total_amount'))['total'] or 0

        # Total pending
        pending_qs = FeeAssignment.objects.filter(is_paid=False)
        total_due = pending_qs.aggregate(total=Sum('total_amount'))['total'] or 0
        total_paid_pending = pending_qs.aggregate(total=Sum('paid_amount'))['total'] or 0
        pending_amount = total_due - total_paid_pending

        # Active students
        active_students = Student.objects.filter(is_active=True).count()

        # Defaulters (students with any unpaid fee)
        defaulters_count = Student.objects.filter(
            is_active=True,
            fee_assignments__is_paid=False
        ).distinct().count()

        # Month-wise collection for last 12 months
        twelve_months_ago = now - timedelta(days=365)
        monthly_data = FeePayment.objects.filter(
            date__gte=twelve_months_ago.date()
        ).annotate(
            month=TruncMonth('date')
        ).values('month').annotate(
            total=Sum('total_amount')
        ).order_by('month')

        chart_labels = []
        chart_data = []
        for entry in monthly_data:
            chart_labels.append(entry['month'].strftime('%b %Y'))
            chart_data.append(float(entry['total']))

        # Paid vs Pending students
        total_with_fees = Student.objects.filter(
            is_active=True,
            fee_assignments__isnull=False
        ).distinct().count()
        fully_paid = Student.objects.filter(
            is_active=True,
            fee_assignments__isnull=False
        ).exclude(
            fee_assignments__is_paid=False
        ).distinct().count()
        pending_students = total_with_fees - fully_paid

        # Last 10 payments
        recent_payments = FeePayment.objects.select_related('student').order_by('-date', '-created_at')[:10]

        context = {
            'collected_this_month': collected_this_month,
            'pending_amount': pending_amount,
            'active_students': active_students,
            'defaulters_count': defaulters_count,
            'chart_labels': json.dumps(chart_labels),
            'chart_data': json.dumps(chart_data),
            'fully_paid': fully_paid,
            'pending_students': pending_students,
            'recent_payments': recent_payments,
        }
        return render(request, 'core/dashboard.html', context)


class SettingsView(LoginRequiredMixin, View):
    def get(self, request):
        settings_obj = SchoolSettings.objects.first()
        if not settings_obj:
            settings_obj = SchoolSettings.objects.create()
        settings_form = SchoolSettingsForm(instance=settings_obj)
        years = AcademicYear.objects.all()
        year_form = AcademicYearForm()
        password_form = AdminPasswordChangeForm(request.user)
        return render(request, 'core/settings.html', {
            'settings_form': settings_form,
            'years': years,
            'year_form': year_form,
            'password_form': password_form,
        })

    def post(self, request):
        action = request.POST.get('action', '')
        settings_obj = SchoolSettings.objects.first()
        if not settings_obj:
            settings_obj = SchoolSettings.objects.create()

        if action == 'update_school':
            form = SchoolSettingsForm(request.POST, request.FILES, instance=settings_obj)
            if form.is_valid():
                form.save()
                from django.contrib import messages
                messages.success(request, 'School settings updated successfully.')
            return redirect('settings')

        elif action == 'add_year':
            form = AcademicYearForm(request.POST)
            if form.is_valid():
                form.save()
                from django.contrib import messages
                messages.success(request, 'Academic year added successfully.')
            return redirect('settings')

        elif action == 'change_password':
            form = AdminPasswordChangeForm(request.user, request.POST)
            if form.is_valid():
                form.save()
                from django.contrib.auth import update_session_auth_hash
                from django.contrib import messages
                update_session_auth_hash(request, form.user)
                messages.success(request, 'Password changed successfully.')
            return redirect('settings')

        return redirect('settings')


class AcademicYearDeleteView(LoginRequiredMixin, DeleteView):
    model = AcademicYear
    success_url = reverse_lazy('settings')
    template_name = 'core/confirm_delete.html'


class AcademicYearSetActiveView(LoginRequiredMixin, View):
    def post(self, request, pk):
        year = AcademicYear.objects.get(pk=pk)
        AcademicYear.objects.update(is_active=False)
        year.is_active = True
        year.save()
        return redirect('settings')
