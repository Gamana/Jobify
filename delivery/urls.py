from django.urls import path
from . import views

urlpatterns = [
    # Public & Auth
    path('', views.index, name='index'),
    path('open_signin', views.open_signin, name='open_signin'),
    path('open_signup', views.open_signup, name='open_signup'),
    path('signup', views.signup, name='signup'),
    path('signin', views.signin, name='signin'),
    path('signout', views.signout, name='signout'),

    # Admin Dashboard & Job Management
    path('admin_home', views.admin_home, name='admin_home'),
    path('open_add_job', views.open_add_job, name='open_add_job'),
    path('add_job', views.add_job, name='add_job'),
    path('show_jobs', views.show_jobs, name='show_jobs'),
    path('open_update_job/<int:job_id>', views.open_update_job, name='open_update_job'),
    path('update_job/<int:job_id>', views.update_job, name='update_job'),
    path('delete_job/<int:job_id>', views.delete_job, name='delete_job'),
    path('manage_openings/<int:job_id>', views.open_manage_openings, name='open_manage_openings'),
    path('add_job_opening/<int:job_id>', views.add_job_opening, name='add_job_opening'),

    # Job Seeker Dashboard & Features
    path('job_seeker_home/<str:username>', views.job_seeker_home, name='job_seeker_home'),
    path('customer_home/<str:username>', views.customer_home, name='customer_home'),
    path('job_details/<int:job_id>/<str:username>', views.job_details, name='job_details'),
    path('view_job/<int:job_id>/<str:username>', views.view_job, name='view_job'),
    path('save_job/<int:job_id>/<str:username>', views.save_job, name='save_job'),
    path('remove_saved_job/<int:saved_id>/<str:username>', views.remove_saved_job, name='remove_saved_job'),
    path('saved_jobs/<str:username>', views.saved_jobs, name='saved_jobs'),
    path('apply_job/<int:job_id>/<str:username>/', views.apply_job, name='apply_job'),
    path('submit_application/<str:username>/', views.submit_application, name='submit_application'),
    path('application_history/<str:username>/', views.application_history, name='application_history'),

    # Backward Compatibility Aliases (legacy URL names)
    path('open_add_restaurant', views.open_add_job, name='open_add_restaurant'),
    path('add_restaurant', views.add_job, name='add_restaurant'),
    path('open_show_restaurant', views.show_jobs, name='open_show_restaurant'),
    path('open_update_restaurant/<int:restaurant_id>', views.open_update_job, name='open_update_restaurant'),
    path('update_restaurant/<int:restaurant_id>', views.update_job, name='update_restaurant'),
    path('delete_restaurant/<int:restaurant_id>', views.delete_job, name='delete_restaurant'),
    path('open_update_menu/<int:restaurant_id>', views.open_manage_openings, name='open_update_menu'),
    path('update_menu/<int:restaurant_id>', views.add_job_opening, name='update_menu'),
    path('view_menu/<int:restaurant_id>/<str:username>', views.view_job, name='view_menu'),
    path('add_to_cart/<int:item_id>/<str:username>', views.save_job, name='add_to_cart'),
    path('show_cart/<str:username>', views.saved_jobs, name='show_cart'),
    path('checkout/<str:username>/', views.submit_application, name='checkout'),
    path('verify_payment/<str:username>/', views.verify_payment, name='verify_payment'),
    path('orders/<str:username>/', views.application_history, name='orders'),
]
