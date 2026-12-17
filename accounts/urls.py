from django.urls import path
from . import views

urlpatterns = [
    path("system-admin/login/", views.admin_login, name="admin_login"),
    path("system-admin/dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("logout/", views.user_logout, name="logout"),

    path("teacher/login/", views.teacher_login, name="teacher_login"),
    path("teacher/dashboard/", views.teacher_dashboard, name="teacher_dashboard"),

    path(
        "admin/payment-history/",
        views.payment_history,
        name="payment_history",
    ),
    path(
        "admin/fees/",
        views.admin_fees,
        name="admin_fees",
    ),
    path(
        "admin/pending-payments/",
        views.pending_payments,
        name="pending_payments",
    ),
    path(
        "admin/payment/<int:payment_id>/",
        views.payment_verification_detail,
        name="payment_verification_detail",
    ),
    path(
        "admin/payment/<int:payment_id>/confirm/",
        views.confirm_payment,
        name="confirm_payment",
    ),
    path(
        "admin/payment/<int:payment_id>/reject/",
        views.reject_payment,
        name="reject_payment",
    ),

    path("parent/login/", views.parent_login, name="parent_login"),
    path("parent/dashboard/", views.parent_dashboard, name="parent_dashboard"),

    path(
        "parent-access/",
        views.parent_access_control,
        name="parent_access_control",
    ),
    path(
        "parent-access/grade/<int:grade_id>/",
        views.parent_access_grade,
        name="parent_access_grade",
    ),
    path(
        "parent-access/<int:parent_id>/update/",
        views.update_parent_access,
        name="update_parent_access",
    ),

    path(
        "class-lists/",
        views.class_lists,
        name="class_lists",
    ),
    path(
        "class-lists/<int:grade_id>/",
        views.class_list_detail,
        name="class_list_detail",
    ),

    path(
        "school-admin-dashboard/",
        views.school_admin_dashboard,
        name="school_admin_dashboard",
    ),

    # path("parent/child/<int:student_id>/", views.parent_child_detail, name="parent_child_detail"),

    path(
        "parent/tests/<int:student_id>/<str:test_type>/",
        views.parent_test_detail,
        name="parent_test_detail",
    ),

    path(
        "school-admin/tests/",
        views.admin_tests,
        name="admin_tests",
    ),
    path(
        "school-admin/tests/<int:grade_id>/",
        views.admin_grade_tests,
        name="admin_grade_tests",
    ),
    path(
        "school-admin/tests/<int:grade_id>/<str:test_type>/schedule/",
        views.admin_mark_schedule,
        name="admin_mark_schedule",
    ),

    path(
        "school-admin/attendance/",
        views.admin_attendance,
        name="admin_attendance",
    ),
    path(
        "school-admin/attendance/<int:grade_id>/",
        views.admin_grade_attendance,
        name="admin_grade_attendance",
    ),
    path(
        "school-admin/attendance/<int:grade_id>/<int:year>/<str:term>/<int:week>/",
        views.admin_attendance_detail,
        name="admin_attendance_detail",
    ),

    path(
        "admin/mark-schedule/<int:grade_id>/<str:test_type>/download/",
        views.download_mark_schedule_pdf,
        name="download_mark_schedule_pdf",
    ),

    path(
        "headteacher/schemes/",
        views.headteacher_schemes,
        name="headteacher_schemes",
    ),
    path(
        "headteacher/schemes/grade/<int:grade_id>/",
        views.headteacher_grade_schemes,
        name="headteacher_grade_schemes",
    ),
    path(
        "headteacher/schemes/grade/<int:grade_id>/detail/",
        views.headteacher_scheme_detail,
        name="headteacher_scheme_detail",
    ),
    path(
        "headteacher/schemes/grade/<int:grade_id>/review/",
        views.review_scheme_of_work,
        name="review_scheme_of_work",
    ),
]