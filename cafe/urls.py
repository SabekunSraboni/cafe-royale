from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('book-table/', views.book_table, name='book_table'),
    path('auth/', views.member_auth, name='member_auth'),                   # শুধু কাস্টমারদের জন্য
    path('staff-login/', views.staff_login_view, name='staff_login'),       # শুধু ম্যানেজার ও স্টাফদের জন্য
    path('logout/', views.member_logout, name='member_logout'),
    path('orders/', views.order_tracker, name='order_tracker'),
    path('barista/', views.barista_dashboard, name='barista_dashboard'),
    path('desk-manager/', views.desk_manager_dashboard, name='desk_manager'),
]