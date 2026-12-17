from django.db import models
from accounts.models import UserProfile
from students.models import Grade, Student
from Core.models import Subject



# Types of tests
class TestType(models.TextChoices):
    FORTNIGHT_1 = "1st Fortnight Test", "1st Fortnight Test"
    MONTHLY_1 = "1st Monthly Test", "1st Monthly Test"
    MID_TERM = "Mid-Term Test", "Mid-Term Test"
    FORTNIGHT_2 = "2nd Fortnight Test", "2nd Fortnight Test"
    MONTHLY_2 = "2nd Monthly Test", "2nd Monthly Test"
    END_TERM = "End of Term Test", "End of Term Test"



TEST_ORDER = [
    "1st Fortnight Test",
    "1st Monthly Test",
    "Mid-Term Test",
    "2nd Fortnight Test",
    "2nd Monthly Test",
    "End of Term Test",
]

class Meta:
    ordering = ["test_date", "id"]
    constraints = [
        models.UniqueConstraint(
            fields=[
                "grade",
                "subject",
                "test_type",
                "term",
                "year",
            ],
            name="unique_test_per_period"
        )
    ]


# Test model
class Test(models.Model):

    TERM_CHOICES = [
        ("Term 1", "Term 1"),
        ("Term 2", "Term 2"),
        ("Term 3", "Term 3"),
    ]

    grade = models.ForeignKey(
        Grade,
        on_delete=models.CASCADE,
        related_name="tests"
    )

    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name="tests"
    )

    test_type = models.CharField(
        max_length=50,
        choices=TestType.choices
    )

    term = models.CharField(
        max_length=10,
        choices=TERM_CHOICES,
        default="Term 1"
    )

    year = models.PositiveIntegerField(default=2026)

    test_date = models.DateField(auto_now_add=True)

    max_score = models.PositiveIntegerField(default=100)

    def save(self, *args, **kwargs):
        if self.grade and self.grade.name == "Grade 7":
            self.max_score = 150
        else:
            self.max_score = 100
        super().save(*args, **kwargs)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=[
                    "grade",
                    "subject",
                    "test_type",
                    "term",
                    "year",
                ],
                name="unique_test_per_period"
            )
        ]

    def __str__(self):
        return (
            f"{self.grade.name} - "
            f"{self.subject.name} - "
            f"{self.test_type} - "
            f"{self.term} - "
            f"{self.year}"
        )

    @property
    def teacher(self):
        return self.grade.teacher


# Score for each student
class StudentScore(models.Model):
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name="scores")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="scores")
    score = models.PositiveIntegerField(null=True, blank=True)

    def __str__(self):
        return f"{self.student} - {self.test.test_type} - {self.score}"


from django.db import models
from students.models import Student


class Attendance(models.Model):

    STATUS_CHOICES = [
        ("P", "Present"),
        ("A", "Absent"),
    ]

    TERM_CHOICES = [
        ("Term 1", "Term 1"),
        ("Term 2", "Term 2"),
        ("Term 3", "Term 3"),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE)

    year = models.IntegerField(default=2026)

    term = models.CharField(
        max_length=10,
        choices=TERM_CHOICES,
        default="Term 1"
    )

    week = models.IntegerField()

    day = models.CharField(max_length=10)

    status = models.CharField(
        max_length=1,
        choices=STATUS_CHOICES
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "year", "term", "week", "day"],
                name="unique_student_attendance"
            )
        ]

        ordering = ["-year", "term", "week"]

    def __str__(self):
        return f"{self.student} - {self.term} {self.year} - Week {self.week} - {self.day}"










from django.db import models
from django.conf import settings


class SchemeOfWork(models.Model):

    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('returned', 'Returned'),
        ('approved', 'Approved'),
    ]

    grade = models.ForeignKey(
        'students.Grade',
        on_delete=models.CASCADE,
        related_name='schemes'
    )

    subject = models.CharField(max_length=100)

    term = models.CharField(max_length=30)

    year = models.PositiveIntegerField()

    week = models.PositiveIntegerField()

    # SCHEME CONTENT
    topic_subtopic = models.TextField()

    learning_outcomes = models.TextField()

    knowledge = models.TextField()

    skills = models.TextField()

    values = models.TextField()

    teaching_methods = models.TextField()

    teaching_learning_aids = models.TextField()

    references = models.TextField()

    # SUBMISSION AND REVIEW
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft'
    )

    submitted_at = models.DateTimeField(
        null=True,
        blank=True
    )

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_schemes'
    )

    review_comment = models.TextField(
        blank=True
    )

    # TIMESTAMPS
    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:

        ordering = ['week']

        constraints = [
            models.UniqueConstraint(
                fields=[
                    'grade',
                    'subject',
                    'term',
                    'year',
                    'week'
                ],
                name='unique_weekly_scheme'
            )
        ]

    def __str__(self):

        return (
            f"{self.grade} - {self.subject} - "
            f"{self.term} {self.year} - Week {self.week}"
        )