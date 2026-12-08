"""
URL configuration for SchoolLibrary project.
"""

from django.contrib import admin
from django.urls import path, include

from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("", include("accounts.urls")),
    path("admin/timetables/", include("timetables.urls")),

    path('admin/', admin.site.urls),

    path("", include("Core.urls")),
    path("", include("students.urls")),
    path("parents/", include("parents.urls")),
    path("fees/", include("fees.urls")),
    path("", include("teachers.urls")),
    path('events/', include('events.urls')),
    path("games/", include("games.urls")),
    path("admin/timetables/", include("timetables.urls")),
    path("graduation-quiz/", include("graduation_quiz.urls")),
    path("report-cards/", include("report_cards.urls")),
]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )