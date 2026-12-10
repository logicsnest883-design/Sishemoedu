
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Prefetch
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.core.exceptions import PermissionDenied

from students.models import Student, Grade
from teachers.models import Test, StudentScore
from .models import ReportCard, ReportComment, ReportCommentSuggestion, HeadteacherSignature, ReportCardStamp
from django.views.decorators.http import require_POST



TEST_ORDER = [
    "1st Fortnight Test",
    "1st Monthly Test",
    "Mid-Term Test",
    "2nd Fortnight Test",
    "2nd Monthly Test",
    "End of Term Test",
]


def is_school_admin(user):
    return user.is_authenticated and user.is_staff


def get_report_data(report):
    student = report.student

    tests = (
        Test.objects
        .filter(
            grade=student.grade,
            term=report.term,
            year=report.year
        )
        .select_related("subject")
        .prefetch_related(
            Prefetch(
                "scores",
                queryset=StudentScore.objects.filter(student=student),
                to_attr="student_scores"
            )
        )
    )

    tests_by_type = {test_type: [] for test_type in TEST_ORDER}

    period_totals = {
        test_type: {"total_score": 0, "total_max": 0}
        for test_type in TEST_ORDER
    }

    total_score = 0
    total_max = 0

    for test in tests:
        scores = test.student_scores
        score = scores[0] if scores else None

        if score and score.score is not None:
            obtained = score.score
            maximum = test.max_score
            percentage = round((obtained / maximum) * 100, 2) if maximum else 0

            period_totals[test.test_type]["total_score"] += obtained
            period_totals[test.test_type]["total_max"] += maximum

            total_score += obtained
            total_max += maximum
        else:
            obtained = None
            maximum = test.max_score
            percentage = None

        tests_by_type[test.test_type].append({
            "subject": test.subject.name,
            "score": obtained,
            "max_score": maximum,
            "percentage": percentage,
            "test": test,
        })

    periods = []

    for test_type in TEST_ORDER:
        subjects = tests_by_type[test_type]

        subjects.sort(key=lambda item: item["subject"].lower())

        period_score = period_totals[test_type]["total_score"]
        period_max = period_totals[test_type]["total_max"]

        period_average = (
            round((period_score / period_max) * 100, 2)
            if period_max else 0
        )

        periods.append({
            "name": test_type,
            "subjects": subjects,
            "total_score": period_score,
            "total_max": period_max,
            "average": period_average,
        })

    average = (
        round((total_score / total_max) * 100, 2)
        if total_max else 0
    )

    return {
        "periods": periods,
        "tests_by_type": tests_by_type,
        "test_order": TEST_ORDER,
        "total_score": total_score,
        "total_max": total_max,
        "average": average,
    }


@login_required
def parent_report_card(request, student_id, term, year):
    profile = request.user.userprofile

    if profile.role != "parent":
        raise PermissionDenied

    parent = profile.parent_profile

    child = get_object_or_404(
        Student.objects.select_related("profile", "profile__user"),
        id=student_id,
        parent=parent
    )

    if child.school_balance > 920:
        from parents.models import ParentAccess

        access = ParentAccess.objects.filter(
            parent=parent,
            results_access=True
        ).exists()

        if not access:
            return redirect("parent_dashboard")

    report = get_object_or_404(
        ReportCard,
        student=child,
        term=term,
        year=year,
        status="published"
    )
    headteacher_signature = HeadteacherSignature.objects.first()

    comments, created = ReportComment.objects.get_or_create(report=report)
    report_card_stamp = ReportCardStamp.objects.first()

    context = {
        "report": report,
        "child": child,
        "student": child,
        "student_full_name": child.profile.user.get_full_name(),
        "comments": comments,
        "headteacher_signature": headteacher_signature,
        "report_card_stamp": report_card_stamp,
        **get_report_data(report),
    }

    return render(
        request,
        "report_cards/parent_report_card.html",
        context
    )


@login_required
def teacher_report_card(request, student_id, term, year):
    profile = request.user.userprofile

    if profile.role != "teacher":
        raise PermissionDenied

    student = get_object_or_404(
        Student.objects.select_related("profile", "profile__user"),
        id=student_id,
        grade__teacher=profile
    )

    report, created = ReportCard.objects.get_or_create(
        student=student,
        term=term,
        year=year
    )

    comments, created = ReportComment.objects.get_or_create(report=report)

    suggestions = ReportCommentSuggestion.objects.filter(
        role="teacher",
        is_active=True
    )
    headteacher_signature = HeadteacherSignature.objects.first()
    report_card_stamp = ReportCardStamp.objects.first()

    context = {
        "report": report,
        "student": student,
        "student_full_name": student.profile.user.get_full_name(),
        "comments": comments,
        "suggestions": suggestions,
        "headteacher_signature": headteacher_signature,
        "report_card_stamp": report_card_stamp,
        **get_report_data(report),
    }

    return render(
        request,
        "report_cards/teacher_report_card.html",
        context
    )


