# processor/models.py

import os
from django.db import models
from django.utils import timezone

# A function to define the upload path for bill images
def bill_image_path(instance, filename):
    # Files will be uploaded to MEDIA_ROOT/bills/<session_id>/<filename>
    return f'bills/{instance.report_session.id}/{filename}'

class ReportSession(models.Model):
    """Groups multiple bill records into a single report."""
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Report Session {self.id} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"

class BillRecord(models.Model):
    """Stores data for a single uploaded bill."""
    report_session = models.ForeignKey(ReportSession, on_delete=models.CASCADE, related_name='bills')
    image = models.ImageField(upload_to=bill_image_path)
    original_total = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    rounded_total = models.IntegerField(null=True, blank=True)
    parcel_count = models.IntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Bill from {os.path.basename(self.image.name)} - Total: {self.rounded_total}"