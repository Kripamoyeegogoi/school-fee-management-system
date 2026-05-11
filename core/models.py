from django.db import models


class AcademicYear(models.Model):
    name = models.CharField(max_length=20, unique=True)
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=False)

    class Meta:
        ordering = ['-start_date']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if self.is_active:
            AcademicYear.objects.filter(is_active=True).exclude(pk=self.pk).update(is_active=False)
        super().save(*args, **kwargs)


class SchoolSettings(models.Model):
    name = models.CharField(max_length=200, default='Delhi Public School')
    address = models.TextField(default='123 Education Lane, New Delhi')
    phone = models.CharField(max_length=20, default='+91 11 2345 6789')
    logo = models.ImageField(upload_to='school/', blank=True, null=True)

    class Meta:
        verbose_name = 'School Settings'
        verbose_name_plural = 'School Settings'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        # Ensure only one instance exists
        if not self.pk and SchoolSettings.objects.exists():
            existing = SchoolSettings.objects.first()
            self.pk = existing.pk
        super().save(*args, **kwargs)