@login_required
@user_passes_test(is_school_admin, login_url="/admin/login/")
def headteacher_report_card(request, student_id, term, year):
    student = get_object_or_404(
        Student.objects.select_related("profile", "profile__user"),
        id=student_id
    )

    report = get_object_or_404(
        ReportCard,
        student=student,
        term=term,
        year=year
    )

    comments, created = ReportComment.objects.get_or_create(report=report)

    suggestions = ReportCommentSuggestion.objects.filter(
        role="headteacher",
        is_active=True
    )
    headteacher_signature = HeadteacherSignature.objects.first()
    report_card_stamp = ReportCardStamp.objects.first()

    context = {
        "student": student,
        "student_full_name": student.profile.user.get_full_name(),
        "report": report,
        "comments": comments,
        "suggestions": suggestions,
        "headteacher_signature": headteacher_signature,
        "report_card_stamp": report_card_stamp,
        **get_report_data(report),
    }

    return render(
        request,
        "report_cards/headteacher_report_card.html",
        context
    )


@login_required
def download_report_card(request, student_id, term, year):

    profile = request.user.userprofile

    # ---------------------------------
    # PARENT ACCESS
    # ---------------------------------
    if profile.role == "parent":

        parent = profile.parent_profile

        student = get_object_or_404(
            Student.objects.select_related(
                "profile",
                "profile__user"
            ),
            id=student_id,
            parent=parent
        )

        if student.school_balance > 920:
            from parents.models import ParentAccess

            access = ParentAccess.objects.filter(
                parent=parent,
                results_access=True
            ).exists()

            if not access:
                return redirect("parent_dashboard")

        report = get_object_or_404(
            ReportCard,
            student=student,
            term=term,
            year=year,
            status="published"
        )

    # ---------------------------------
    # TEACHER ACCESS
    # ---------------------------------
    elif profile.role == "teacher":

        student = get_object_or_404(
            Student.objects.select_related(
                "profile",
                "profile__user"
            ),
            id=student_id,
            grade__teacher=profile
        )

        report, created = ReportCard.objects.get_or_create(
            student=student,
            term=term,
            year=year
        )

    # ---------------------------------
    # HEADTEACHER / ADMIN ACCESS
    # ---------------------------------
    elif is_school_admin(request.user):

        student = get_object_or_404(
            Student.objects.select_related(
                "profile",
                "profile__user"
            ),
            id=student_id
        )

        report = get_object_or_404(
            ReportCard,
            student=student,
            term=term,
            year=year
        )

    else:
        raise PermissionDenied

    # ---------------------------------
    # SHARED REPORT INFORMATION
    # ---------------------------------
    comments, created = ReportComment.objects.get_or_create(
        report=report
    )

    headteacher_signature = HeadteacherSignature.objects.first()
    report_card_stamp = ReportCardStamp.objects.first()

    context = {
        "report": report,
        "student": student,
        "child": student,
        "student_full_name": student.profile.user.get_full_name(),
        "comments": comments,
        "headteacher_signature": headteacher_signature,
        "report_card_stamp": report_card_stamp,
        **get_report_data(report),
    }

    return render(
        request,
        "report_cards/report_card_pdf.html",
        context
    )








@login_required
@require_POST
def save_teacher_comment(request, report_id):
    profile = request.user.userprofile

    if profile.role != "teacher":
        raise PermissionDenied

    report = get_object_or_404(
        ReportCard,
        id=report_id,
        student__grade__teacher=profile
    )

    if report.status not in ["draft", "returned"]:
        messages.error(request, "This report has already been submitted.")
        return redirect(
            "report_cards:teacher_report_card",
            student_id=report.student_id,
            term=report.term,
            year=report.year
        )

    suggestion_id = request.POST.get("suggestion")
    comment_text = request.POST.get("teacher_comment", "").strip()
    suggestion = None

    if suggestion_id:
        suggestion = get_object_or_404(
            ReportCommentSuggestion,
            id=suggestion_id,
            role="teacher",
            is_active=True
        )

        if not comment_text:
            comment_text = suggestion.comment

    if not comment_text:
        messages.error(request, "Please enter or select a teacher's comment.")
        return redirect(
            "report_cards:teacher_report_card",
            student_id=report.student_id,
            term=report.term,
            year=report.year
        )

    comments, created = ReportComment.objects.get_or_create(report=report)
    comments.teacher_suggestion = suggestion
    comments.teacher_comment = comment_text
    comments.save()

    messages.success(request, "Teacher's comment saved successfully.")

    return redirect(
        "report_cards:teacher_report_card",
        student_id=report.student_id,
        term=report.term,
        year=report.year
    )



