
from django.urls import path

from accounts import views

urlpatterns = [

    # Home
    path('', views.welcome, name='welcome'),

    # Authentication
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),

    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('librarian-dashboard/', views.librarian_dashboard, name='librarian_dashboard'),
    path('member-dashboard/', views.member_dashboard, name='member_dashboard'),
    # Staff Portal
    path('staff/<str:role>/', views.staff_entry,name='staff_entry'),

    # Book Management and Catalog
    
    path('books/', views.book_list, name='book_list'),
    path('books/add/', views.add_book, name='add_book'),
    path('books/<int:book_id>/edit/', views.edit_book, name='edit_book'),
    path('books/<int:book_id>/delete/', views.delete_book,name='delete_book'),
    path(
    'visitor-books/',
    views.visitor_book_preview,
    name='visitor_book_preview'
),


    # Admin Category Management
    path('library-admin/categories/', views.category_list, name='category_list'),
    path('library-admin/categories/add/', views.category_add, name='category_add'),
    path('library-admin/categories/<int:category_id>/edit/',views.category_edit,name='category_edit'),
    path('library-admin/categories/<int:category_id>/delete/',views.category_delete, name='category_delete'),

   # Admin User Management
   path('library-admin/users/', views.user_list, name='user_list'),
   path('library-admin/users/add-librarian/', views.librarian_add, name='librarian_add'),
   path('library-admin/users/<int:user_id>/update/',views.user_update,name='user_update'),

# Admin Reports
   path('library-admin/reports/', views.admin_reports, name='admin_reports'),


# Borrowing Management
path('library-staff/borrowings/', views.borrowing_list, name='borrowing_list'),
path('library-staff/borrowings/issue/', views.issue_book, name='issue_book'),
path('library-staff/borrowings/<int:loan_id>/return/', views.return_book, name='return_book'),


path('library-staff/fines/', views.fine_list, name='fine_list'),
path('library-staff/fines/<int:fine_id>/paid/', views.mark_fine_paid, name='mark_fine_paid'),

path('library-staff/members/', views.member_list, name='member_list'),

# Member Module
path(
    'member/history/',
    views.member_history,
    name='member_history'
),
path(
    'member/borrow/<int:book_id>/',
    views.member_borrow_book,
    name='member_borrow_book'
),
path(
    'member/fines/',
    views.member_fines,
    name='member_fines'
),

path(
    'member/notifications/',
    views.member_notifications,
    name='member_notifications'
),
path('library-staff/reports/', views.librarian_reports, name='librarian_reports'),
path('my-profile/', views.my_profile, name='my_profile'),
path(
    'library-admin/users/<int:user_id>/details/',
    views.user_detail,
    name='user_detail'
),
path(
    'library-staff/members/<int:member_id>/details/',
    views.member_detail,
    name='member_detail'
),

]
