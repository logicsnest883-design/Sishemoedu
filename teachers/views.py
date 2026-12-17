from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.forms import modelformset_factory
from .models import Test, StudentScore, TestType
from students.models import Grade, Student
from .forms import StudentScoreForm
from django.utils import timezone
from Core.models import Subject

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse
from urllib.parse import urlencode

from students.models import Grade
from .models import SchemeOfWork
import json
import urllib.request
import urllib.error

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.db import transaction
from django.utils import timezone
from django.http import HttpResponseForbidden

from students.models import Grade
from .models import SchemeOfWork


@login_required
def teacher_dashboard(request):

    profile = request.user.userprofile

    # ---------------------------------
    # CHECK TEACHER ACCESS
    # ---------------------------------
    if profile.role != "teacher":
        messages.error(request, "Access denied.")
        return redirect("teacher_login")

    # ---------------------------------
    # GET ASSIGNED GRADE
    # ---------------------------------
    try:
        grade = profile.assigned_grade
    except Grade.DoesNotExist:
        messages.error(request, "No grade assigned to you.")
        return redirect("teacher_login")

    # ---------------------------------
    # CURRENT ACADEMIC PERIOD
    # ---------------------------------
    current_year = 2026
    current_term = "Term 1"

    # ---------------------------------
    # AUTOMATICALLY ENSURE TESTS EXIST
    # FOR EVERY SUBJECT
    # ---------------------------------
    subjects = Subject.objects.filter(
        section__grades__name=grade.name
    ).order_by("name")

    for subject in subjects:

        for test_type_value, _ in TestType.choices:

            Test.objects.get_or_create(
                grade=grade,
                subject=subject,
                test_type=test_type_value,
                term=current_term,
                year=current_year,
                defaults={
                    "max_score": 100
                }
            )

    # ---------------------------------
    # FETCH TESTS FOR CURRENT PERIOD
    # ---------------------------------
    tests_by_type = {}

    for test_type_value, test_type_label in TestType.choices:

        tests_by_type[test_type_label] = Test.objects.filter(
            grade=grade,
            test_type=test_type_value,
            term=current_term,
            year=current_year
        ).select_related("subject")

    # ---------------------------------
    # FETCH STUDENTS
    # ---------------------------------
    students = Student.objects.filter(
        grade=grade
    )

    # ---------------------------------
    # CONTEXT
    # ---------------------------------
    context = {
        "grade": grade,
        "students": students,
        "tests_by_type": tests_by_type,

        # Academic period
        "current_year": current_year,
        "current_term": current_term,
    }

    return render(
        request,
        "accounts/teacher_dashboard.html",
        context
    )






def secondary_points(percentage):
    """
    Convert a percentage into the secondary-school points system.
    """

    if percentage >= 85:
        return 1
    elif percentage >= 75:
        return 2
    elif percentage >= 70:
        return 3
    elif percentage >= 65:
        return 4
    elif percentage >= 60:
        return 5
    elif percentage >= 55:
        return 6
    elif percentage >= 50:
        return 7
    elif percentage >= 45:
        return 8
    elif percentage >= 40:
        return 9

    return None




def calculate_secondary_best6(subject_scores):

    entered_subjects = [
        item
        for item in subject_scores
        if item.get("score") is not None
        and item.get("points") is not None
    ]

    entered_subjects.sort(
        key=lambda item: item["points"]
    )

    selected = entered_subjects[:6]

    total_points = sum(
        item["points"]
        for item in selected
    )

    return {
        "subjects": selected,
        "total": total_points,
        "count": len(selected),
    }


















def calculate_grade7_best6(subject_scores):
    """
    Grade 7 Best 6:

    1. Special Paper 1 is compulsory.
    2. Special Paper 2 is compulsory.
    3. Four highest remaining subjects are selected.
    4. Best 6 is calculated using the actual marks entered.
    5. Percentages are calculated only for display purposes.
    """

    compulsory = []
    other_subjects = []

    for item in subject_scores:

        score = item.get("score")
        max_score = item.get("max_score")
        subject = item.get("subject")

        if score is None or not max_score:
            continue

        percentage = round(
            (score / max_score) * 100,
            2
        )

        item["percentage"] = percentage

        subject_name = subject.name.strip().lower()

        if subject_name in [
            "special paper 1",
            "special paper 2",
        ]:
            compulsory.append(item)

        else:
            other_subjects.append(item)

    # Sort remaining subjects by actual marks
    other_subjects.sort(
        key=lambda x: x["score"],
        reverse=True
    )

    # Select four highest remaining subjects
    selected_other = other_subjects[:4]

    # Special Paper 1 + Special Paper 2 + four highest subjects
    selected = compulsory + selected_other

    # Sort selected subjects by actual marks
    selected.sort(
        key=lambda x: x["score"],
        reverse=True
    )

    # Best 6 total uses the actual marks entered
    total = sum(
        item["score"]
        for item in selected
    )

    # Average is also based on the actual marks
    best6_average = (
        round(total / len(selected), 2)
        if selected
        else 0
    )

    return {
        "subjects": selected,
        "total": total,
        "average": best6_average,
        "count": len(selected),
    }












