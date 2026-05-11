from django.urls import path
from . import views

urlpatterns = [
    # Fee Structure
    path('structure/', views.FeeStructureListView.as_view(), name='fee-structure-list'),
    path('structure/add/', views.FeeStructureCreateView.as_view(), name='fee-structure-add'),
    path('structure/<int:pk>/edit/', views.FeeStructureUpdateView.as_view(), name='fee-structure-edit'),
    path('structure/<int:pk>/delete/', views.FeeStructureDeleteView.as_view(), name='fee-structure-delete'),
    path('structure/bulk-assign/', views.BulkAssignView.as_view(), name='fee-bulk-assign'),

    # Fee Types
    path('types/add/', views.FeeTypeCreateView.as_view(), name='feetype-add'),
    path('types/<int:pk>/edit/', views.FeeTypeUpdateView.as_view(), name='feetype-edit'),
    path('types/<int:pk>/delete/', views.FeeTypeDeleteView.as_view(), name='feetype-delete'),

    # Fee Collection
    path('collect/', views.FeeCollectionView.as_view(), name='fee-collection'),
    path('api/student-search/', views.StudentSearchAPIView.as_view(), name='student-search-api'),
    path('api/student/<int:pk>/fees/', views.StudentFeeDataAPIView.as_view(), name='student-fee-data-api'),

    # Receipts
    path('receipts/', views.ReceiptListView.as_view(), name='receipt-list'),
    path('receipts/<int:pk>/', views.ReceiptDetailView.as_view(), name='receipt-detail'),
    path('receipts/<int:pk>/pdf/', views.ReceiptPDFView.as_view(), name='receipt-pdf'),
    path('receipts/<int:pk>/delete/', views.ReceiptDeleteView.as_view(), name='receipt-delete'),

    # Defaulters
    path('defaulters/', views.DefaultersListView.as_view(), name='defaulters-list'),
]
