from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone

# ==================== ПОЛЬЗОВАТЕЛИ ====================
class User(AbstractUser):
    ROLE_CHOICES = (
        ('admin', 'Администратор'),
        ('chief_workshop', 'Начальник цеха'),
        ('master', 'Мастер'),
        ('worker', 'Рабочий'),
    )
    role = models.CharField('Должность', max_length=30, choices=ROLE_CHOICES, default='worker')
    phone = models.CharField('Телефон', max_length=20, blank=True, null=True)
    middle_name = models.CharField('Отчество', max_length=100, blank=True, null=True)  # <-- ДОБАВЬ
    department = models.ForeignKey(
        'Department',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='employees',
        verbose_name='Отдел'
    )
    workshop = models.ForeignKey(
        'Workshop',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='employees',
        verbose_name='Цех'
    )
    
    def __str__(self):
        return f"{self.last_name} {self.first_name} {self.middle_name or ''} ({self.get_role_display()})"
    
    def get_full_name(self):
        """Полное ФИО"""
        parts = [self.last_name, self.first_name]
        if self.middle_name:
            parts.append(self.middle_name)
        return ' '.join(parts)

# ==================== ОТДЕЛЫ ====================
class Department(models.Model):
    name = models.CharField('Название отдела', max_length=100)
    chief = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='chief_department',
        limit_choices_to={'role': 'chief_department'},
        verbose_name='Начальник отдела'
    )
    
    def __str__(self):
        return self.name

# ==================== ЦЕХА ====================
class Workshop(models.Model):
    name = models.CharField('Название цеха', max_length=100)
    chief = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='chief_workshop',
        limit_choices_to={'role': 'chief_workshop'},
        verbose_name='Начальник цеха'
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='workshops',
        verbose_name='Отдел'
    )
    
    def __str__(self):
        return self.name

# ==================== СМЕНЫ ====================
class Shift(models.Model):
    SHIFT_TYPE = (
        ('day', 'Дневная (08:00-16:00)'),
        ('evening', 'Вечерняя (16:00-00:00)'),
        ('night', 'Ночная (00:00-08:00)'),
    )
    name = models.CharField('Название смены', max_length=20, choices=SHIFT_TYPE)
    workshop = models.ForeignKey(
        Workshop,
        on_delete=models.CASCADE,
        related_name='shifts',
        verbose_name='Цех'
    )
    master = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='managed_shifts',
        limit_choices_to={'role': 'master'},
        verbose_name='Мастер смены'
    )
    workers = models.ManyToManyField(
        User,
        related_name='shifts',
        limit_choices_to={'role': 'worker'},
        verbose_name='Рабочие в смене'
    )
    date = models.DateField('Дата смены', default=timezone.now)
    
    def __str__(self):
        return f"{self.workshop.name} - {self.get_name_display()} ({self.date})"

    class Meta:
        unique_together = ['workshop', 'date', 'name']

# ==================== ЗАДАНИЯ ====================
class Task(models.Model):
    STATUS_CHOICES = (
        ('new', 'Новое'),
        ('in_progress', 'В работе'),
        ('completed', 'Выполнено'),
        ('canceled', 'Отменено'),
    )
    
    title = models.CharField('Краткое описание', max_length=255)
    description = models.TextField('Подробное задание', blank=True)
    shift = models.ForeignKey(
        Shift,
        on_delete=models.CASCADE,
        related_name='tasks',
        verbose_name='Смена'
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_tasks',
        verbose_name='Создал'
    )
    created_at = models.DateTimeField('Дата создания', default=timezone.now)
    deadline = models.DateTimeField('Срок выполнения')
    status = models.CharField('Статус', max_length=20, choices=STATUS_CHOICES, default='new')
    priority = models.IntegerField('Приоритет', default=1, help_text="1-обычный, 2-важный, 3-срочный")
    
    def __str__(self):
        return f"{self.title} ({self.shift})"

    class Meta:
        ordering = ['-priority', 'deadline']

# ==================== ОТЧЁТЫ ПО ЗАДАНИЯМ ====================
class TaskReport(models.Model):
    task = models.OneToOneField(
        Task,
        on_delete=models.CASCADE,
        related_name='report',
        verbose_name='Задание'
    )
    worker = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Отчитался'
    )
    completion_time = models.DateTimeField('Время завершения', default=timezone.now)
    actual_work_done = models.TextField('Фактически выполнено')
    notes = models.TextField('Замечания', blank=True)
    
    def __str__(self):
        return f"Отчет по {self.task.title}"