@login_required
def enter_scores_grid(request, test_type):
    profile = request.user.userprofile

    if profile.role != "teacher":
        messages.error(request, "Access denied.")
        return redirect("teacher_login")

    grade = profile.assigned_grade

    if not grade:
        messages.error(request, "No grade assigned to you.")
        return redirect("teacher_dashboard")

    year = request.GET.get("year")
    term = request.GET.get("term")

    if not year or not term:
        messages.error(
            request,
            "Please select the academic year and term first.",
        )
        return redirect("enter_scores_list")

    try:
        year = int(year)
    except (ValueError, TypeError):
        messages.error(request, "Invalid academic year.")
        return redirect("enter_scores_list")

    students = Student.objects.filter(
        grade=grade
    ).select_related("profile__user")

    subjects = Subject.objects.filter(
        section__grades__name=grade.name
    ).order_by("name")

    correct_max_score = (
        150
        if grade.name.strip().lower() == "grade 7"
        else 100
    )

    for subject in subjects:
        test, created = Test.objects.get_or_create(
            grade=grade,
            subject=subject,
            test_type=test_type,
            term=term,
            year=year,
            defaults={
                "max_score": correct_max_score,
            },
        )

        if test.max_score != correct_max_score:
            test.max_score = correct_max_score
            test.save(
                update_fields=["max_score"]
            )

    tests = Test.objects.filter(
        grade=grade,
        test_type=test_type,
        term=term,
        year=year,
    ).select_related("subject")

    if request.method == "POST":
        errors = []

        for student in students:
            for subject in subjects:
                field_name = (
                    f"score_{student.id}_{subject.id}"
                )

                value = request.POST.get(field_name)

                test = tests.filter(
                    subject=subject
                ).first()

                if not test:
                    continue

                if value in (None, ""):
                    continue

                try:
                    score_value = int(value)

                except (ValueError, TypeError):
                    errors.append(
                        f"Invalid score for "
                        f"{student.first_name} "
                        f"{student.last_name} - "
                        f"{subject.name}."
                    )
                    continue

                if (
                    score_value < 0
                    or score_value > test.max_score
                ):
                    errors.append(
                        f"{student.first_name} "
                        f"{student.last_name} - "
                        f"{subject.name}: "
                        f"score must be between 0 and "
                        f"{test.max_score}."
                    )
                    continue

                score_obj, created = (
                    StudentScore.objects.get_or_create(
                        student=student,
                        test=test,
                    )
                )

                score_obj.score = score_value
                score_obj.save()

        if errors:
            for error in errors:
                messages.error(request, error)
        else:
            messages.success(
                request,
                f"Scores saved successfully for "
                f"{test_type} - {term}, {year}.",
            )

        return redirect(
            f"/enter-scores/{test_type}/?year={year}&term={term}"
        )

    rows = []

    is_grade7 = (
        grade.name.strip().lower() == "grade 7"
    )

    is_secondary = (
        grade.name.strip().lower().startswith("form")
    )

    for student in students:
        subject_scores = []

        for subject in subjects:
            test = tests.filter(
                subject=subject
            ).first()

            if test:
                score_obj = StudentScore.objects.filter(
                    student=student,
                    test=test,
                ).first()

                score_value = (
                    score_obj.score
                    if score_obj
                    else None
                )

                percentage = None
                points = None

                if score_value is not None:
                    percentage = round(
                        (score_value / test.max_score) * 100,
                        2,
                    )

                    if is_secondary:
                        points = secondary_points(
                            percentage
                        )

                subject_scores.append(
                    {
                        "subject": subject,
                        "score": score_value,
                        "max_score": test.max_score,
                        "percentage": percentage,
                        "points": points,
                        "test_id": test.id,
                    }
                )

            else:
                subject_scores.append(
                    {
                        "subject": subject,
                        "score": None,
                        "max_score": None,
                        "percentage": None,
                        "points": None,
                        "test_id": None,
                    }
                )

        if is_grade7:
            best6 = calculate_grade7_best6(
                subject_scores
            )

            total = best6["total"]
            average = best6["average"]
            best6_subjects = best6["subjects"]

            secondary_total_points = None

        elif is_secondary:
            entered = [
                item
                for item in subject_scores
                if item["score"] is not None
            ]

            total = sum(
                item["score"]
                for item in entered
            )

            average = (
                round(
                    sum(
                        item["percentage"]
                        for item in entered
                    ) / len(entered),
                    2,
                )
                if entered
                else 0
            )

            secondary_best6 = calculate_secondary_best6(
                subject_scores
            )

            secondary_total_points = (
                secondary_best6["total"]
                if secondary_best6["count"] > 0
                else None
            )

            best6_subjects = secondary_best6["subjects"]

        else:
            entered = [
                item
                for item in subject_scores
                if item["score"] is not None
            ]

            total = sum(
                item["score"]
                for item in entered
            )

            average = (
                round(
                    sum(
                        item["percentage"]
                        for item in entered
                    ) / len(entered),
                    2,
                )
                if entered
                else 0
            )

            best6_subjects = []
            secondary_total_points = None

        rows.append(
            {
                "student": student,
                "subject_scores": subject_scores,
                "total": total,
                "average": average,
                "best6_subjects": best6_subjects,
                "secondary_total_points": secondary_total_points,
            }
        )

    rows = sorted(
        rows,
        key=lambda x: x["total"],
        reverse=True,
    )

    return render(
        request,
        "teachers/enter_scores_grid.html",
        {
            "rows": rows,
            "subjects": subjects,
            "test_type": test_type,
            "grade": grade,
            "year": year,
            "term": term,
            "is_grade7": is_grade7,
            "is_secondary": is_secondary,
        },
    )







