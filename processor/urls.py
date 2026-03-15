# processor/urls.py

from django.urls import path
from . import views

urlpatterns = [
    path('', views.upload_and_process_bills, name='home'),
    path('download/csv/<int:session_id>/', views.download_csv, name='download_csv'),
    path('download/pdf/<int:session_id>/', views.download_pdf, name='download_pdf'),
]