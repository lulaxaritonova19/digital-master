from django.contrib import admin
from .models import User, Department, Workshop, Shift, Task, TaskReport

admin.site.register(User)
admin.site.register(Department)
admin.site.register(Workshop)
admin.site.register(Shift)
admin.site.register(Task)
admin.site.register(TaskReport)