from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Test

@login_required
def generate_mark_schedule(request, test_type):
    profile = request.user.userprofile

    if profile.role != "teacher":
        messages.error(request, "Access denied.")
        return redirect("teacher_login")

    grade = profile.assigned_grade

    if not grade:
        messages.error(request, "No grade assigned to you.")
        return redirect("teacher_dashboard")

    year = request.GET.get("year")
    term = request.GET.get("term")

    if not year or not term:
        messages.error(request, "Year and term are required.")
        return redirect("enter_scores_list")

    try:
        year = int(year)
    except (ValueError, TypeError):
        messages.error(request, "Invalid academic year.")
        return redirect("enter_scores_list")

    is_grade7 = (
        grade.name.strip().lower() == "grade 7"
    )

    is_secondary = (
        grade.name.strip().lower().startswith("form")
    )

    subjects = Subject.objects.filter(
        section__grades__name=grade.name
    ).order_by("name")

    tests = Test.objects.filter(
        grade=grade,
        test_type=test_type,
        term=term,
        year=year,
    ).select_related("subject")

    students = Student.objects.filter(
        grade=grade
    ).select_related("profile__user")

    rows = []

    for student in students:
        subject_scores = []

        for subject in subjects:
            test = tests.filter(
                subject=subject
            ).first()

            score = None
            percentage = None
            points = None

            if test:
                score_obj = StudentScore.objects.filter(
                    student=student,
                    test=test,
                ).first()

                if (
                    score_obj
                    and score_obj.score is not None
                ):
                    score = score_obj.score

                    percentage = round(
                        (score / test.max_score) * 100,
                        2,
                    )

                    if is_secondary:
                        points = secondary_points(
                            percentage
                        )

            subject_scores.append(
                {
                    "subject": subject,
                    "score": score,
                    "max_score": (
                        test.max_score
                        if test
                        else None
                    ),
                    "percentage": percentage,
                    "points": points,
                }
            )

        if is_grade7:
            best6 = calculate_grade7_best6(
                subject_scores
            )

            best6_subjects = best6["subjects"]
            total = best6["total"]
            average = best6["average"]

            secondary_total_points = None

        elif is_secondary:
            entered_subjects = [
                item
                for item in subject_scores
                if item["score"] is not None
            ]

            total = sum(
                item["score"]
                for item in entered_subjects
            )

            average = (
                round(
                    sum(
                        item["percentage"]
                        for item in entered_subjects
                    ) / len(entered_subjects),
                    2,
                )
                if entered_subjects
                else 0
            )

            secondary_best6 = (
                calculate_secondary_best6(
                    subject_scores
                )
            )

            best6_subjects = (
                secondary_best6["subjects"]
            )

            secondary_total_points = (
                secondary_best6["total"]
                if secondary_best6["count"] > 0
                else None
            )

        else:
            entered_subjects = [
                item
                for item in subject_scores
                if item["score"] is not None
            ]

            total = sum(
                item["score"]
                for item in entered_subjects
            )

            average = (
                round(
                    sum(
                        item["percentage"]
                        for item in entered_subjects
                    ) / len(entered_subjects),
                    2,
                )
                if entered_subjects
                else 0
            )

            best6_subjects = []
            secondary_total_points = None

        rows.append(
            {
                "student": student,
                "subject_scores": subject_scores,
                "total": total,
                "average": average,
                "best6_subjects": best6_subjects,
                "secondary_total_points": (
                    secondary_total_points
                ),
            }
        )

    if is_grade7:
        rows = sorted(
            rows,
            key=lambda x: x["total"],
            reverse=True,
        )

    elif is_secondary:
        rows = sorted(
            rows,
            key=lambda x: (
                x["secondary_total_points"]
                if x["secondary_total_points"]
                is not None
                else 9999
            ),
        )

    else:
        rows = sorted(
            rows,
            key=lambda x: x["total"],
            reverse=True,
        )

    current_position = 0
    previous_value = None

    for index, row in enumerate(
        rows,
        start=1,
    ):
        if is_grade7:
            current_value = row["total"]

        elif is_secondary:
            current_value = (
                row["secondary_total_points"]
            )

        else:
            current_value = row["total"]

        if current_value != previous_value:
            current_position = index

        row["position"] = (
            current_position
            if current_value is not None
            else None
        )

        previous_value = current_value

    return render(
        request,
        "teachers/mark_schedule.html",
        {
            "grade": grade,
            "subjects": subjects,
            "rows": rows,
            "test_type": test_type,
            "year": year,
            "term": term,
            "is_grade7": is_grade7,
            "is_secondary": is_secondary,
        },
    )








