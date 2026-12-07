from django.urls import path

from foundub_ui import views

app_name = 'foundub_ui'

urlpatterns = [
    path('', views.styleguide, name='styleguide'),
]