@login_required
@require_POST
def submit_teacher_report(request, report_id):
    profile = request.user.userprofile

    if profile.role != "teacher":
        raise PermissionDenied

    report = get_object_or_404(
        ReportCard,
        id=report_id,
        student__grade__teacher=profile
    )

    comments = get_object_or_404(ReportComment, report=report)

    if report.status not in ["draft", "returned"]:
        messages.error(request, "This report has already been submitted.")

    elif not comments.teacher_comment.strip():
        messages.error(request, "Save the teacher's comment before submitting.")

    else:
        comments.teacher_submitted_at = timezone.now()

        # Clear the previous return reason when the teacher resubmits.
        comments.headteacher_return_reason = ""

        comments.save()

        report.status = "submitted"
        report.save(update_fields=["status", "updated_at"])

        messages.success(
            request,
            "Report resubmitted successfully to the headteacher."
        )

    return redirect(
        "report_cards:teacher_report_card",
        student_id=report.student_id,
        term=report.term,
        year=report.year
    )


@login_required
@user_passes_test(is_school_admin, login_url="/admin/login/")
@require_POST
def save_headteacher_comment(request, report_id):
    report = get_object_or_404(ReportCard, id=report_id)

    if report.status != "submitted":
        messages.error(request, "This report is not awaiting headteacher review.")
        return redirect(
            "report_cards:headteacher_report_card",
            student_id=report.student_id,
            term=report.term,
            year=report.year
        )

    suggestion_id = request.POST.get("suggestion")
    comment_text = request.POST.get("headteacher_comment", "").strip()
    suggestion = None

    if suggestion_id:
        suggestion = get_object_or_404(
            ReportCommentSuggestion,
            id=suggestion_id,
            role="headteacher",
            is_active=True
        )

        if not comment_text:
            comment_text = suggestion.comment

    if not comment_text:
        messages.error(request, "Please enter or select a headteacher's comment.")
        return redirect(
            "report_cards:headteacher_report_card",
            student_id=report.student_id,
            term=report.term,
            year=report.year
        )

    comments, created = ReportComment.objects.get_or_create(report=report)
    comments.headteacher_suggestion = suggestion
    comments.headteacher_comment = comment_text
    comments.headteacher_submitted_at = timezone.now()
    comments.save()

    messages.success(request, "Headteacher's comment saved successfully.")

    return redirect(
        "report_cards:headteacher_report_card",
        student_id=report.student_id,
        term=report.term,
        year=report.year
    )


@login_required
@user_passes_test(is_school_admin, login_url="/admin/login/")
@require_POST
def publish_report(request, report_id):
    report = get_object_or_404(ReportCard, id=report_id)

    if report.status != "submitted":
        messages.error(request, "This report cannot be published.")
    else:
        comments = get_object_or_404(ReportComment, report=report)

        if not comments.teacher_comment.strip():
            messages.error(request, "The teacher's comment is required.")

        elif not comments.headteacher_comment.strip():
            messages.error(request, "Save the headteacher's comment before publishing.")

        else:
            report.status = "published"
            report.save(update_fields=["status", "updated_at"])

            messages.success(
                request,
                "Report card published successfully. The parent can now view it."
            )

    return redirect(
        "report_cards:headteacher_report_card",
        student_id=report.student_id,
        term=report.term,
        year=report.year
    )


@login_required
@require_POST
def save_parent_comment(request, report_id):
    profile = request.user.userprofile

    if profile.role != "parent":
        raise PermissionDenied

    parent = profile.parent_profile

    report = get_object_or_404(
        ReportCard,
        id=report_id,
        student__parent=parent,
        status="published"
    )

    comment_text = request.POST.get("parent_comment", "").strip()

    comments, created = ReportComment.objects.get_or_create(report=report)
    comments.parent_comment = comment_text
    comments.parent_submitted_at = timezone.now()
    comments.save()

    messages.success(request, "Your comment has been saved.")

    return redirect(
        "report_cards:parent_report_card",
        student_id=report.student_id,
        term=report.term,
        year=report.year
    )
