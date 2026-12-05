from django.urls import path

from . import views

urlpatterns = [
    path('stadiums/', views.stadium_list),
    path('stadiums/<int:pk>/', views.stadium_detail),
    path('stadiums/<int:pk>/slots/', views.stadium_slots),
    path('photos/<int:pk>/', views.photo_view, name='stadium-photo'),

    path('me/', views.me),
    path('bookings/', views.bookings),
    path('bookings/<int:pk>/cancel/', views.booking_cancel),
    path('bonus/', views.bonus_summary),

    path('owner/bookings/', views.owner_bookings),
    path('owner/bookings/<int:pk>/<str:action>/', views.owner_booking_action),

    path('admin/stadiums/', views.admin_stadiums),
    path('admin/stadiums/<int:pk>/', views.admin_stadium_detail),
    path('admin/stadiums/<int:pk>/photos/', views.admin_stadium_photos),
    path('admin/stadiums/<int:pk>/invite/', views.admin_stadium_invite),
    path('admin/photos/<int:pk>/', views.admin_photo_delete),
    path('admin/photos/<int:pk>/cover/', views.admin_photo_cover),
]
