from django.db import models

from django.contrib.auth.models import User
import uuid

def generate_ref():
    return f"CEX{str(uuid.uuid4().int)[:6].upper()}"

class Task(models.Model):
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    STATUS_CHOICES = [
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('pending', 'Pending'),
        ('done', 'Done'),
    ]

    # Reference numbers
    internal_id = models.AutoField(primary_key=True)
    reference_number = models.CharField(max_length=20, unique=True, default=generate_ref, editable=False)

    # Core fields
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium')
    deadline = models.DateField(null=True, blank=True)

    # People
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_tasks')
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_tasks')
    followers = models.ManyToManyField(User, blank=True, related_name='followed_tasks')

    # Hierarchy
    parent_task = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='subtasks')

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"[{self.reference_number}] {self.title}"

    @property
    def days_until_deadline(self):
        from datetime import date
        if self.deadline:
            return (self.deadline - date.today()).days
        return None
    
    @property
    def deadline_label(self):
        days = self.days_until_deadline
        if days is None:
            return None
        if days < 0:
            return f"{abs(days)} days overdue"
        if days == 0:
            return "Due today"
        if days <= 3:
            return f"{days} days left"
        return None

    @property
    def status_color(self):
        return {
            'open': 'blue',
            'in_progress': 'amber',
            'pending': 'yellow',
            'done': 'green',
        }.get(self.status, 'gray')


class Comment(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)


class Attachment(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='attachments')
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    file = models.FileField(upload_to='attachments/')
    uploaded_at = models.DateTimeField(auto_now_add=True)