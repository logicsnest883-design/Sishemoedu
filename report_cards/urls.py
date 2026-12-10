from django.urls import path
from . import views

app_name = "report_cards"

urlpatterns = [
    path(
        "parent/<int:student_id>/<str:term>/<int:year>/",
        views.parent_report_card,
        name="parent_report_card",
    ),

    path(
        "teacher/<int:student_id>/<str:term>/<int:year>/",
        views.teacher_report_card,
        name="teacher_report_card",
    ),

    path(
        "headteacher/<int:student_id>/<str:term>/<int:year>/",
        views.headteacher_report_card,
        name="headteacher_report_card",
    ),

    path(
        "teacher/save-comment/<int:report_id>/",
        views.save_teacher_comment,
        name="save_teacher_comment",
    ),

    path(
        "teacher/submit/<int:report_id>/",
        views.submit_teacher_report,
        name="submit_teacher_report",
    ),

    path(
        "headteacher/save-comment/<int:report_id>/",
        views.save_headteacher_comment,
        name="save_headteacher_comment",
    ),

    path(
        "headteacher/publish/<int:report_id>/",
        views.publish_report,
        name="publish_report",
    ),

    path(
        "parent/save-comment/<int:report_id>/",
        views.save_parent_comment,
        name="save_parent_comment",
    ),

    path(
        "teacher/",
        views.teacher_report_cards_list,
        name="teacher_report_cards_list",
    ),

    path(
        "headteacher/grades/",
        views.headteacher_report_grades,
        name="headteacher_report_grades",
    ),

    path(
        "headteacher/grades/<int:grade_id>/",
        views.headteacher_grade_learners,
        name="headteacher_grade_learners",
    ),
    path(
    "headteacher/return/<int:report_id>/",
    views.return_report_to_teacher,
    name="return_report_to_teacher"
    ),
    path(
    "download/<int:student_id>/<str:term>/<int:year>/",
    views.download_report_card,
    name="download_report_card"
    ),
]