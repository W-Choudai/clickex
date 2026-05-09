from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from .models import Task
from .forms import TaskForm
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from datetime import date
from django.db.models import Q

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = UserCreationForm()
    return render(request, 'registration/register.html', {'form': form})

@login_required
def home(request):
    from datetime import date, timedelta
    today = date.today()
    soon = today + timedelta(days=3)

    my_open_tasks = Task.objects.filter(assigned_to=request.user, status='open').count()
    my_pending_tasks = Task.objects.filter(assigned_to=request.user, status='pending').count()
    my_done_tasks = Task.objects.filter(assigned_to=request.user, status='done').count()

    deadline_alerts = Task.objects.filter(
        assigned_to=request.user,
        deadline__isnull=False,
        deadline__lte=soon,
    ).exclude(status='done').order_by('deadline')

    return render(request, 'tasks/home.html', {
        'my_open_tasks': my_open_tasks,
        'my_pending_tasks': my_pending_tasks,
        'my_done_tasks': my_done_tasks,
        'deadline_alerts': deadline_alerts,
    })

@login_required
def task_list(request):
    status = request.GET.get('status', '')
    priority = request.GET.get('priority', '')
    sort = request.GET.get('sort', '-created_at')

    if request.user.is_staff:
        tasks = Task.objects.filter(parent_task=None)
    else:
        tasks = Task.objects.filter(parent_task=None).filter(
            Q(assigned_to=request.user) | Q(followers=request.user)
        ).distinct()

    if status:
        tasks = tasks.filter(status=status)
    if priority:
        tasks = tasks.filter(priority=priority)

    tasks = tasks.order_by(sort)

    return render(request, 'tasks/task_list.html', {
        'tasks': tasks,
        'status': status,
        'priority': priority,
        'sort': sort,
    })

@login_required
def task_detail(request, pk):
    task = get_object_or_404(Task, pk=pk)

    root = task
    depth = 1
    while root.parent_task is not None:
        root = root.parent_task
        depth += 1

    return render(request, 'tasks/task_detail.html', {
        'task': task,
        'root': root,
        'depth': depth,
    })

@login_required
def task_create(request):
    parent = None
    parent_id = request.GET.get('parent') or request.POST.get('parent_task')

    if parent_id:
        parent = get_object_or_404(Task, pk=parent_id)

    if request.method == 'POST':
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.created_by = request.user
            task.save()
            form.save_m2m()
            task.followers.add(request.user)  # then force-adds creator on top
            return redirect('task_detail', pk=task.pk)
    else:
        initial = {}
        if parent:
            initial['parent_task'] = parent.pk
        initial['assigned_to'] = request.user
        initial['deadline'] = date.today()
        form = TaskForm(initial=initial)

    return render(request, 'tasks/task_create.html', {
        'form': form,
        'parent': parent,
    })

@login_required
def add_comment(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if request.method == 'POST':
        body = request.POST.get('body', '').strip()
        if body:
            from .models import Comment
            Comment.objects.create(task=task, author=request.user, body=body)
    return redirect('task_detail', pk=pk)

@login_required
def update_status(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in dict(Task.STATUS_CHOICES):
            task.status = new_status
            task.save()
    return redirect('task_detail', pk=pk)

@login_required
def add_attachment(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if request.method == 'POST' and request.FILES.get('file'):
        from .models import Attachment
        Attachment.objects.create(
            task=task,
            uploaded_by=request.user,
            file=request.FILES['file']
        )
    return redirect('task_detail', pk=pk)

@login_required
def kanban(request):
    statuses = ['open', 'in_progress', 'pending', 'done']
    board = {s: Task.objects.filter(status=s, parent_task=None) for s in statuses}
    return render(request, 'tasks/kanban.html', {'board': board})

@login_required
def task_edit(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task)
        if form.is_valid():
            form.save()
            return redirect('task_detail', pk=task.pk)
    else:
        form = TaskForm(instance=task)
    return render(request, 'tasks/task_edit.html', {
        'form': form,
        'task': task,
    })

@login_required
def task_delete(request, pk):
    task = get_object_or_404(Task, pk=pk)
    parent_pk = task.parent_task.pk if task.parent_task else None
    if request.method == 'POST':
        task.delete()
        if parent_pk:
            return redirect('task_detail', pk=parent_pk)
        return redirect('task_list')
    return render(request, 'tasks/task_confirm_delete.html', {'task': task})