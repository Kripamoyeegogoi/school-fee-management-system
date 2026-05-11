from django.contrib import admin
from .models import Class, Student


@admin.register(Class)
class ClassAdmin(admin.ModelAdmin):
    list_display = ['name', 'section']


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['name', 'roll_no', 'student_class', 'is_active']
    list_filter = ['student_class', 'is_active']
    search_fields = ['name', 'roll_no']
