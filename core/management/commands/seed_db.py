from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from core.models import Department, Workshop, Shift, Task
from django.utils import timezone
from datetime import datetime, timedelta

User = get_user_model()

class Command(BaseCommand):
    help = 'Заполняет базу данных начальными данными для АО "СолИКом"'

    def handle(self, *args, **kwargs):
        self.stdout.write('Начинаем заполнение базы данных...')

        # ============================================
        # 1. СОЗДАЁМ ОТДЕЛЫ
        # ============================================
        self.stdout.write('Создание отделов...')
        departments = [
            {'name': 'Коммерческий'},
            {'name': 'Производственный'},
            {'name': 'Бухгалтерия'},
            {'name': 'Плановый'},
        ]
        for dept in departments:
            Department.objects.get_or_create(name=dept['name'])
        self.stdout.write(f'  ✅ Создано {Department.objects.count()} отделов')

        # ============================================
        # 2. СОЗДАЁМ ЦЕХА
        # ============================================
        self.stdout.write('Создание цехов...')
        workshops = [
            {'name': 'Обжиговый'},
            {'name': 'Помольный'},
            {'name': 'Железнодорожный'},
            {'name': 'Дробильно-сортировочный'},
            {'name': 'Карьер'},
            {'name': 'Транспортный'},
        ]
        for workshop in workshops:
            Workshop.objects.get_or_create(name=workshop['name'])
        self.stdout.write(f'  ✅ Создано {Workshop.objects.count()} цехов')

        # ============================================
        # 3. СОЗДАЁМ ПОЛЬЗОВАТЕЛЕЙ
        # ============================================
        self.stdout.write('Создание пользователей...')
        
        users_data = [
            {'username': 'admin', 'password': 'admin123', 'role': 'admin', 'is_superuser': True, 'is_staff': True},
            {'username': 'master', 'password': 'master123', 'role': 'master'},
            {'username': 'worker', 'password': 'worker123', 'role': 'worker'},
            {'username': 'chief_workshop', 'password': 'chief123', 'role': 'chief_workshop'},
            {'username': 'chief_shift', 'password': 'chief123', 'role': 'chief_shift'},
        ]
        
        for data in users_data:
            user, created = User.objects.get_or_create(
                username=data['username'],
                defaults={
                    'password': data['password'],
                    'role': data['role'],
                    'is_superuser': data.get('is_superuser', False),
                    'is_staff': data.get('is_staff', False),
                }
            )
            if created:
                user.set_password(data['password'])
                user.save()
                self.stdout.write(f'  ✅ Создан пользователь: {user.username} (роль: {user.role})')
            else:
                self.stdout.write(f'  ⏭️ Пользователь уже существует: {user.username}')
        
        self.stdout.write(f'  ✅ Всего пользователей: {User.objects.count()}')

        # ============================================
        # 4. СОЗДАЁМ СМЕНЫ
        # ============================================
        self.stdout.write('Создание смен...')
        
        workshop_objs = Workshop.objects.all()
        today = timezone.now().date()
        
        shifts_data = [
            {'name': 'day', 'display': 'Дневная (08:00-16:00)'},
            {'name': 'evening', 'display': 'Вечерняя (16:00-00:00)'},
            {'name': 'night', 'display': 'Ночная (00:00-08:00)'},
        ]
        
        shift_objects = []
        for workshop in workshop_objs:
            for shift_data in shifts_data:
                shift, created = Shift.objects.get_or_create(
                    workshop=workshop,
                    date=today,
                    name=shift_data['name'],
                )
                if created:
                    shift_objects.append(shift)
                    self.stdout.write(f'  ✅ Создана смена: {workshop.name} - {shift_data["display"]}')
        
        self.stdout.write(f'  ✅ Всего смен: {Shift.objects.count()}')

        # ============================================
        # 5. СОЗДАЁМ ЗАДАНИЯ
        # ============================================
        self.stdout.write('Создание заданий...')
        
        admin_user = User.objects.get(username='admin')
        
        tasks_data = [
            {
                'title': 'Обжиг партии №124',
                'description': 'Выполнить обжиг керамической партии №124 согласно технологической карте',
                'priority': 2,
                'status': 'in_progress',
            },
            {
                'title': 'Помол сырья для партии №125',
                'description': 'Произвести помол сырья для следующей партии',
                'priority': 1,
                'status': 'new',
            },
            {
                'title': 'Проверка железнодорожных путей',
                'description': 'Осмотреть железнодорожные пути на участке выгрузки',
                'priority': 2,
                'status': 'new',
            },
            {
                'title': 'Дробление известняка',
                'description': 'Обеспечить дробление известняка согласно графику',
                'priority': 3,
                'status': 'in_progress',
            },
            {
                'title': 'Отгрузка готовой продукции',
                'description': 'Подготовить и отгрузить партию готовой продукции',
                'priority': 2,
                'status': 'new',
            },
            {
                'title': 'Техобслуживание транспорта',
                'description': 'Провести плановое ТО транспортных средств',
                'priority': 1,
                'status': 'completed',
            },
        ]
        
        shift_objects = Shift.objects.all()
        for i, task_data in enumerate(tasks_data):
            shift = shift_objects[i % len(shift_objects)]  # Распределяем по сменам
            task, created = Task.objects.get_or_create(
                title=task_data['title'],
                defaults={
                    'description': task_data['description'],
                    'shift': shift,
                    'created_by': admin_user,
                    'deadline': timezone.now() + timedelta(days=1),
                    'priority': task_data['priority'],
                    'status': task_data['status'],
                }
            )
            if created:
                self.stdout.write(f'  ✅ Создано задание: {task.title}')
        
        self.stdout.write(f'  ✅ Всего заданий: {Task.objects.count()}')

        # ============================================
        # ИТОГО
        # ============================================
        self.stdout.write(self.style.SUCCESS('''
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║   ✅ БАЗА ДАННЫХ УСПЕШНО ЗАПОЛНЕНА!                        ║
║                                                              ║
║   📊 Статистика:                                             ║
║      - Отделов: {}                                           ║
║      - Цехов: {}                                             ║
║      - Пользователей: {}                                     ║
║      - Смен: {}                                              ║
║      - Заданий: {}                                           ║
║                                                              ║
║   🔑 Логины для входа:                                       ║
║      - admin / admin123 (Администратор)                     ║
║      - master / master123 (Мастер)                          ║
║      - worker / worker123 (Рабочий)                         ║
║      - chief_workshop / chief123 (Начальник цеха)           ║
║      - chief_shift / chief123 (Начальник смены)             ║
║                                                              ║
║   🚀 Запусти сервер и войди под любым пользователем!        ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
        '''.format(
            Department.objects.count(),
            Workshop.objects.count(),
            User.objects.count(),
            Shift.objects.count(),
            Task.objects.count()
        )))