@login_required
def view_tests(request):
    profile = request.user.userprofile

    if profile.role != "teacher":
        messages.error(request, "Access denied.")
        return redirect("teacher_login")

    grade = profile.assigned_grade

    tests = Test.objects.filter(grade=grade).select_related("subject").order_by("test_type", "subject__name")

    return render(request, "teachers/view_tests.html", {
        "grade": grade,
        "tests": tests
    })


from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib import messages
from .models import TestType
@login_required
def enter_scores_list(request):
    profile = request.user.userprofile

    if profile.role != "teacher":
        messages.error(request, "Access denied.")
        return redirect("teacher_login")

    grade = profile.assigned_grade

    if not grade:
        messages.error(request, "No grade assigned to you.")
        return redirect("teacher_dashboard")

    # -----------------------------
    # AVAILABLE YEARS
    # -----------------------------
    current_year = timezone.now().year

    years = range(current_year, current_year - 5, -1)

    terms = [
        ("Term 1", "Term 1"),
        ("Term 2", "Term 2"),
        ("Term 3", "Term 3"),
    ]

    # -----------------------------
    # YEAR + TERM SELECTION
    # -----------------------------
    if request.method == "POST":

        year = request.POST.get("year")
        term = request.POST.get("term")

        if not year or not term:
            messages.error(
                request,
                "Please select both the academic year and term."
            )

            return redirect("enter_scores_list")

        return render(
            request,
            "teachers/enter_scores_list.html",
            {
                "grade": grade,
                "test_types": TestType.choices,
                "years": years,
                "terms": terms,
                "selected_year": int(year),
                "selected_term": term,
            }
        )

    # -----------------------------
    # FIRST VISIT
    # -----------------------------
    return render(
        request,
        "teachers/enter_scores_list.html",
        {
            "grade": grade,
            "years": years,
            "terms": terms,
            "test_types": TestType.choices,
        }
    )


from datetime import date
from .models import Attendance
from students.models import Student
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib import messages
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Attendance
from students.models import Student

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Attendance
from students.models import Student


from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Attendance
from students.models import Student

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Attendance
from students.models import Student
from django.urls import reverse





