from django.shortcuts import render
from django.http import HttpResponseRedirect
from .models import Course, Enrollment,Question,Submission,Choice,Instructor,Learner,Lesson
from django.contrib.auth.models import User
from django.contrib import messages
from django.shortcuts import get_object_or_404, render, redirect
from django.urls import reverse
from django.views import generic
from django.contrib.auth import login, logout, authenticate
import logging
logger = logging.getLogger(__name__)

def registration_request(request):
    context = {}
    if request.method == 'GET':
        return render(request, 'onlinecourse/user_registration_bootstrap.html', context)
    elif request.method == 'POST':
        username = request.POST['username']
        password = request.POST['psw']
        first_name = request.POST['firstname']
        last_name = request.POST['lastname']
        learner_or_instructor = request.POST['radioChoice']
        user_exist = False
        try:
            User.objects.get(username=username)
            user_exist = True
        except:
            logger.error("New user")
        if not user_exist and learner_or_instructor == "learner":
            user = User.objects.create_user(username=username, first_name=first_name, last_name=last_name,
                                            password=password)
            Learner.objects.create(user=user)
            login(request, user)
            return redirect("onlinecourse:index")
        elif not user_exist and learner_or_instructor == "instructor":
            user = User.objects.create_user(username=username, first_name=first_name, last_name=last_name,password=password)
            try:
                if request.POST['checkChoice'] == 'full_time':
                    full_time = True
            except:
                full_time = False
            Instructor.objects.create(user=user, full_time=full_time)
            login(request, user)
            return redirect("onlinecourse:index")
        else:
            context['message'] = "This username is taken."
            return render(request, 'onlinecourse/user_registration_bootstrap.html', context)


def login_request(request):
    if request.method == "POST":
        username = request.POST['username']
        password = request.POST['psw']
        user = authenticate(username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('onlinecourse:index')
        else:
            messages.error(request, "Invalid username or password.")
            return redirect('onlinecourse:index')
            
def logout_request(request):
    logout(request)
    return redirect('onlinecourse:index')


def check_if_enrolled(user, course):
    is_enrolled = False
    if user.id is not None and Learner.objects.filter(user=user).exists():
        # Check if user enrolled
        num_results = Enrollment.objects.filter(learner=user.learner, course=course).count()
        if num_results > 0:
            is_enrolled = True
    return is_enrolled


class CourseListView(generic.ListView):
    template_name = 'onlinecourse/course_list_bootstrap.html'
    context_object_name = 'course_list'

    def get_queryset(self):
        user = self.request.user
        courses = Course.objects.order_by('-total_enrollment')
        for course in courses:
            if user.is_authenticated and Learner.objects.filter(user=user).exists():
                course.is_enrolled = check_if_enrolled(user, course)
        return courses


class CourseDetailView(generic.DetailView):
    model = Course
    template_name = 'onlinecourse/course_detail_bootstrap.html'

def stats(request):
    if request.method=='GET':
        context={}
        context['total_students']=Learner.objects.count()
        context['total_courses']=Course.objects.count()
        return render(request, 'onlinecourse/stats.html', context)

def addCourse(request):
    if request.method == 'POST':
        name = request.POST['name']
        image = request.FILES['image']
        description = request.POST['desc']
        date=request.POST['pubDate']
        course = Course.objects.create(name=name, image=image, description=description, pub_date=date)
        course.instructors.add(request.user.instructor)
        lesson_count=int(request.POST.get('lessonCount', 0))
        question_count=int(request.POST.get('questionCount', 0))
        for i in range(1, lesson_count+1):
            title=request.POST[f'title{i}']
            content=request.POST[f'content{i}']
            Lesson.objects.create(title=title, order=i, course=course, content=content)

        for i in range(1, question_count+1):
            question_text=request.POST[f'question{i}']
            grade=100//question_count
            question=Question.objects.create(question_text=question_text, course=course, grade=grade)
            for j in range(1, 4):
                content=request.POST.get(f'answer{j}question{i}',None)
                is_correct=request.POST.get(f'correct{j}question{i}', False)
                if content:
                    Choice.objects.create(content=content, is_correct=is_correct, question=question)

        return redirect('onlinecourse:index')

def joinInstructor(request, course_id):
    if request.method == 'POST':
        course = get_object_or_404(Course, pk=course_id)
        instructor = request.user.instructor
        course.instructors.add(instructor)
        return redirect('onlinecourse:index')   
def addLesson(request,course_id):
    if request.method == 'POST':
        lesson_count=int(request.POST['lessonCount'])
        course = get_object_or_404(Course, pk=course_id)
        for i in range(1, lesson_count+1):
            title=request.POST[f'title{i}']
            content=request.POST[f'content{i}']
            Lesson.objects.create(title=title, order=i, course=course, content=content)
        return HttpResponseRedirect(reverse(viewname='onlinecourse:enroll', args=(course.id,)))
def addExam(request,course_id):
    if request.method == 'POST':
        course = get_object_or_404(Course, pk=course_id)
        question_count=int(request.POST['questionCount'])
        for i in range(1, question_count+1):
            question_text=request.POST[f'question{i}']
            grade=100//question_count
            question=Question.objects.create(question_text=question_text, course=course, grade=grade)
            for j in range(1, 4):
                content=request.POST.get(f'answer{j}question{i}',None)
                is_correct=request.POST.get(f'correct{j}question{i}', False)
                if content:
                    Choice.objects.create(content=content, is_correct=is_correct, question=question)
        return HttpResponseRedirect(reverse(viewname='onlinecourse:enroll', args=(course.id,)))



def enroll(request, course_id):
    course = get_object_or_404(Course, pk=course_id)
    user = request.user

    is_enrolled = check_if_enrolled(user, course)
    if not is_enrolled and user.is_authenticated and Learner.objects.filter(user=user).exists():
        # Create an enrollment
        Enrollment.objects.create(learner=user.learner, course=course)
        course.total_enrollment += 1
        course.save()

    return HttpResponseRedirect(reverse(viewname='onlinecourse:course_details', args=(course.id,)))

def submit(request, course_id):
    course=get_object_or_404(Course,pk=course_id)
    user=request.user
    enrollment=Enrollment.objects.get(course=course,learner=user.learner)
    submission=Submission.objects.create(enrollment=enrollment)
    choices=extract_answers(request)
    submission.choices.set(choices)
    submission_id=submission.id
    max_score=enrollment.max_score
    return HttpResponseRedirect(reverse(viewname='onlinecourse:exam_result', args=(course_id, submission_id,max_score,)))

def extract_answers(request):
   submitted_anwsers = []
   for key in request.POST:
       if key.startswith('choice'):
           value = request.POST[key]
           choice_id = int(value)
           submitted_anwsers.append(choice_id)
   return submitted_anwsers

def show_exam_result(request, course_id, submission_id,max_score):
    context={}
    course=get_object_or_404(Course,pk=course_id)
    submission=get_object_or_404(Submission,pk=submission_id)
    choices=submission.choices.all()
    total_score=0
    questions=course.question_set.all()

    for question in questions:
        correct_choices = question.choice_set.filter(is_correct=True)
        selected_choices = choices.filter(question=question)
        if (set(correct_choices)==set(selected_choices)):
            total_score += question.grade
    submission.total_score=total_score
    submission.save()
    if total_score>max_score:
        enrollment=Enrollment.objects.get(course=course,learner=request.user.learner)
        enrollment.max_score=total_score
        enrollment.save()
    context['course'] = course
    context['grade'] = total_score
    context['choices'] = choices
    return render(request, 'onlinecourse/exam_result_bootstrap.html', context)
