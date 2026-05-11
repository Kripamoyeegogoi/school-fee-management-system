from decimal import Decimal, InvalidOperation
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, View, DetailView
from django.urls import reverse_lazy, reverse
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from django.db.models import Q, Sum, F
from django.contrib import messages
from datetime import timedelta
import json

from .models import FeeType, FeeStructure, FeeAssignment, FeePayment, FeePaymentItem
from .forms import FeeTypeForm, FeeStructureForm, BulkAssignForm
from students.models import Student, Class
from core.models import AcademicYear


# ── Fee Type Views ──────────────────────────────────────

class FeeTypeListView(LoginRequiredMixin, ListView):
    model = FeeType
    template_name = 'fees/feetype_list.html'
    context_object_name = 'fee_types'


class FeeTypeCreateView(LoginRequiredMixin, CreateView):
    model = FeeType
    form_class = FeeTypeForm
    template_name = 'fees/feetype_form.html'
    success_url = reverse_lazy('fee-structure-list')


class FeeTypeUpdateView(LoginRequiredMixin, UpdateView):
    model = FeeType
    form_class = FeeTypeForm
    template_name = 'fees/feetype_form.html'
    success_url = reverse_lazy('fee-structure-list')


class FeeTypeDeleteView(LoginRequiredMixin, DeleteView):
    model = FeeType
    template_name = 'fees/feetype_confirm_delete.html'
    success_url = reverse_lazy('fee-structure-list')


# ── Fee Structure Views ─────────────────────────────────

class FeeStructureListView(LoginRequiredMixin, ListView):
    model = FeeStructure
    template_name = 'fees/fee_structure_list.html'
    context_object_name = 'structures'

    def get_queryset(self):
        return FeeStructure.objects.select_related('fee_class', 'fee_type', 'academic_year').all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['fee_types'] = FeeType.objects.all()
        context['bulk_form'] = BulkAssignForm()
        return context


class FeeStructureCreateView(LoginRequiredMixin, CreateView):
    model = FeeStructure
    form_class = FeeStructureForm
    template_name = 'fees/fee_structure_form.html'
    success_url = reverse_lazy('fee-structure-list')


class FeeStructureUpdateView(LoginRequiredMixin, UpdateView):
    model = FeeStructure
    form_class = FeeStructureForm
    template_name = 'fees/fee_structure_form.html'
    success_url = reverse_lazy('fee-structure-list')


class FeeStructureDeleteView(LoginRequiredMixin, DeleteView):
    model = FeeStructure
    template_name = 'fees/fee_structure_confirm_delete.html'
    success_url = reverse_lazy('fee-structure-list')


class BulkAssignView(LoginRequiredMixin, View):
    def post(self, request):
        form = BulkAssignForm(request.POST)
        if form.is_valid():
            fee_class = form.cleaned_data['fee_class']
            academic_year = form.cleaned_data['academic_year']
            structures = FeeStructure.objects.filter(
                fee_class=fee_class,
                academic_year=academic_year
            )
            students = Student.objects.filter(student_class=fee_class, is_active=True)
            created_count = 0
            for student in students:
                for structure in structures:
                    _, created = FeeAssignment.objects.get_or_create(
                        student=student,
                        fee_structure=structure,
                        defaults={
                            'total_amount': structure.amount,
                            'paid_amount': 0,
                            'is_paid': False,
                        }
                    )
                    if created:
                        created_count += 1
            messages.success(request, f'Assigned {created_count} fee items to {students.count()} students.')
        return redirect('fee-structure-list')


# ── Fee Collection Views ─────────────────────────────────

class FeeCollectionView(LoginRequiredMixin, View):
    def get(self, request):
        return render(request, 'fees/fee_collection.html')

    def post(self, request):
        student_id = request.POST.get('student_id')
        payment_mode = request.POST.get('payment_mode')
        notes = request.POST.get('notes', '')
        selected_assignments = request.POST.getlist('assignments')
        partial_enabled = request.POST.get('partial_payment') == 'on'

        if not student_id or not selected_assignments:
            messages.error(request, 'Please select a student and at least one fee head.')
            return redirect('fee-collection')

        student = get_object_or_404(Student, pk=student_id)
        receipt_no = FeePayment.generate_receipt_no()

        total_payment = Decimal('0')
        payment_items_data = []

        for assignment_id in selected_assignments:
            assignment = get_object_or_404(FeeAssignment, pk=assignment_id)
            if partial_enabled:
                amount_str = request.POST.get(f'amount_{assignment_id}', '0')
                try:
                    amount = min(Decimal(amount_str), assignment.balance)
                except (ValueError, TypeError, InvalidOperation):
                    amount = Decimal('0')
            else:
                amount = assignment.balance

            if amount > 0:
                total_payment += amount
                payment_items_data.append({
                    'assignment': assignment,
                    'fee_type': assignment.fee_structure.fee_type,
                    'amount': amount,
                })

        if total_payment <= 0:
            messages.error(request, 'Payment amount must be greater than zero.')
            return redirect('fee-collection')

        # Create payment
        payment = FeePayment.objects.create(
            student=student,
            receipt_no=receipt_no,
            payment_mode=payment_mode,
            total_amount=total_payment,
            notes=notes,
        )

        # Create payment items and update assignments
        for item_data in payment_items_data:
            FeePaymentItem.objects.create(
                payment=payment,
                fee_assignment=item_data['assignment'],
                fee_type=item_data['fee_type'],
                amount_paid=item_data['amount'],
            )
            assignment = item_data['assignment']
            assignment.paid_amount += item_data['amount']
            if assignment.paid_amount >= assignment.total_amount:
                assignment.is_paid = True
            assignment.save()

        return redirect('receipt-detail', pk=payment.pk)


