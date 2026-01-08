from django.urls import path
from .views import billing,kitchen_dashboard,kot_print,print_kot_direct,reprint_bill,reprint_by_number,search_bills_by_date,daily_sales_report,monthly_sales_report,cancel_item

urlpatterns=[
    path("",billing,name="billing"),
    path("kitchen/",kitchen_dashboard,name="kitchen"),
    path("kitchen/kot/<int:item_id>/",kot_print,name="kot_print"),
    path("kitchen/kot/print/<int:item_id>/", print_kot_direct, name="print_kot_direct"),
    path("reprint/<int:order_id>/", reprint_bill, name="reprint_bill"),
    path("reprint-by-number/", reprint_by_number, name="reprint_by_number"),
    path("bills/search/", search_bills_by_date, name="search_bills"),
    path("reports/daily/", daily_sales_report, name="daily_sales"),
    path("reports/monthly/", monthly_sales_report, name="monthly_sales"),
    path("cancel-item/<int:item_id>/", cancel_item, name="cancel_item"),





]