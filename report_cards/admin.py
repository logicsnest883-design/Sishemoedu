
from django.contrib import admin
from .models import ReportCard, ReportComment, ReportCommentSuggestion


@admin.register(ReportCard)
class ReportCardAdmin(admin.ModelAdmin):
    list_display = ("student", "term", "year", "status")
    list_filter = ("term", "year", "status")
    search_fields = ("student__first_name", "student__last_name")


@admin.register(ReportCommentSuggestion)
class ReportCommentSuggestionAdmin(admin.ModelAdmin):
    list_display = ("role", "category", "comment", "is_active")
    list_filter = ("role", "category", "is_active")
    search_fields = ("comment",)


@admin.register(ReportComment)
class ReportCommentAdmin(admin.ModelAdmin):
    list_display = ("report", "teacher_submitted_at",
                    "headteacher_submitted_at", "parent_submitted_at")
