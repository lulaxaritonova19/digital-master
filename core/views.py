from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.contrib import messages
from django.utils import timezone
from django.contrib.auth.hashers import make_password
from .models import Task, Shift, Department, Workshop, TaskReport, User

@login_required
def dashboard(request):
    user = request.user
    tasks = Task.objects.all().order_by('-priority', 'deadline')
    
    # ===== ФИЛЬТРАЦИЯ ПО РОЛЯМ =====
    if user.role == 'admin':
        tasks = Task.objects.all().order_by('-priority', 'deadline')
        role_title = 'Административная панель'
        role_subtitle = 'Полное управление всеми заданиями предприятия'
        can_create = True
        can_delete = True
        
    elif user.role == 'chief_workshop':
        workshops = Workshop.objects.filter(chief=user)
        shifts = Shift.objects.filter(workshop__in=workshops)
        tasks = Task.objects.filter(shift__in=shifts).order_by('-priority', 'deadline')
        role_title = 'Панель начальника цеха'
        role_subtitle = 'Управление заданиями вашего цеха'
        can_create = True
        can_delete = False
        
    elif user.role == 'master':
        shifts = Shift.objects.filter(master=user)
        tasks = Task.objects.filter(shift__in=shifts).order_by('-priority', 'deadline')
        role_title = 'Панель мастера'
        role_subtitle = 'Управление заданиями вашей смены'
        can_create = True
        can_delete = False
        
    elif user.role == 'worker':
        shifts = user.shifts.all()
        tasks = Task.objects.filter(shift__in=shifts).order_by('-priority', 'deadline')
        role_title = 'Мои задания'
        role_subtitle = 'Ваши текущие задания'
        can_create = False
        can_delete = False
        
    else:
        tasks = Task.objects.none()
        role_title = 'Панель управления'
        role_subtitle = 'Управление сменно-суточными заданиями АО «СолИКом»'
        can_create = False
        can_delete = False
    
    # ===== СТАТИСТИКА =====
    total_tasks = tasks.count()
    new_tasks = tasks.filter(status='new').count()
    in_progress_tasks = tasks.filter(status='in_progress').count()
    completed_tasks = tasks.filter(status='completed').count()
    
    context = {
        'tasks': tasks,
        'user': user,
        'total_tasks': total_tasks,
        'new_tasks': new_tasks,
        'in_progress_tasks': in_progress_tasks,
        'completed_tasks': completed_tasks,
        'shifts': Shift.objects.all(),
        'departments': Department.objects.all(),
        'workshops': Workshop.objects.all(),
        'role_title': role_title,
        'role_subtitle': role_subtitle,
        'can_create': can_create,
        'can_delete': can_delete,
    }
    
    return render(request, 'dashboard.html', context)

@login_required
def create_task(request):
    user = request.user
    
    if user.role not in ['admin', 'chief_workshop', 'master']:
        messages.error(request, 'У вас нет прав для создания заданий!')
        return redirect('dashboard')
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        shift_id = request.POST.get('shift')
        deadline = request.POST.get('deadline')
        priority = request.POST.get('priority', 1)
        
        if not title or not shift_id or not deadline:
            messages.error(request, 'Заполните все обязательные поля!')
            return redirect('create_task')
        
        shift = get_object_or_404(Shift, id=shift_id)
        
        if user.role == 'master':
            if shift.master != user:
                messages.error(request, 'Вы можете создавать задания только для своей смены!')
                return redirect('dashboard')
        
        if user.role == 'chief_workshop':
            if shift.workshop.chief != user:
                messages.error(request, 'Вы можете создавать задания только для своего цеха!')
                return redirect('dashboard')
        
        Task.objects.create(
            title=title,
            description=description,
            shift=shift,
            created_by=request.user,
            deadline=deadline,
            priority=priority,
            status='new'
        )
        
        messages.success(request, f'Задание "{title}" успешно создано!')
        return redirect('dashboard')
    
    shifts = Shift.objects.all()
    if user.role == 'master':
        shifts = Shift.objects.filter(master=user)
    if user.role == 'chief_workshop':
        shifts = Shift.objects.filter(workshop__chief=user)
    
    return render(request, 'create_task.html', {'shifts': shifts})

