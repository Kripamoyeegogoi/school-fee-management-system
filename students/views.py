from django.shortcuts import render, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView
from django.urls import reverse_lazy
from django.db.models import Q, Sum

from .models import Class, Student
from .forms import ClassForm, StudentForm
from fees.models import FeeAssignment, FeePayment


class StudentListView(LoginRequiredMixin, ListView):
    model = Student
    template_name = 'students/student_list.html'
    context_object_name = 'students'
    paginate_by = 20

    def get_queryset(self):
        qs = Student.objects.select_related('student_class').all()
        search = self.request.GET.get('search', '')
        class_filter = self.request.GET.get('class_filter', '')

        if search:
            qs = qs.filter(Q(name__icontains=search) | Q(roll_no__icontains=search))
        if class_filter:
            qs = qs.filter(student_class_id=class_filter)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['classes'] = Class.objects.all()
        context['search'] = self.request.GET.get('search', '')
        context['class_filter'] = self.request.GET.get('class_filter', '')
        return context


class StudentCreateView(LoginRequiredMixin, CreateView):
    model = Student
    form_class = StudentForm
    template_name = 'students/student_form.html'
    success_url = reverse_lazy('student-list')


class StudentUpdateView(LoginRequiredMixin, UpdateView):
    model = Student
    form_class = StudentForm
    template_name = 'students/student_form.html'
    success_url = reverse_lazy('student-list')


class StudentDeleteView(LoginRequiredMixin, DeleteView):
    model = Student
    template_name = 'students/student_confirm_delete.html'
    success_url = reverse_lazy('student-list')


class StudentDetailView(LoginRequiredMixin, DetailView):
    model = Student
    template_name = 'students/student_detail.html'
    context_object_name = 'student'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        student = self.object
        assignments = FeeAssignment.objects.filter(student=student).select_related(
            'fee_structure__fee_type', 'fee_structure__fee_class'
        )
        total_due = assignments.aggregate(total=Sum('total_amount'))['total'] or 0
        total_paid = assignments.aggregate(total=Sum('paid_amount'))['total'] or 0
        balance = total_due - total_paid

        payments = FeePayment.objects.filter(student=student).prefetch_related('items__fee_type').order_by('-date')

        context['assignments'] = assignments
        context['total_due'] = total_due
        context['total_paid'] = total_paid
        context['balance'] = balance
        context['payments'] = payments
        return context