class StudentSearchAPIView(LoginRequiredMixin, View):
    def get(self, request):
        q = request.GET.get('q', '')
        if len(q) < 2:
            return JsonResponse({'results': []})
        students = Student.objects.filter(
            Q(name__icontains=q) | Q(roll_no__icontains=q),
            is_active=True
        ).select_related('student_class')[:10]
        results = [{
            'id': s.id,
            'name': s.name,
            'roll_no': s.roll_no,
            'class_name': str(s.student_class),
            'parent_name': s.parent_name,
        } for s in students]
        return JsonResponse({'results': results})


class StudentFeeDataAPIView(LoginRequiredMixin, View):
    def get(self, request, pk):
        student = get_object_or_404(Student, pk=pk)
        assignments = FeeAssignment.objects.filter(
            student=student, is_paid=False
        ).select_related('fee_structure__fee_type')
        data = [{
            'id': a.id,
            'fee_type': a.fee_structure.fee_type.name,
            'total_amount': str(a.total_amount),
            'paid_amount': str(a.paid_amount),
            'balance': str(a.balance),
            'due_date': a.fee_structure.due_date.strftime('%Y-%m-%d'),
        } for a in assignments]
        return JsonResponse({
            'student': {
                'id': student.id,
                'name': student.name,
                'roll_no': student.roll_no,
                'class_name': str(student.student_class),
                'parent_name': student.parent_name,
                'contact': student.contact,
            },
            'pending_fees': data,
        })


# ── Receipt Views ────────────────────────────────────────

class ReceiptListView(LoginRequiredMixin, ListView):
    model = FeePayment
    template_name = 'fees/receipt_list.html'
    context_object_name = 'receipts'
    paginate_by = 20

    def get_queryset(self):
        qs = FeePayment.objects.select_related('student__student_class').all()
        search = self.request.GET.get('search', '')
        date_from = self.request.GET.get('date_from', '')
        date_to = self.request.GET.get('date_to', '')

        if search:
            qs = qs.filter(
                Q(receipt_no__icontains=search) |
                Q(student__name__icontains=search)
            )
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search'] = self.request.GET.get('search', '')
        context['date_from'] = self.request.GET.get('date_from', '')
        context['date_to'] = self.request.GET.get('date_to', '')
        return context


class ReceiptDetailView(LoginRequiredMixin, DetailView):
    model = FeePayment
    template_name = 'fees/receipt_detail.html'
    context_object_name = 'payment'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['items'] = self.object.items.select_related('fee_type').all()
        return context


class ReceiptDeleteView(LoginRequiredMixin, DeleteView):
    model = FeePayment
    template_name = 'fees/receipt_confirm_delete.html'
    success_url = reverse_lazy('receipt-list')

    def form_valid(self, form):
        payment = self.get_object()
        # Restore paid amounts on fee assignments
        for item in payment.items.all():
            assignment = item.fee_assignment
            assignment.paid_amount -= item.amount_paid
            if assignment.paid_amount < 0:
                assignment.paid_amount = 0
            assignment.is_paid = False
            assignment.save()
        return super().form_valid(form)


# ── Defaulters View ──────────────────────────────────────

class DefaultersListView(LoginRequiredMixin, ListView):
    template_name = 'fees/defaulters_list.html'
    context_object_name = 'defaulters'

    def get_queryset(self):
        today = timezone.now().date()
        qs = FeeAssignment.objects.filter(
            is_paid=False,
            student__is_active=True
        ).select_related(
            'student__student_class',
            'fee_structure__fee_type',
            'fee_structure__fee_class'
        ).order_by('student__name')

        class_filter = self.request.GET.get('class_filter', '')
        if class_filter:
            qs = qs.filter(student__student_class_id=class_filter)

        # Annotate each record with days_overdue and row_class
        results = []
        for d in qs:
            days = (today - d.fee_structure.due_date).days if d.fee_structure.due_date <= today else 0
            if days > 60:
                d.row_class = 'row-warning-severe'
            elif days > 30:
                d.row_class = 'row-warning-moderate'
            elif days > 0:
                d.row_class = 'row-warning-mild'
            else:
                d.row_class = ''
            d.days_overdue = max(0, days)
            results.append(d)
        return results

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['classes'] = Class.objects.all()
        context['class_filter'] = self.request.GET.get('class_filter', '')
        return context


