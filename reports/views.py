from django.shortcuts import render, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from django.http import HttpResponse
from django.utils import timezone
from django.db.models import Sum, Q
from io import BytesIO
from datetime import datetime

from fees.models import FeePayment, FeePaymentItem, FeeAssignment
from students.models import Student, Class
from core.models import SchoolSettings


class ReportsIndexView(LoginRequiredMixin, View):
    def get(self, request):
        classes = Class.objects.all()
        students = Student.objects.filter(is_active=True).select_related('student_class')
        return render(request, 'reports/index.html', {
            'classes': classes,
            'students': students,
        })


class CollectionReportPDFView(LoginRequiredMixin, View):
    def get(self, request):
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib import colors
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER

        date_from = request.GET.get('date_from', '')
        date_to = request.GET.get('date_to', '')
        class_filter = request.GET.get('class_filter', '')

        payments = FeePayment.objects.select_related('student__student_class').order_by('-date')
        if date_from:
            payments = payments.filter(date__gte=date_from)
        if date_to:
            payments = payments.filter(date__lte=date_to)
        if class_filter:
            payments = payments.filter(student__student_class_id=class_filter)

        school = SchoolSettings.objects.first()
        school_name = school.name if school else 'School'

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), topMargin=15*mm, bottomMargin=15*mm)
        styles = getSampleStyleSheet()
        elements = []

        title_style = ParagraphStyle('Title', parent=styles['Title'], fontSize=16,
                                      textColor=colors.HexColor('#1C1C1E'))
        elements.append(Paragraph(f'{school_name} — Collection Report', title_style))
        period = ''
        if date_from:
            period += f'From: {date_from} '
        if date_to:
            period += f'To: {date_to}'
        if period:
            elements.append(Paragraph(period, styles['Normal']))
        elements.append(Spacer(1, 5*mm))

        table_data = [['#', 'Receipt No', 'Student', 'Class', 'Date', 'Mode', 'Amount (₹)']]
        total = 0
        for i, p in enumerate(payments, 1):
            table_data.append([
                str(i), p.receipt_no, p.student.name, str(p.student.student_class),
                p.date.strftime('%d-%m-%Y'), p.payment_mode, f'₹{p.total_amount:,.2f}'
            ])
            total += p.total_amount
        table_data.append(['', '', '', '', '', 'Total', f'₹{total:,.2f}'])

        t = Table(table_data, repeatRows=1)
        t.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F0EDE8')),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('LINEBELOW', (0, 0), (-1, 0), 1, colors.HexColor('#E0DDD8')),
            ('LINEBELOW', (0, -1), (-1, -1), 2, colors.HexColor('#2D6A4F')),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('ALIGN', (-1, 0), (-1, -1), 'RIGHT'),
        ]))
        elements.append(t)
        doc.build(elements)
        buffer.seek(0)

        response = HttpResponse(buffer, content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="collection_report.pdf"'
        return response


class CollectionReportExcelView(LoginRequiredMixin, View):
    def get(self, request):
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment

        date_from = request.GET.get('date_from', '')
        date_to = request.GET.get('date_to', '')
        class_filter = request.GET.get('class_filter', '')

        payments = FeePayment.objects.select_related('student__student_class').order_by('-date')
        if date_from:
            payments = payments.filter(date__gte=date_from)
        if date_to:
            payments = payments.filter(date__lte=date_to)
        if class_filter:
            payments = payments.filter(student__student_class_id=class_filter)

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Collection Report'

        headers = ['#', 'Receipt No', 'Student', 'Class', 'Date', 'Mode', 'Amount (₹)']
        header_font = Font(bold=True, size=11)
        header_fill = PatternFill(start_color='F0EDE8', end_color='F0EDE8', fill_type='solid')

        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill

        total = 0
        for i, p in enumerate(payments, 1):
            ws.cell(row=i+1, column=1, value=i)
            ws.cell(row=i+1, column=2, value=p.receipt_no)
            ws.cell(row=i+1, column=3, value=p.student.name)
            ws.cell(row=i+1, column=4, value=str(p.student.student_class))
            ws.cell(row=i+1, column=5, value=p.date.strftime('%d-%m-%Y'))
            ws.cell(row=i+1, column=6, value=p.payment_mode)
            ws.cell(row=i+1, column=7, value=float(p.total_amount))
            total += p.total_amount

        last_row = len(payments) + 2
        ws.cell(row=last_row, column=6, value='Total').font = Font(bold=True)
        ws.cell(row=last_row, column=7, value=float(total)).font = Font(bold=True)

        for col in ws.columns:
            max_length = max(len(str(cell.value or '')) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = max_length + 4

        buffer = BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        response = HttpResponse(buffer, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename="collection_report.xlsx"'
        return response


class DefaultersReportPDFView(LoginRequiredMixin, View):
    def get(self, request):
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib import colors
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

        class_filter = request.GET.get('class_filter', '')
        today = timezone.now().date()

        qs = FeeAssignment.objects.filter(
            is_paid=False, student__is_active=True
        ).select_related('student__student_class', 'fee_structure__fee_type')
        if class_filter:
            qs = qs.filter(student__student_class_id=class_filter)

        school = SchoolSettings.objects.first()
        school_name = school.name if school else 'School'

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), topMargin=15*mm, bottomMargin=15*mm)
        styles = getSampleStyleSheet()
        elements = []

        title_style = ParagraphStyle('Title', parent=styles['Title'], fontSize=16,
                                      textColor=colors.HexColor('#1C1C1E'))
        elements.append(Paragraph(f'{school_name} — Defaulters Report', title_style))
        elements.append(Paragraph(f'Generated on: {today.strftime("%d-%m-%Y")}', styles['Normal']))
        elements.append(Spacer(1, 5*mm))

        table_data = [['#', 'Student', 'Class', 'Fee Head', 'Due Amount (₹)', 'Paid (₹)', 'Balance (₹)', 'Days Overdue']]
        for i, a in enumerate(qs, 1):
            days = (today - a.fee_structure.due_date).days if a.fee_structure.due_date <= today else 0
            table_data.append([
                str(i), a.student.name, str(a.student.student_class),
                a.fee_structure.fee_type.name, f'₹{a.total_amount:,.2f}',
                f'₹{a.paid_amount:,.2f}', f'₹{a.balance:,.2f}', str(max(0, days))
            ])

        t = Table(table_data, repeatRows=1)
        t.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F0EDE8')),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('LINEBELOW', (0, 0), (-1, 0), 1, colors.HexColor('#E0DDD8')),
            ('ALIGN', (-1, 0), (-1, -1), 'CENTER'),
        ]))

        # Color code rows by overdue days
        for i, a in enumerate(qs, 1):
            days = (today - a.fee_structure.due_date).days if a.fee_structure.due_date <= today else 0
            if days > 60:
                bg = colors.HexColor('#F8D7DA')
            elif days > 30:
                bg = colors.HexColor('#FFE5CC')
            elif days > 0:
                bg = colors.HexColor('#FFF3CD')
            else:
                continue
            t.setStyle(TableStyle([('BACKGROUND', (0, i), (-1, i), bg)]))

        elements.append(t)
        doc.build(elements)
        buffer.seek(0)

        response = HttpResponse(buffer, content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="defaulters_report.pdf"'
        return response


class DefaultersReportExcelView(LoginRequiredMixin, View):
    def get(self, request):
        import openpyxl
        from openpyxl.styles import Font, PatternFill

        class_filter = request.GET.get('class_filter', '')
        today = timezone.now().date()

        qs = FeeAssignment.objects.filter(
            is_paid=False, student__is_active=True
        ).select_related('student__student_class', 'fee_structure__fee_type')
        if class_filter:
            qs = qs.filter(student__student_class_id=class_filter)

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Defaulters Report'

        headers = ['#', 'Student', 'Class', 'Fee Head', 'Due Amount', 'Paid', 'Balance', 'Days Overdue']
        header_font = Font(bold=True)
        header_fill = PatternFill(start_color='F0EDE8', end_color='F0EDE8', fill_type='solid')

        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill

        for i, a in enumerate(qs, 1):
            days = (today - a.fee_structure.due_date).days if a.fee_structure.due_date <= today else 0
            ws.cell(row=i+1, column=1, value=i)
            ws.cell(row=i+1, column=2, value=a.student.name)
            ws.cell(row=i+1, column=3, value=str(a.student.student_class))
            ws.cell(row=i+1, column=4, value=a.fee_structure.fee_type.name)
            ws.cell(row=i+1, column=5, value=float(a.total_amount))
            ws.cell(row=i+1, column=6, value=float(a.paid_amount))
            ws.cell(row=i+1, column=7, value=float(a.balance))
            ws.cell(row=i+1, column=8, value=max(0, days))

            if days > 60:
                fill = PatternFill(start_color='F8D7DA', end_color='F8D7DA', fill_type='solid')
            elif days > 30:
                fill = PatternFill(start_color='FFE5CC', end_color='FFE5CC', fill_type='solid')
            elif days > 0:
                fill = PatternFill(start_color='FFF3CD', end_color='FFF3CD', fill_type='solid')
            else:
                fill = None

            if fill:
                for col_idx in range(1, 9):
                    ws.cell(row=i+1, column=col_idx).fill = fill

        for col in ws.columns:
            max_length = max(len(str(cell.value or '')) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = max_length + 4

        buffer = BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        response = HttpResponse(buffer, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename="defaulters_report.xlsx"'
        return response


class StudentLedgerPDFView(LoginRequiredMixin, View):
    def get(self, request):
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER, TA_RIGHT

        student_id = request.GET.get('student_id', '')
        if not student_id:
            return HttpResponse('Student ID required', status=400)

        student = get_object_or_404(Student, pk=student_id)
        payments = FeePayment.objects.filter(student=student).prefetch_related('items__fee_type').order_by('-date')
        assignments = FeeAssignment.objects.filter(student=student).select_related('fee_structure__fee_type')

        total_due = sum(a.total_amount for a in assignments)
        total_paid = sum(a.paid_amount for a in assignments)

        school = SchoolSettings.objects.first()
        school_name = school.name if school else 'School'

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=15*mm, bottomMargin=15*mm)
        styles = getSampleStyleSheet()
        elements = []

        title_style = ParagraphStyle('Title', parent=styles['Title'], fontSize=16,
                                      textColor=colors.HexColor('#1C1C1E'))
        elements.append(Paragraph(f'{school_name} — Student Ledger', title_style))
        elements.append(Spacer(1, 3*mm))

        info_style = ParagraphStyle('Info', parent=styles['Normal'], fontSize=10)
        elements.append(Paragraph(f'<b>Student:</b> {student.name} ({student.roll_no})', info_style))
        elements.append(Paragraph(f'<b>Class:</b> {student.student_class}', info_style))
        elements.append(Paragraph(f'<b>Total Due:</b> ₹{total_due:,.2f}  |  <b>Total Paid:</b> ₹{total_paid:,.2f}  |  <b>Balance:</b> ₹{total_due - total_paid:,.2f}', info_style))
        elements.append(Spacer(1, 5*mm))
        elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#E0DDD8')))
        elements.append(Spacer(1, 3*mm))

        # Fee assignments summary
        elements.append(Paragraph('<b>Fee Summary</b>', info_style))
        elements.append(Spacer(1, 2*mm))
        summary_data = [['Fee Head', 'Total', 'Paid', 'Balance', 'Status']]
        for a in assignments:
            status = 'Paid' if a.is_paid else 'Pending'
            summary_data.append([
                a.fee_structure.fee_type.name,
                f'₹{a.total_amount:,.2f}', f'₹{a.paid_amount:,.2f}',
                f'₹{a.balance:,.2f}', status
            ])

        st = Table(summary_data, colWidths=[120, 90, 90, 90, 70])
        st.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F0EDE8')),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('LINEBELOW', (0, 0), (-1, 0), 1, colors.HexColor('#E0DDD8')),
            ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
        ]))
        elements.append(st)
        elements.append(Spacer(1, 8*mm))

        # Payment history
        elements.append(Paragraph('<b>Payment History</b>', info_style))
        elements.append(Spacer(1, 2*mm))
        pay_data = [['Receipt No', 'Date', 'Mode', 'Fee Heads', 'Amount (₹)']]
        for p in payments:
            fee_heads = ', '.join([item.fee_type.name for item in p.items.all()])
            pay_data.append([
                p.receipt_no, p.date.strftime('%d-%m-%Y'), p.payment_mode,
                fee_heads, f'₹{p.total_amount:,.2f}'
            ])

        pt = Table(pay_data, colWidths=[90, 70, 60, 150, 90])
        pt.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F0EDE8')),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('LINEBELOW', (0, 0), (-1, 0), 1, colors.HexColor('#E0DDD8')),
            ('ALIGN', (-1, 0), (-1, -1), 'RIGHT'),
        ]))
        elements.append(pt)

        doc.build(elements)
        buffer.seek(0)

        response = HttpResponse(buffer, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="ledger_{student.roll_no}.pdf"'
        return response