@login_required
def teacher_attendance(request):
    profile = request.user.userprofile

    if profile.role != "teacher":
        messages.error(request, "Access denied.")
        return redirect("teacher_login")

    grade = profile.assigned_grade

    if not grade:
        messages.error(request, "No grade assigned to you.")
        return redirect("teacher_dashboard")

    years = range(2026, 2031)

    terms = [
        ("Term 1", "Term 1"),
        ("Term 2", "Term 2"),
        ("Term 3", "Term 3"),
    ]

    weeks = range(1, 14)

    if request.method == "POST":
        year = request.POST.get("year")
        term = request.POST.get("term")
        week = request.POST.get("week")

        if not year or not term or not week:
            messages.error(
                request,
                "Please select the year, term and week."
            )
            return redirect("teacher_attendance")

        try:
            year = int(year)
            week = int(week)
        except (ValueError, TypeError):
            messages.error(
                request,
                "Invalid year or week."
            )
            return redirect("teacher_attendance")

        return redirect(
            f"{reverse('class_register')}?year={year}&term={term}&week={week}"
        )

    return render(
        request,
        "teachers/attendance_select.html",
        {
            "grade": grade,
            "years": years,
            "terms": terms,
            "weeks": weeks,
        }
    )


@login_required
def class_register(request):
    profile = request.user.userprofile

    if profile.role != "teacher":
        messages.error(request, "Access denied.")
        return redirect("teacher_login")

    grade = profile.assigned_grade

    if not grade:
        messages.error(
            request,
            "No grade assigned to you."
        )
        return redirect("teacher_dashboard")

    students = Student.objects.filter(
        grade=grade
    )

    days = [
        ("1", "Monday"),
        ("2", "Tuesday"),
        ("3", "Wednesday"),
        ("4", "Thursday"),
        ("5", "Friday"),
    ]

    weeks = range(1, 14)

    if request.method == "POST":

        year = request.POST.get("year")
        term = request.POST.get("term")
        selected_week = request.POST.get("week")

        if not year or not term or not selected_week:
            messages.error(
                request,
                "Year, term and week are required."
            )
            return redirect("teacher_attendance")

        try:
            year = int(year)
            selected_week = int(selected_week)
        except (ValueError, TypeError):
            messages.error(
                request,
                "Invalid year or week."
            )
            return redirect("teacher_attendance")

        for student in students:

            for day_num, day_name in days:

                field_name = f"attendance_{student.id}_{day_num}"
                value = request.POST.get(field_name)

                if value in ["P", "A"]:

                    Attendance.objects.update_or_create(
                        student=student,
                        year=year,
                        term=term,
                        week=selected_week,
                        day=day_name,
                        defaults={
                            "status": value
                        }
                    )

        messages.success(
            request,
            "Attendance saved successfully."
        )

        return redirect(
            f"{reverse('class_register')}?year={year}&term={term}&week={selected_week}"
        )

    year = request.GET.get("year")
    term = request.GET.get("term")
    selected_week = request.GET.get("week")

    if not year or not term or not selected_week:
        messages.error(
            request,
            "Please select the year, term and week first."
        )
        return redirect("teacher_attendance")

    try:
        year = int(year)
        selected_week = int(selected_week)
    except (ValueError, TypeError):
        messages.error(
            request,
            "Invalid attendance period."
        )
        return redirect("teacher_attendance")

    for student in students:

        student.mon = ""
        student.tue = ""
        student.wed = ""
        student.thu = ""
        student.fri = ""

        current_week_records = Attendance.objects.filter(
            student=student,
            year=year,
            term=term,
            week=selected_week
        )

        for record in current_week_records:

            if record.day == "Monday":
                student.mon = record.status

            elif record.day == "Tuesday":
                student.tue = record.status

            elif record.day == "Wednesday":
                student.wed = record.status

            elif record.day == "Thursday":
                student.thu = record.status

            elif record.day == "Friday":
                student.fri = record.status

        all_records = Attendance.objects.filter(
            student=student,
            year=year,
            term=term,
            week__lte=selected_week
        )

        total_days = all_records.count()

        present_days = all_records.filter(
            status="P"
        ).count()

        student.attendance_percentage = (
            round(
                (present_days / total_days) * 100,
                2
            )
            if total_days > 0
            else 0
        )

    return render(
        request,
        "teachers/class_register.html",
        {
            "students": students,
            "weeks": weeks,
            "selected_week": selected_week,
            "year": year,
            "term": term,
            "days": days,
        }
    )










from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from students.models import Grade
from .models import SchemeOfWork


