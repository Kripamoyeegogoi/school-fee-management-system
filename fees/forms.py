from django import forms
from .models import FeeType, FeeStructure
from students.models import Class
from core.models import AcademicYear


class FeeTypeForm(forms.ModelForm):
    class Meta:
        model = FeeType
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Tuition Fee'}),
        }


class FeeStructureForm(forms.ModelForm):
    class Meta:
        model = FeeStructure
        fields = ['fee_class', 'fee_type', 'academic_year', 'amount', 'due_date']
        widgets = {
            'fee_class': forms.Select(attrs={'class': 'form-select'}),
            'fee_type': forms.Select(attrs={'class': 'form-select'}),
            'academic_year': forms.Select(attrs={'class': 'form-select'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'due_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }
        labels = {
            'fee_class': 'Class',
        }


class BulkAssignForm(forms.Form):
    fee_class = forms.ModelChoiceField(
        queryset=Class.objects.all(),
        label='Class',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    academic_year = forms.ModelChoiceField(
        queryset=AcademicYear.objects.all(),
        label='Academic Year',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