# ── Receipt PDF View ─────────────────────────────────────

class ReceiptPDFView(LoginRequiredMixin, View):
    def get(self, request, pk):
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER, TA_RIGHT
        from io import BytesIO

        payment = get_object_or_404(FeePayment.objects.select_related('student__student_class'), pk=pk)
        items = payment.items.select_related('fee_type').all()

        from core.models import SchoolSettings
        school = SchoolSettings.objects.first()
        school_name = school.name if school else 'School'
        school_address = school.address if school else ''
        school_phone = school.phone if school else ''

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=20*mm, bottomMargin=20*mm,
                                leftMargin=20*mm, rightMargin=20*mm)
        styles = getSampleStyleSheet()
        elements = []

        # School header
        title_style = ParagraphStyle('Title', parent=styles['Title'], fontSize=18,
                                      textColor=colors.HexColor('#1C1C1E'), spaceAfter=2)
        subtitle_style = ParagraphStyle('Subtitle', parent=styles['Normal'], fontSize=10,
                                         textColor=colors.HexColor('#6B6660'), alignment=TA_CENTER)
        elements.append(Paragraph(school_name, title_style))
        elements.append(Paragraph(school_address, subtitle_style))
        elements.append(Paragraph(f'Phone: {school_phone}', subtitle_style))
        elements.append(Spacer(1, 5*mm))
        elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#E0DDD8')))
        elements.append(Spacer(1, 5*mm))

        # Receipt header
        receipt_style = ParagraphStyle('ReceiptTitle', parent=styles['Heading2'], fontSize=14,
                                        textColor=colors.HexColor('#2D6A4F'), alignment=TA_CENTER)
        elements.append(Paragraph('FEE RECEIPT', receipt_style))
        elements.append(Spacer(1, 5*mm))

        # Student info
        info_style = ParagraphStyle('Info', parent=styles['Normal'], fontSize=10,
                                     textColor=colors.HexColor('#1C1C1E'))
        info_data = [
            ['Receipt No:', payment.receipt_no, 'Date:', payment.date.strftime('%d-%m-%Y')],
            ['Student:', payment.student.name, 'Class:', str(payment.student.student_class)],
            ['Roll No:', payment.student.roll_no, 'Payment Mode:', payment.payment_mode],
        ]
        info_table = Table(info_data, colWidths=[80, 170, 80, 170])
        info_table.setStyle(TableStyle([
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#6B6660')),
            ('TEXTCOLOR', (2, 0), (2, -1), colors.HexColor('#6B6660')),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica-Bold'),
            ('FONTNAME', (3, 0), (3, -1), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        elements.append(info_table)
        elements.append(Spacer(1, 8*mm))

        # Fee items table
        table_data = [['#', 'Fee Head', 'Amount (₹)']]
        for i, item in enumerate(items, 1):
            table_data.append([str(i), item.fee_type.name, f'₹{item.amount_paid:,.2f}'])
        table_data.append(['', 'Total', f'₹{payment.total_amount:,.2f}'])

        fee_table = Table(table_data, colWidths=[40, 300, 160])
        fee_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F0EDE8')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#1C1C1E')),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('LINEBELOW', (0, 0), (-1, 0), 1, colors.HexColor('#E0DDD8')),
            ('LINEBELOW', (0, -2), (-1, -2), 1, colors.HexColor('#E0DDD8')),
            ('LINEBELOW', (0, -1), (-1, -1), 2, colors.HexColor('#2D6A4F')),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, -1), (-1, -1), 11),
            ('ALIGN', (2, 0), (2, -1), 'RIGHT'),
            ('ALIGN', (0, 0), (0, -1), 'CENTER'),
        ]))
        elements.append(fee_table)
        elements.append(Spacer(1, 20*mm))

        # Signature
        sig_style = ParagraphStyle('Sig', parent=styles['Normal'], fontSize=10,
                                    textColor=colors.HexColor('#6B6660'), alignment=TA_RIGHT)
        elements.append(Paragraph('_________________________', sig_style))
        elements.append(Paragraph('Authorized Signatory', sig_style))

        doc.build(elements)
        buffer.seek(0)

        response = HttpResponse(buffer, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{payment.receipt_no}.pdf"'
        return response
