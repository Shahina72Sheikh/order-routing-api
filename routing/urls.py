
from django.urls import path
from . import views

urlpatterns = [
    path("health", views.health),
    path("drivers", views.drivers_list),
    path("trucks", views.trucks_list),

    path("orders/route", views.route_single_order),
    path("orders/route-batch", views.route_batch),

    path("assignments", views.assignments_list),

    # Get assignment details
    path("assignments/<str:order_id>", views.assignment_detail),

    # Cancel assignment using DELETE
    path("assignments/<str:order_id>/cancel", views.cancel_assignment),

    # Complete assignment using POST
    path("assignments/<str:order_id>/complete", views.complete_assignment),
]