@login_required
def task_detail(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    
    user = request.user
    if user.role == 'worker':
        if task.shift not in user.shifts.all():
            messages.error(request, 'У вас нет доступа к этому заданию!')
            return redirect('dashboard')
    
    return render(request, 'task_detail.html', {'task': task})

@login_required
def update_task_status(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    user = request.user
    
    # ===== ПРОВЕРКА ПРАВ НА ИЗМЕНЕНИЕ СТАТУСА =====
    if user.role == 'admin':
        pass
    elif user.role == 'chief_workshop':
        if task.shift.workshop.chief != user:
            messages.error(request, 'Вы можете менять статус только заданий вашего цеха!')
            return redirect('dashboard')
    elif user.role == 'master':
        if task.shift.master != user:
            messages.error(request, 'Вы можете менять статус только заданий вашей смены!')
            return redirect('dashboard')
    elif user.role == 'worker':
        if task.shift not in user.shifts.all():
            messages.error(request, 'Вы можете менять статус только своих заданий!')
            return redirect('dashboard')
    else:
        messages.error(request, 'У вас нет прав для изменения статуса!')
        return redirect('dashboard')
    
    if request.method == 'POST':
        status = request.POST.get('status')
        if status in ['new', 'in_progress', 'completed', 'canceled']:
            task.status = status
            task.save()
            
            if status == 'completed':
                TaskReport.objects.create(
                    task=task,
                    worker=request.user,
                    actual_work_done=request.POST.get('actual_work_done', 'Выполнено'),
                    completion_time=timezone.now()
                )
            
            messages.success(request, f'Статус задания обновлён на "{task.get_status_display()}"!')
        else:
            messages.error(request, 'Некорректный статус!')
    
    return redirect('dashboard')

@login_required
def delete_task(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    
    if request.user == task.created_by or request.user.role == 'admin':
        task.delete()
        messages.success(request, f'Задание "{task.title}" удалено!')
    else:
        messages.error(request, 'У вас нет прав для удаления этого задания!')
    
    return redirect('dashboard')

# ============================================
# УПРАВЛЕНИЕ ПОЛЬЗОВАТЕЛЯМИ (ТОЛЬКО АДМИН)
# ============================================

@login_required
def user_list(request):
    if request.user.role != 'admin':
        messages.error(request, 'Доступ запрещён!')
        return redirect('dashboard')
    
    users = User.objects.all()
    return render(request, 'user_list.html', {'users': users})

@login_required
def user_create(request):
    if request.user.role != 'admin':
        messages.error(request, 'Доступ запрещён!')
        return redirect('dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        role = request.POST.get('role')
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')
        middle_name = request.POST.get('middle_name', '')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Пользователь с таким логином уже существует!')
            return redirect('user_create')
        
        User.objects.create(
            username=username,
            password=make_password(password),
            role=role,
            first_name=first_name,
            last_name=last_name,
            middle_name=middle_name,
            is_active=True,
        )
        
        messages.success(request, f'Пользователь "{username}" успешно создан!')
        return redirect('user_list')
    
    context = {
        'roles': User.ROLE_CHOICES,
        'action': 'create',
        'action_title': 'Создание пользователя',
        'action_icon': 'plus',
        'button_text': 'Создать',
        'is_edit': False,
        'edit_user': None,
    }
    return render(request, 'user_form.html', context)

@login_required
def user_edit(request, user_id):
    if request.user.role != 'admin':
        messages.error(request, 'Доступ запрещён!')
        return redirect('dashboard')
    
    edit_user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        edit_user.username = request.POST.get('username')
        edit_user.role = request.POST.get('role')
        edit_user.first_name = request.POST.get('first_name', '')
        edit_user.last_name = request.POST.get('last_name', '')
        edit_user.middle_name = request.POST.get('middle_name', '')
        
        password = request.POST.get('password')
        if password:
            edit_user.password = make_password(password)
        
        edit_user.save()
        messages.success(request, f'Пользователь "{edit_user.username}" обновлён!')
        return redirect('user_list')
    
    context = {
        'roles': User.ROLE_CHOICES,
        'action': 'edit',
        'action_title': 'Редактирование пользователя',
        'action_icon': 'edit',
        'button_text': 'Сохранить',
        'is_edit': True,
        'edit_user': edit_user,
    }
    return render(request, 'user_form.html', context)

@login_required
def user_delete(request, user_id):
    if request.user.role != 'admin':
        messages.error(request, 'Доступ запрещён!')
        return redirect('dashboard')
    
    delete_user = get_object_or_404(User, id=user_id)
    
    if delete_user.id == request.user.id:
        messages.error(request, 'Нельзя удалить самого себя!')
        return redirect('user_list')
    
    username = delete_user.username
    delete_user.delete()
    messages.success(request, f'Пользователь "{username}" удалён!')
    return redirect('user_list')

@login_required
def custom_logout(request):
    logout(request)
    return redirect('/accounts/login/')