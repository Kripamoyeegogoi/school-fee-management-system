from django.urls import path
from . import views

urlpatterns = [
    path('', views.ReportsIndexView.as_view(), name='reports-index'),
    path('collection/pdf/', views.CollectionReportPDFView.as_view(), name='collection-report-pdf'),
    path('collection/excel/', views.CollectionReportExcelView.as_view(), name='collection-report-excel'),
    path('defaulters/pdf/', views.DefaultersReportPDFView.as_view(), name='defaulters-report-pdf'),
    path('defaulters/excel/', views.DefaultersReportExcelView.as_view(), name='defaulters-report-excel'),
    path('ledger/pdf/', views.StudentLedgerPDFView.as_view(), name='student-ledger-pdf'),
]