@login_required
def teacher_report_cards_list(request):
    profile = request.user.userprofile

    if profile.role != "teacher":
        raise PermissionDenied

    grade = getattr(profile, "assigned_grade", None)

    if not grade:
        messages.error(request, "You do not have a grade assigned to you.")
        return redirect("teacher_dashboard")

    terms = ReportCard.TERM_CHOICES

    term = request.GET.get("term", "Term 1")
    if term not in dict(terms):
        term = "Term 1"

    try:
        year = int(request.GET.get("year", timezone.now().year))
        if year < 2000 or year > 2100:
            raise ValueError
    except (ValueError, TypeError):
        year = timezone.now().year

    students = Student.objects.filter(
        grade=grade
    ).select_related(
        "profile",
        "profile__user"
    ).order_by(
        "profile__user__first_name",
        "profile__user__last_name"
    )

    reports = ReportCard.objects.filter(
        student__grade=grade,
        term=term,
        year=year
    ).select_related("student")

    report_lookup = {
        report.student_id: report
        for report in reports
    }

    comments_lookup = {
        comment.report.student_id: comment
        for comment in ReportComment.objects.filter(
            report__student__grade=grade,
            report__term=term,
            report__year=year
        ).select_related("report")
    }

    learner_rows = []

    for student in students:
        learner_rows.append({
            "student": student,
            "report": report_lookup.get(student.id),
            "comments": comments_lookup.get(student.id),
        })

    return render(
        request,
        "report_cards/teacher_report_cards_list.html",
        {
            "grade": grade,
            "learner_rows": learner_rows,
            "term": term,
            "year": year,
            "terms": terms,
        }
    )

@login_required
@user_passes_test(is_school_admin)
def headteacher_report_grades(request):

    terms = ReportCard.TERM_CHOICES

    term = request.GET.get("term", "Term 1")
    if term not in dict(terms):
        term = "Term 1"

    try:
        year = int(request.GET.get("year", timezone.now().year))
        if year < 2000 or year > 2100:
            raise ValueError
    except (ValueError, TypeError):
        year = timezone.now().year

    grades = Grade.objects.all().order_by("name")

    grade_rows = []

    for grade in grades:

        student_count = Student.objects.filter(grade=grade).count()

        report_count = ReportCard.objects.filter(
            student__grade=grade,
            term=term,
            year=year
        ).count()

        submitted_count = ReportCard.objects.filter(
            student__grade=grade,
            term=term,
            year=year,
            status="submitted"
        ).count()

        published_count = ReportCard.objects.filter(
            student__grade=grade,
            term=term,
            year=year,
            status="published"
        ).count()

        grade_rows.append({
            "grade": grade,
            "student_count": student_count,
            "report_count": report_count,
            "submitted_count": submitted_count,
            "published_count": published_count,
        })

    return render(
        request,
        "report_cards/headteacher_report_grades.html",
        {
            "grade_rows": grade_rows,
            "terms": terms,
            "selected_term": term,
            "selected_year": year,
        }
    )


@login_required
@user_passes_test(is_school_admin)
def headteacher_grade_learners(request, grade_id):

    grade = get_object_or_404(Grade, id=grade_id)

    terms = ReportCard.TERM_CHOICES

    term = request.GET.get("term", "Term 1")
    if term not in dict(terms):
        term = "Term 1"

    try:
        year = int(request.GET.get("year", timezone.now().year))
        if year < 2000 or year > 2100:
            raise ValueError
    except (ValueError, TypeError):
        year = timezone.now().year

    students = Student.objects.filter(
        grade=grade
    ).select_related(
        "profile",
        "profile__user"
    ).order_by(
        "profile__user__first_name",
        "profile__user__last_name"
    )

    reports = ReportCard.objects.filter(
        student__grade=grade,
        term=term,
        year=year
    ).select_related("student")

    report_lookup = {
        report.student_id: report
        for report in reports
    }

    learner_rows = []

    for student in students:

        learner_rows.append({
            "student": student,
            "report": report_lookup.get(student.id),
        })

    return render(
        request,
        "report_cards/headteacher_grade_learners.html",
        {
            "grade": grade,
            "learner_rows": learner_rows,
            "terms": terms,
            "selected_term": term,
            "selected_year": year,
        }
    )



@login_required
@user_passes_test(is_school_admin)
@require_POST
def return_report_to_teacher(request, report_id):
    report = get_object_or_404(
        ReportCard.objects.select_related("student", "student__grade"),
        id=report_id
    )

    if report.status != "submitted":
        return redirect(
            "report_cards:headteacher_report_card",
            student_id=report.student_id,
            term=report.term,
            year=report.year
        )

    reason = request.POST.get("return_reason", "").strip()

    if not reason:
        return redirect(
            "report_cards:headteacher_report_card",
            student_id=report.student_id,
            term=report.term,
            year=report.year
        )

    comments, created = ReportComment.objects.get_or_create(report=report)

    comments.headteacher_return_reason = reason
    comments.headteacher_comment = ""
    comments.headteacher_suggestion = None
    comments.headteacher_submitted_at = None
    comments.save()

    report.status = "returned"
    report.save(update_fields=["status", "updated_at"])

    return redirect(
        "report_cards:headteacher_report_card",
        student_id=report.student_id,
        term=report.term,
        year=report.year
    )
