from django.urls import path
from .views import ProductListView, ProductDetailView, RenderRequestView, RenderStatusView

urlpatterns = [
    path('products/', ProductListView.as_view(), name='product-list'),
    path('products/<int:pk>/', ProductDetailView.as_view(), name='product-detail'),
    path('render/', RenderRequestView.as_view(), name='render-request'),
    path('render/<int:job_id>/', RenderStatusView.as_view(), name='render-status'),
]
