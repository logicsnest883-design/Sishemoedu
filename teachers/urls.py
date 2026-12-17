from django.urls import path
from . import views

urlpatterns = [
    path("dashboard/", views.teacher_dashboard, name="teacher_dashboard"),
    path("attendance/", views.teacher_attendance, name="teacher_attendance"),

    path("enter-scores/<int:test_id>/", views.enter_scores_grid, name="enter_scores"),
    path("tests/", views.view_tests, name="view_tests"),
    path("enter-scores/", views.enter_scores_list, name="enter_scores_list"),
    path("enter-scores/<str:test_type>/", views.enter_scores_grid, name="enter_scores"),

    path("class-register/", views.class_register, name="class_register"),

    path(
        "generate-mark-schedule/<str:test_type>/",
        views.generate_mark_schedule,
        name="generate_mark_schedule",
    ),

    path(
        "schemes/",
        views.teacher_schemes,
        name="teacher_schemes",
    ),

    path(
        "schemes/<int:grade_id>/<int:week>/",
        views.teacher_scheme_week,
        name="teacher_scheme_week",
    ),
    path(
    'schemes/<int:grade_id>/<int:week>/generate/',
    views.generate_scheme_content,
    name='generate_scheme_content'
    ),
    path(
    'schemes/<int:grade_id>/submit/',
    views.submit_scheme_of_work,
    name='submit_scheme_of_work'
    ),
]