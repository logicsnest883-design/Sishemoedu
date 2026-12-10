
from django.db import models
from students.models import Student


class ReportCard(models.Model):

    TERM_CHOICES = [
        ("Term 1", "Term 1"),
        ("Term 2", "Term 2"),
        ("Term 3", "Term 3"),
    ]

    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("submitted", "Submitted for Review"),
        ("returned", "Returned for Corrections"),
        ("published", "Published"),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="report_cards"
    )

    term = models.CharField(
        max_length=10,
        choices=TERM_CHOICES
    )

    year = models.PositiveIntegerField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="draft"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "term", "year"],
                name="unique_student_term_report"
            )
        ]
        ordering = ["-year", "term"]

    def __str__(self):
        return f"{self.student} - {self.term} - {self.year}"


class ReportCommentSuggestion(models.Model):

    ROLE_CHOICES = [
        ("teacher", "Teacher"),
        ("headteacher", "Headteacher"),
    ]

    CATEGORY_CHOICES = [
        ("excellent", "Excellent Performance"),
        ("good", "Good Performance"),
        ("average", "Average Performance"),
        ("below_average", "Below Average"),
        ("poor", "Poor Performance"),
        ("improvement", "Needs Improvement"),
        ("encouragement", "Encouragement"),
        ("behaviour", "Behaviour and Discipline"),
        ("attendance", "Attendance and Participation"),
    ]

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES
    )

    category = models.CharField(
        max_length=30,
        choices=CATEGORY_CHOICES
    )

    comment = models.TextField()

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["role", "category", "id"]

    def __str__(self):
        return f"{self.role} - {self.category}"


class ReportComment(models.Model):

    report = models.OneToOneField(
        ReportCard,
        on_delete=models.CASCADE,
        related_name="comments"
    )

    teacher_comment = models.TextField(blank=True)

    teacher_suggestion = models.ForeignKey(
        ReportCommentSuggestion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="teacher_reports"
    )

    headteacher_comment = models.TextField(blank=True)
    headteacher_return_reason = models.TextField(blank=True)

    headteacher_suggestion = models.ForeignKey(
        ReportCommentSuggestion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="headteacher_reports"
    )

    parent_comment = models.TextField(blank=True)

    teacher_submitted_at = models.DateTimeField(
        null=True,
        blank=True
    )

    headteacher_submitted_at = models.DateTimeField(
        null=True,
        blank=True
    )

    parent_submitted_at = models.DateTimeField(
        null=True,
        blank=True
    )

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Comments - {self.report}"

class HeadteacherSignature(models.Model):

    signature = models.ImageField(
        upload_to="report_cards/signatures/"
    )

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return "Headteacher Digital Signature"



class ReportCardStamp(models.Model):
    stamp = models.ImageField(
        upload_to="report_cards/stamps/"
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return "Report Card Stamp"