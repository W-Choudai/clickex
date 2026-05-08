from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('tasks/', views.task_list, name='task_list'),
    path('tasks/create/', views.task_create, name='task_create'),
    path('tasks/<int:pk>/', views.task_detail, name='task_detail'),
    path('tasks/kanban/', views.kanban, name='kanban'),
    path('tasks/<int:pk>/comment/', views.add_comment, name='add_comment'),
    path('tasks/<int:pk>/attach/', views.add_attachment, name='add_attachment'),
]