@login_required
def teacher_schemes(request):
    grades = Grade.objects.filter(
        teacher__user=request.user
    )

    selected_grade = request.GET.get('grade')
    subject = request.GET.get('subject', '').strip()
    term = request.GET.get('term', '')
    year = request.GET.get('year', '')

    schemes = SchemeOfWork.objects.none()
    grade = None
    scheme_status = ''
    review_comment = ''

    if selected_grade and subject and term and year:
        grade = get_object_or_404(
            grades,
            id=selected_grade
        )

        schemes = SchemeOfWork.objects.filter(
            grade=grade,
            subject__iexact=subject,
            term=term,
            year=year
        ).order_by('week')

    saved_weeks = {
        scheme.week for scheme in schemes
    }

    # All 13 weeks share the same submission/review status.
    if schemes.exists():
        first_scheme = schemes.first()
        scheme_status = first_scheme.status
        review_comment = first_scheme.review_comment

    return render(
        request,
        'teachers/teacher_schemes.html',
        {
            'grades': grades,
            'grade': grade,
            'subject': subject,
            'term': term,
            'year': year,
            'saved_weeks': saved_weeks,
            'weeks': range(1, 14),
            'scheme_status': scheme_status,
            'review_comment': review_comment,
        }
    )

@login_required
def teacher_scheme_week(request, grade_id, week):

    grade = get_object_or_404(
        Grade,
        id=grade_id,
        teacher__user=request.user
    )

    if week < 1 or week > 13:
        messages.error(request, "Invalid week selected.")
        return redirect('teacher_schemes')

    subject = request.GET.get('subject', '').strip()
    term = request.GET.get('term', '').strip()
    year = request.GET.get('year', '').strip()

    # Save or update the weekly scheme
    if request.method == 'POST':

        subject = request.POST.get('subject', '').strip()
        term = request.POST.get('term', '').strip()
        year = request.POST.get('year', '').strip()

        if not subject or not term or not year:
            messages.error(
                request,
                "Please provide the subject, term and year."
            )

        else:
            try:
                year = int(year)

            except (ValueError, TypeError):
                messages.error(
                    request,
                    "Please enter a valid year."
                )

            else:

                fields = [
                    'topic_subtopic',
                    'learning_outcomes',
                    'knowledge',
                    'skills',
                    'values',
                    'teaching_methods',
                    'teaching_learning_aids',
                    'references',
                ]

                data = {
                    field: request.POST.get(field, '').strip()
                    for field in fields
                }

                if not all(data.values()):
                    messages.error(
                        request,
                        "Please complete all scheme sections."
                    )

                else:

                    SchemeOfWork.objects.update_or_create(
                        grade=grade,
                        subject=subject,
                        term=term,
                        year=year,
                        week=week,
                        defaults=data
                    )

                    messages.success(
                        request,
                        f"Week {week} scheme saved successfully!"
                    )

                    # Redirect while preserving selections
                    url = reverse(
                        'teacher_scheme_week',
                        kwargs={
                            'grade_id': grade.id,
                            'week': week
                        }
                    )

                    query = urlencode({
                        'subject': subject,
                        'term': term,
                        'year': year
                    })

                    return redirect(f'{url}?{query}')

        # Keep the user on the same week if validation fails
        url = reverse(
            'teacher_scheme_week',
            kwargs={
                'grade_id': grade.id,
                'week': week
            }
        )

        query = urlencode({
            'subject': subject,
            'term': term,
            'year': year
        })

        return redirect(f'{url}?{query}')

    # Retrieve an existing scheme for editing
    scheme = None

    if subject and term and year:
        try:
            year = int(year)

            scheme = SchemeOfWork.objects.filter(
                grade=grade,
                subject__iexact=subject,
                term=term,
                year=year,
                week=week
            ).first()

        except (ValueError, TypeError):
            messages.error(
                request,
                "Invalid year selected."
            )
            year = ''

    # --------------------------------------------------
    # PREPARE ALL 13 WEEKS FOR THE FULL SCHEME PREVIEW
    # --------------------------------------------------

    weekly_schemes = []

    fields = [
        'topic_subtopic',
        'learning_outcomes',
        'knowledge',
        'skills',
        'values',
        'teaching_methods',
        'teaching_learning_aids',
        'references',
    ]

    if subject and term and year:

        saved_schemes = SchemeOfWork.objects.filter(
            grade=grade,
            subject__iexact=subject,
            term=term,
            year=year
        )

        schemes_by_week = {
            item.week: item
            for item in saved_schemes
        }

        # Always prepare 13 rows, including weeks not yet saved
        for week_number in range(1, 14):

            item = schemes_by_week.get(week_number)

            row = {
                'week': week_number,
            }

            for field in fields:
                row[field] = (
                    getattr(item, field, '')
                    if item else ''
                )

            weekly_schemes.append(row)

    # --------------------------------------------------
    # RENDER PAGE
    # --------------------------------------------------

    return render(
        request,
        'teachers/teacher_scheme_week.html',
        {
            'grade': grade,
            'week': week,
            'scheme': scheme,
            'subject': subject,
            'term': term,
            'year': year,
            'weekly_schemes': weekly_schemes,
        }
    )










