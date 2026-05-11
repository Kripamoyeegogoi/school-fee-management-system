from django.db import models
from students.models import Class, Student
from core.models import AcademicYear


class FeeType(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class FeeStructure(models.Model):
    fee_class = models.ForeignKey(Class, on_delete=models.CASCADE, related_name='fee_structures')
    fee_type = models.ForeignKey(FeeType, on_delete=models.CASCADE, related_name='fee_structures')
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name='fee_structures')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    due_date = models.DateField()

    class Meta:
        unique_together = ['fee_class', 'fee_type', 'academic_year']
        ordering = ['fee_class', 'fee_type']

    def __str__(self):
        return f"{self.fee_class} - {self.fee_type} - ₹{self.amount}"


class FeeAssignment(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='fee_assignments')
    fee_structure = models.ForeignKey(FeeStructure, on_delete=models.CASCADE, related_name='assignments')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_paid = models.BooleanField(default=False)

    class Meta:
        unique_together = ['student', 'fee_structure']
        ordering = ['student', 'fee_structure__fee_type']

    def __str__(self):
        return f"{self.student} - {self.fee_structure.fee_type} - ₹{self.balance}"

    @property
    def balance(self):
        return self.total_amount - self.paid_amount

    @property
    def fee_type_name(self):
        return self.fee_structure.fee_type.name

    @property
    def due_date(self):
        return self.fee_structure.due_date


class FeePayment(models.Model):
    PAYMENT_MODES = [
        ('Cash', 'Cash'),
        ('Online', 'Online'),
        ('Cheque', 'Cheque'),
        ('UPI', 'UPI'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='payments')
    receipt_no = models.CharField(max_length=20, unique=True)
    date = models.DateField(auto_now_add=True)
    payment_mode = models.CharField(max_length=10, choices=PAYMENT_MODES)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    notes = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.receipt_no} - {self.student.name}"

    @staticmethod
    def generate_receipt_no():
        from django.utils import timezone
        year = timezone.now().year
        last = FeePayment.objects.filter(
            receipt_no__startswith=f'RCP-{year}'
        ).order_by('-receipt_no').first()
        if last:
            last_num = int(last.receipt_no.split('-')[-1])
            new_num = last_num + 1
        else:
            new_num = 1
        return f'RCP-{year}-{new_num:04d}'


class FeePaymentItem(models.Model):
    payment = models.ForeignKey(FeePayment, on_delete=models.CASCADE, related_name='items')
    fee_assignment = models.ForeignKey(FeeAssignment, on_delete=models.CASCADE, related_name='payment_items')
    fee_type = models.ForeignKey(FeeType, on_delete=models.CASCADE)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.fee_type.name} - ₹{self.amount_paid}"
