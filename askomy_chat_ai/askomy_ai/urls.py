from django.contrib import admin
from django.urls import path ,include
from askomy_ai import views


urlpatterns = [
    path('Create_account/',views.Create_account,name="Create_account"),
    path('login/',views.login_account,name="login"),
    path('verify_user/', views.verify_user, name='verify_user'),  # Used for auto-login
    path('system_instruction/', views.system_instruction, name='system_instruction'),
    path('new_chat/', views.new_chat, name='new_chat'),
    path('AskOmy_chat_history/', views.AskOmy_chat_history, name='AskOmy_chat_history'),
    path('AskOmy_Ai/', views.AskOmy_Ai, name='AskOmy_Ai'),
    path('check_auto_deploy/',views.verify_user,name='check_auto_deploy'),
]  