@login_required
@require_POST
def generate_scheme_content(request, grade_id, week):

    import json
    import urllib.request
    import urllib.error
    import socket
    import logging

    from django.conf import settings
    from django.http import JsonResponse

    logger = logging.getLogger(__name__)

    grade = get_object_or_404(
        Grade,
        id=grade_id,
        teacher__user=request.user
    )

    if week < 1 or week > 13:
        return JsonResponse({
            'success': False,
            'error': 'Invalid week selected.'
        }, status=400)

    try:
        data = json.loads(request.body)
    except Exception as error:
        return JsonResponse({
            'success': False,
            'error': f'Invalid request data: {str(error)}'
        }, status=400)

    subject = str(data.get('subject', '')).strip()
    term = str(data.get('term', '')).strip()
    topic = str(data.get('topic_subtopic', '')).strip()
    references = str(data.get('references', '')).strip()
    guidance = str(data.get('guidance', '')).strip()

    if not subject or not term or not topic or not references:
        return JsonResponse({
            'success': False,
            'error': 'Enter the subject, term, topic and references.'
        }, status=400)

    if (
        len(subject) > 100 or
        len(term) > 30 or
        len(topic) > 4000 or
        len(references) > 3000 or
        len(guidance) > 3000
    ):
        return JsonResponse({
            'success': False,
            'error': 'Some information is too long.'
        }, status=400)

    api_key = getattr(settings, 'GROQ_API_KEY', '')

    if not api_key:
        return JsonResponse({
            'success': False,
            'error': 'Groq API key is missing from settings.py.'
        }, status=500)

    system_prompt = """
You are an experienced Zambian school teacher and curriculum
planning specialist.

Generate professional weekly schemes of work suitable for
Zambian schools.

Generate exactly these six sections:

1. Learning Outcomes
2. Knowledge
3. Skills
4. Values
5. Teaching Methods
6. Teaching/Learning Aids

INSTRUCTIONS:

- Use the specified grade and subject.
- Make learning outcomes measurable and achievable.
- Make knowledge directly relevant to the topic.
- Include practical skills learners should develop.
- Include appropriate educational values.
- Give realistic teaching methods with learner participation.
- Suggest teaching aids realistically available in schools.
- Use numbered points or bullet points.
- Avoid unnecessary repetition.
- Follow the teacher's additional instructions.
- Keep the language professional and clear.
- Do not invent syllabus page numbers or unsupported curriculum claims.
- Do not generate or change references.
- Return valid JSON only.

Use this exact structure:

{
    "learning_outcomes": "1. ...\\n2. ...",
    "knowledge": "1. ...\\n2. ...",
    "skills": "1. ...\\n2. ...",
    "values": "1. ...\\n2. ...",
    "teaching_methods": "1. ...\\n2. ...",
    "teaching_learning_aids": "1. ...\\n2. ..."
}
"""

    user_prompt = f"""
Prepare a weekly scheme of work using these details:

GRADE: {grade.name}
SUBJECT: {subject}
TERM: {term}
WEEK: {week}

TOPIC / SUB-TOPIC:
{topic}

TEACHER'S REFERENCES:
{references}

ADDITIONAL GUIDANCE:
{guidance if guidance else 'No additional guidance supplied.'}

Generate all six sections.
"""

    payload = {
        'model': 'openai/gpt-oss-20b',
        'messages': [
            {
                'role': 'system',
                'content': system_prompt
            },
            {
                'role': 'user',
                'content': user_prompt
            }
        ],
        'response_format': {
            'type': 'json_object'
        },
        'temperature': 0.7,
        'max_completion_tokens': 3000
    }

    api_request = urllib.request.Request(
        'https://api.groq.com/openai/v1/chat/completions',
        data=json.dumps(payload).encode('utf-8'),
        headers={
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json',
            'User-Agent': 'SishemoEducationTrust/1.0 (Django Scheme Generator)'
        },
        method='POST'
    )

    try:

        logger.info("Sending scheme generation request to Groq.")

        with urllib.request.urlopen(
            api_request,
            timeout=60
        ) as response:

            raw_response = response.read().decode('utf-8')

            result = json.loads(raw_response)

        content = result['choices'][0]['message']['content']

        generated = json.loads(content)

        required_fields = [
            'learning_outcomes',
            'knowledge',
            'skills',
            'values',
            'teaching_methods',
            'teaching_learning_aids'
        ]

        clean_generated = {}

        for field in required_fields:

            value = generated.get(field)

            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f'Invalid or empty generated section: {field}'
                )

            clean_generated[field] = value.strip()

        logger.info("Groq scheme generation successful.")

        return JsonResponse({
            'success': True,
            'generated': clean_generated
        })

    except urllib.error.HTTPError as error:

        error_body = error.read().decode(
            'utf-8',
            errors='replace'
        )

        logger.error(
            "GROQ HTTP ERROR %s: %s",
            error.code,
            error_body
        )

        return JsonResponse({
            'success': False,
            'error': (
                f'Groq HTTP Error {error.code}: {error_body}'
            )
        }, status=502)

    except urllib.error.URLError as error:

        logger.exception("GROQ CONNECTION ERROR")

        return JsonResponse({
            'success': False,
            'error': f'Could not connect to Groq: {str(error.reason)}'
        }, status=503)

    except socket.timeout:

        logger.exception("GROQ REQUEST TIMEOUT")

        return JsonResponse({
            'success': False,
            'error': 'Groq request timed out after 60 seconds.'
        }, status=504)

    except (KeyError, IndexError, TypeError, ValueError) as error:

        logger.exception("GROQ RESPONSE PROCESSING ERROR")

        return JsonResponse({
            'success': False,
            'error': f'Groq response processing error: {str(error)}'
        }, status=502)

    except Exception as error:

        logger.exception("UNEXPECTED SCHEME GENERATION ERROR")

        return JsonResponse({
            'success': False,
            'error': f'Unexpected error: {str(error)}'
        }, status=500)





