from django.db import models


class Class(models.Model):
    name = models.CharField(max_length=10)
    section = models.CharField(max_length=5, blank=True, default='')

    class Meta:
        verbose_name_plural = 'Classes'
        ordering = ['name', 'section']
        unique_together = ['name', 'section']

    def __str__(self):
        if self.section:
            return f"{self.name}-{self.section}"
        return self.name

    @property
    def display_name(self):
        return str(self)


class Student(models.Model):
    name = models.CharField(max_length=150)
    roll_no = models.CharField(max_length=20, unique=True)
    student_class = models.ForeignKey(Class, on_delete=models.CASCADE, related_name='students')
    parent_name = models.CharField(max_length=150)
    contact = models.CharField(max_length=15)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['student_class', 'roll_no']

    def __str__(self):
        return f"{self.name} ({self.roll_no})"
