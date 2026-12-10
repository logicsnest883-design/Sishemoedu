from django.contrib import admin
from .models import (
    ReportCard,
    ReportComment,
    ReportCommentSuggestion,
    HeadteacherSignature,
    ReportCardStamp,
)


@admin.register(ReportCard)
class ReportCardAdmin(admin.ModelAdmin):
    list_display = ("student", "term", "year", "status")
    list_filter = ("term", "year", "status")
    search_fields = (
        "student__profile__user__first_name",
        "student__profile__user__last_name",
    )


@admin.register(ReportCommentSuggestion)
class ReportCommentSuggestionAdmin(admin.ModelAdmin):
    list_display = ("role", "category", "comment", "is_active")
    list_filter = ("role", "category", "is_active")
    search_fields = ("comment",)


@admin.register(ReportComment)
class ReportCommentAdmin(admin.ModelAdmin):
    list_display = (
        "report",
        "teacher_submitted_at",
        "headteacher_submitted_at",
        "parent_submitted_at",
    )


@admin.register(HeadteacherSignature)
class HeadteacherSignatureAdmin(admin.ModelAdmin):
    list_display = ("__str__", "updated_at")
    readonly_fields = ("updated_at",)

    def has_add_permission(self, request):
        return not HeadteacherSignature.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False




@admin.register(ReportCardStamp)
class ReportCardStampAdmin(admin.ModelAdmin):
    list_display = ("__str__", "updated_at")
    readonly_fields = ("updated_at",)

    def has_add_permission(self, request):
        return not ReportCardStamp.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