@login_required
@require_POST
def submit_scheme_of_work(request, grade_id):

    # Confirm that this grade belongs to the logged-in teacher
    grade = get_object_or_404(
        Grade,
        id=grade_id,
        teacher__user=request.user
    )

    subject = request.POST.get('subject', '').strip()
    term = request.POST.get('term', '').strip()
    year = request.POST.get('year', '').strip()

    # Validate the selected scheme
    if not subject or not term or not year:
        messages.error(
            request,
            "Please select a subject, term and year."
        )
        return redirect('teacher_schemes')

    try:
        year = int(year)
    except (ValueError, TypeError):
        messages.error(
            request,
            "Invalid academic year."
        )
        return redirect('teacher_schemes')

    # Retrieve all 13 weekly records for this scheme
    schemes = SchemeOfWork.objects.filter(
        grade=grade,
        subject__iexact=subject,
        term=term,
        year=year
    )

    # Check that all 13 weeks have been saved
    saved_weeks = set(
        schemes.values_list('week', flat=True)
    )

    required_weeks = set(range(1, 14))

    missing_weeks = sorted(required_weeks - saved_weeks)

    if missing_weeks:
        messages.error(
            request,
            "You cannot submit this scheme yet. "
            "Please complete and save all 13 weeks. "
            f"Missing weeks: {', '.join(map(str, missing_weeks))}."
        )
        return redirect(
            f"{reverse('teacher_schemes')}?"
            f"grade={grade.id}&subject={subject}&term={term}&year={year}"
        )

    # Check that all sections are completed
    required_fields = [
        'topic_subtopic',
        'learning_outcomes',
        'knowledge',
        'skills',
        'values',
        'teaching_methods',
        'teaching_learning_aids',
        'references',
    ]

    incomplete_weeks = []

    for scheme in schemes:

        for field in required_fields:

            if not getattr(scheme, field, '').strip():
                incomplete_weeks.append(scheme.week)
                break

    if incomplete_weeks:
        incomplete_weeks = sorted(set(incomplete_weeks))

        messages.error(
            request,
            "Some weeks have incomplete sections. "
            f"Please check weeks: {', '.join(map(str, incomplete_weeks))}."
        )

        return redirect(
            f"{reverse('teacher_schemes')}?"
            f"grade={grade.id}&subject={subject}&term={term}&year={year}"
        )

    # Prevent resubmitting an already submitted or approved scheme
    if schemes.filter(status__in=['submitted', 'approved']).exists():

        messages.warning(
            request,
            "This scheme has already been submitted or approved."
        )

        return redirect(
            f"{reverse('teacher_schemes')}?"
            f"grade={grade.id}&subject={subject}&term={term}&year={year}"
        )

    # Submit all 13 weeks together
    with transaction.atomic():

        schemes.update(
            status='submitted',
            submitted_at=timezone.now()
        )

    messages.success(
        request,
        f"{grade} {subject} scheme for {term} {year} "
        "has been submitted successfully for headteacher review."
    )

    return redirect(
        f"{reverse('teacher_schemes')}?"
        f"grade={grade.id}&subject={subject}&term={term}&year={year}"
    )