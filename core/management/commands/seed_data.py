import random
from datetime import date, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import AcademicYear, SchoolSettings
from students.models import Class, Student
from fees.models import FeeType, FeeStructure, FeeAssignment, FeePayment, FeePaymentItem


class Command(BaseCommand):
    help = 'Seed database with realistic dummy data'

    def handle(self, *args, **options):
        self.stdout.write('Seeding database...\n')

        # School Settings
        school, _ = SchoolSettings.objects.get_or_create(
            pk=1,
            defaults={
                'name': 'Delhi Public School',
                'address': '15, Mathura Road, New Delhi - 110003',
                'phone': '+91 11 2435 6789',
            }
        )
        self.stdout.write(self.style.SUCCESS(f'  [OK] School: {school.name}'))

        # Academic Year
        year, _ = AcademicYear.objects.get_or_create(
            name='2024-25',
            defaults={
                'start_date': date(2024, 4, 1),
                'end_date': date(2025, 3, 31),
                'is_active': True,
            }
        )
        self.stdout.write(self.style.SUCCESS(f'  [OK] Academic Year: {year.name}'))

        # Classes
        class_data = [
            ('9', 'A'), ('9', 'B'), ('10', 'A'), ('10', 'B'), ('11', 'A'), ('12', 'A')
        ]
        classes = {}
        for name, section in class_data:
            cls, _ = Class.objects.get_or_create(name=name, section=section)
            classes[f'{name}{section}'] = cls
        self.stdout.write(self.style.SUCCESS(f'  [OK] Classes: {len(classes)} created'))

        # Fee Types
        fee_type_names = ['Tuition Fee', 'Exam Fee', 'Sports Fee', 'Library Fee', 'Development Fee']
        fee_types = {}
        for name in fee_type_names:
            ft, _ = FeeType.objects.get_or_create(name=name)
            fee_types[name] = ft
        self.stdout.write(self.style.SUCCESS(f'  [OK] Fee Types: {len(fee_types)} created'))

        # Fee Structures - amounts per class
        structure_data = {
            '10A': {'Tuition Fee': 5000, 'Exam Fee': 1500, 'Sports Fee': 2000, 'Library Fee': 500, 'Development Fee': 3000},
            '10B': {'Tuition Fee': 5000, 'Exam Fee': 1500, 'Sports Fee': 2000, 'Library Fee': 500, 'Development Fee': 3000},
            '9A': {'Tuition Fee': 4500, 'Exam Fee': 1200, 'Sports Fee': 1800, 'Library Fee': 400, 'Development Fee': 2500},
            '9B': {'Tuition Fee': 4500, 'Exam Fee': 1200, 'Sports Fee': 1800, 'Library Fee': 400, 'Development Fee': 2500},
            '11A': {'Tuition Fee': 5500, 'Exam Fee': 1800, 'Sports Fee': 2200, 'Library Fee': 600, 'Development Fee': 3500},
            '12A': {'Tuition Fee': 6000, 'Exam Fee': 2000, 'Sports Fee': 2500, 'Library Fee': 700, 'Development Fee': 4000},
        }

        due_dates = {
            'Tuition Fee': date(2024, 5, 15),
            'Exam Fee': date(2024, 7, 1),
            'Sports Fee': date(2024, 6, 1),
            'Library Fee': date(2024, 5, 1),
            'Development Fee': date(2024, 8, 1),
        }

        structures = {}
        for class_key, fees in structure_data.items():
            for fee_name, amount in fees.items():
                fs, _ = FeeStructure.objects.get_or_create(
                    fee_class=classes[class_key],
                    fee_type=fee_types[fee_name],
                    academic_year=year,
                    defaults={
                        'amount': Decimal(str(amount)),
                        'due_date': due_dates[fee_name],
                    }
                )
                structures[(class_key, fee_name)] = fs
        self.stdout.write(self.style.SUCCESS(f'  [OK] Fee Structures: {len(structures)} created'))

        # Students - realistic Indian names
        student_data = [
            ('Aarav Sharma', '2024001', '10A', 'Rajesh Sharma', '9876543210'),
            ('Diya Patel', '2024002', '10A', 'Amit Patel', '9876543211'),
            ('Vihaan Singh', '2024003', '10A', 'Gurpreet Singh', '9876543212'),
            ('Ananya Gupta', '2024004', '10B', 'Suresh Gupta', '9876543213'),
            ('Arjun Reddy', '2024005', '10B', 'Krishna Reddy', '9876543214'),
            ('Isha Verma', '2024006', '9A', 'Prakash Verma', '9876543215'),
            ('Kabir Khan', '2024007', '9A', 'Salman Khan', '9876543216'),
            ('Myra Joshi', '2024008', '9A', 'Hemant Joshi', '9876543217'),
            ('Reyansh Tiwari', '2024009', '9B', 'Anil Tiwari', '9876543218'),
            ('Sara Iyer', '2024010', '9B', 'Venkat Iyer', '9876543219'),
            ('Vivaan Mehta', '2024011', '11A', 'Deepak Mehta', '9876543220'),
            ('Priya Nair', '2024012', '11A', 'Sudhir Nair', '9876543221'),
            ('Aditya Choudhary', '2024013', '11A', 'Ramesh Choudhary', '9876543222'),
            ('Kavya Mishra', '2024014', '12A', 'Sanjay Mishra', '9876543223'),
            ('Rohan Das', '2024015', '12A', 'Tapan Das', '9876543224'),
            ('Sneha Kulkarni', '2024016', '12A', 'Vikas Kulkarni', '9876543225'),
            ('Arnav Saxena', '2024017', '10A', 'Manish Saxena', '9876543226'),
            ('Tara Bhatt', '2024018', '10B', 'Rajiv Bhatt', '9876543227'),
            ('Dev Malhotra', '2024019', '9A', 'Ashok Malhotra', '9876543228'),
            ('Nisha Agarwal', '2024020', '9B', 'Vikram Agarwal', '9876543229'),
        ]

        students = []
        for name, roll, class_key, parent, contact in student_data:
            student, _ = Student.objects.get_or_create(
                roll_no=roll,
                defaults={
                    'name': name,
                    'student_class': classes[class_key],
                    'parent_name': parent,
                    'contact': contact,
                    'is_active': True,
                }
            )
            students.append((student, class_key))
        self.stdout.write(self.style.SUCCESS(f'  [OK] Students: {len(students)} created'))

        # Fee Assignments for all students
        assignment_count = 0
        for student, class_key in students:
            for fee_name in fee_type_names:
                key = (class_key, fee_name)
                if key in structures:
                    _, created = FeeAssignment.objects.get_or_create(
                        student=student,
                        fee_structure=structures[key],
                        defaults={
                            'total_amount': structures[key].amount,
                            'paid_amount': 0,
                            'is_paid': False,
                        }
                    )
                    if created:
                        assignment_count += 1
        self.stdout.write(self.style.SUCCESS(f'  [OK] Fee Assignments: {assignment_count} created'))

        # Payment history
        # 12 fully paid, 5 partially paid, 3 zero (defaulters)
        fully_paid_students = students[:12]  # first 12
        partial_paid_students = students[12:17]  # next 5
        # last 3 are defaulters (no payments)

        payment_modes = ['Cash', 'UPI', 'Cheque', 'Cash', 'UPI', 'Online']
        payment_count = 0

        today = timezone.now().date()

        for student, class_key in fully_paid_students:
            assignments = FeeAssignment.objects.filter(student=student, is_paid=False)
            if not assignments.exists():
                continue

            # Random date in last 6 months
            days_ago = random.randint(10, 180)
            pay_date = today - timedelta(days=days_ago)

            receipt_no = FeePayment.generate_receipt_no()
            total = sum(a.total_amount - a.paid_amount for a in assignments)

            payment = FeePayment.objects.create(
                student=student,
                receipt_no=receipt_no,
                payment_mode=random.choice(payment_modes),
                total_amount=total,
                notes='',
            )
            # Override auto date
            FeePayment.objects.filter(pk=payment.pk).update(date=pay_date)

            for a in assignments:
                FeePaymentItem.objects.create(
                    payment=payment,
                    fee_assignment=a,
                    fee_type=a.fee_structure.fee_type,
                    amount_paid=a.total_amount - a.paid_amount,
                )
                a.paid_amount = a.total_amount
                a.is_paid = True
                a.save()

            payment_count += 1

        for student, class_key in partial_paid_students:
            assignments = list(FeeAssignment.objects.filter(student=student, is_paid=False))
            if not assignments:
                continue

            # Pay only 2-3 of the fee heads
            to_pay = random.sample(assignments, min(random.randint(2, 3), len(assignments)))

            days_ago = random.randint(10, 150)
            pay_date = today - timedelta(days=days_ago)

            receipt_no = FeePayment.generate_receipt_no()
            total = sum(a.total_amount - a.paid_amount for a in to_pay)

            payment = FeePayment.objects.create(
                student=student,
                receipt_no=receipt_no,
                payment_mode=random.choice(payment_modes),
                total_amount=total,
                notes='Partial payment',
            )
            FeePayment.objects.filter(pk=payment.pk).update(date=pay_date)

            for a in to_pay:
                FeePaymentItem.objects.create(
                    payment=payment,
                    fee_assignment=a,
                    fee_type=a.fee_structure.fee_type,
                    amount_paid=a.total_amount - a.paid_amount,
                )
                a.paid_amount = a.total_amount
                a.is_paid = True
                a.save()

            payment_count += 1

        self.stdout.write(self.style.SUCCESS(f'  [OK] Payments: {payment_count} created'))
        self.stdout.write(self.style.SUCCESS('\nDatabase seeded successfully!'))
        self.stdout.write(f'   - 12 students fully paid')
        self.stdout.write(f'   - 5 students partially paid')
        self.stdout.write(f'   - 3 students are defaulters (zero payment)')
