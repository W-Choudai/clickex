from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from .models import Task
from .forms import TaskForm

@login_required
def home(request):
    my_open_tasks = Task.objects.filter(assigned_to=request.user, status='open').count()
    my_pending_tasks = Task.objects.filter(assigned_to=request.user, status='pending').count()
    my_done_tasks = Task.objects.filter(assigned_to=request.user, status='done').count()
    return render(request, 'tasks/home.html', {
        'my_open_tasks': my_open_tasks,
        'my_pending_tasks': my_pending_tasks,
        'my_done_tasks': my_done_tasks,
    })

@login_required
def task_list(request):
    status = request.GET.get('status', '')
    priority = request.GET.get('priority', '')
    sort = request.GET.get('sort', '-created_at')

    tasks = Task.objects.filter(parent_task=None)  # top-level only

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
    all_tasks = Task.objects.filter(parent_task=None).prefetch_related('subtasks')
    return render(request, 'tasks/task_detail.html', {
        'task': task,
        'all_tasks': all_tasks,
    })

@login_required
def task_create(request):
    if request.method == 'POST':
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.created_by = request.user
            task.save()
            task.followers.add(request.user)
            return redirect('task_detail', pk=task.pk)
    else:
        initial = {}
        parent_id = request.GET.get('parent')
        if parent_id:
            initial['parent_task'] = parent_id
        form = TaskForm(initial=initial)
    return render(request, 'tasks/task_create.html', {'form': form})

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