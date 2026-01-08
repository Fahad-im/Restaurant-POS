from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.utils.timezone import make_aware
from django.db.models import Sum
from datetime import datetime
from django.db import transaction

from .models import Product, Order, OrderItem, Table
from .services.printing import print_bill_text, print_kot_text


# =====================================================
# MAIN BILLING VIEW
# =====================================================

def billing(request):
    tables = Table.objects.all()
    products = Product.objects.all()

    selected_table_id = request.GET.get("table")
    order = None
    cart = []

    GST_RATE = 5

    # KOT count for badge
    kot_count = OrderItem.objects.filter(
        order__is_closed=False,
        status__in=["PENDING", "PREPARING"]
    ).count()

    # Last closed order (for reprint shortcut)
    last_closed_order = Order.objects.filter(
        is_closed=True
    ).order_by("-id").first()

    # -------------------------------------------------
    # LOAD EXISTING ORDER
    # -------------------------------------------------
    if selected_table_id:
        try:
            table = Table.objects.get(id=int(selected_table_id))
            order = Order.objects.filter(
                table=table,
                is_closed=False
            ).first()

            if order:
                items = OrderItem.objects.filter(order=order).exclude(status="CANCELLED")
                for item in items:
                    cart.append({
                        "id": item.id,
                        "name": item.product.name,
                        "qty": item.qty,
                        "price": float(item.price),
                        "total": float(item.qty * item.price),
                        "status": item.status,
                        "kot_printed":item.kot_printed
                    })

        except (ValueError, Table.DoesNotExist):
            return redirect("/")

    # -------------------------------------------------
    # TOTALS
    # -------------------------------------------------
    total_amount = sum(item["total"] for item in cart)
    gst_amount = round((total_amount * GST_RATE) / 100, 2)
    grand_total = round(total_amount + gst_amount, 2)

    # -------------------------------------------------
    # ADD ITEM
    # -------------------------------------------------
    if request.method == "POST" and request.POST.get("add_item") is not None:
        table_id = request.POST.get("table_id")
        product_id = request.POST.get("product")
        qty = request.POST.get("qty")

        if not table_id or not product_id or not qty:
            return redirect("/")

        table = get_object_or_404(Table, id=int(table_id))
        product = get_object_or_404(Product, id=int(product_id))

        order, _ = Order.objects.get_or_create(
            table=table,
            is_closed=False,
            defaults={"order_type": "DINE_IN", "total": 0}
        )

        OrderItem.objects.create(
            order=order,
            product=product,
            qty=int(qty),
            price=product.price,
            status="PENDING",
            kot_printed=False
        )

        table.is_occupied = True
        table.save()

        return redirect(f"/?table={table.id}")

    # -------------------------------------------------
    # CLOSE ORDER + PRINT BILL
    # -------------------------------------------------
    

# CLOSE ORDER + PRINT BILL
    if request.method == "POST" and "close_order" in request.POST:
       order_id = request.POST.get("order_id")
       if not order_id:
          return redirect("/")

       with transaction.atomic():
         order = Order.objects.filter(
            id=int(order_id),
            is_closed=False
        ).first()

         if not order :
            return redirect("/")

        # 🔐 Generate UNIQUE bill number safely
         if not order.bill_no:
             order.total=0
             order.is_closed=False
             order.save()

             order.bill_no= f"BILL-{order.id:06d}"
            

         items = OrderItem.objects.filter(order=order)

         subtotal = sum(item.qty * item.price for item in items)
         gst_amount = round((subtotal * GST_RATE) / 100, 2)
         grand_total = round(subtotal + gst_amount, 2)

         order.total = grand_total
         order.is_closed = True
         order.save()   # ✅ SAVE ONCE ONLY

         order.table.is_occupied = False
         order.table.save()

    # 🖨️ PRINT AFTER TRANSACTION (VERY IMPORTANT)
        
       local_time = timezone.localtime(order.created_at)

       bill_lines = [
        "MAF MANDHI RESTAURANT",
        "-------------------------",
        f"Bill No: {order.bill_no}",
        f"Date: {local_time.strftime('%d-%m-%Y')}",
        f"Time: {local_time.strftime('%I:%M %p')}",
        f"Table: {order.table.number}",
        "-------------------------",
        "Item        Qty   Amt",
    ]

       for item in items:
        amount = item.qty * item.price
        bill_lines.append(
            f"{item.product.name[:10]:<10} {item.qty:<5} {amount:.2f}"
        )

       bill_lines.extend([
        "-------------------------",
        f"Subtotal: {subtotal:.2f}",
        f"GST ({GST_RATE}%): {gst_amount:.2f}",
        "-------------------------",
        f"GRAND TOTAL: {grand_total:.2f}",
        "-------------------------",
        "Thank You",
        "Visit Again",
    ])

       print_bill_text(bill_lines)
       return redirect("/")


       

        
         


    return render(request, "billing.html", {
        "tables": tables,
        "products": products,
        "cart": cart,
        "order": order,
        "selected_table_id": selected_table_id,
        "total_amount": total_amount,
        "gst_rate": GST_RATE,
        "gst_amount": gst_amount,
        "grand_total": grand_total,
        "last_closed_order": last_closed_order,
        "kot_count": kot_count,
    })


# =====================================================
# CANCEL ITEM (BEFORE KITCHEN)
# =====================================================

def cancel_item(request, item_id):
    item = get_object_or_404(OrderItem, id=item_id)

    if item.kot_printed or item.order.is_closed:
        return redirect(f"/?table={item.order.table.id}")

    item.status = "CANCELLED"
    item.save()

    return redirect(f"/?table={item.order.table.id}")

   


# =====================================================
# KITCHEN DASHBOARD
# =====================================================

def kitchen_dashboard(request):
    if request.method == "POST":
        item_id = request.POST.get("item_id")
        status = request.POST.get("status")

        if item_id and status:
            item = get_object_or_404(OrderItem, id=int(item_id))
            item.status = status
            item.save()

        return redirect("kitchen")

    items = OrderItem.objects.filter(
        status__in=["PENDING", "PREPARING"],
        order__is_closed=False
    ).select_related(
        "order", "product", "order__table"
    ).order_by("order__table__number", "id")

    return render(request, "kitchen.html", {"items": items})


# =====================================================
# KOT PRINTING
# =====================================================
def kot_print(request, item_id):
    item = get_object_or_404(OrderItem, id=item_id)
    return render(request, "kot_print.html", {"item": item})


def print_kot_direct(request, item_id):
    item = get_object_or_404(OrderItem, id=item_id)

    kot_text = f"""
KITCHEN ORDER
-------------
Table: {item.order.table.number}
Item: {item.product.name}
Qty: {item.qty}
-------------
"""

    print_kot_text(kot_text)

    if hasattr(item, "kot_printed"):
        item.kot_printed = True
        item.kot_print_count += 1

    item.status = "PREPARING"
    item.save()

    return redirect("billing")


# =====================================================
# REPRINT BILL (BY ID)
# =====================================================

def reprint_bill(request, order_id):
    order = get_object_or_404(Order, id=order_id, is_closed=True)
    items = OrderItem.objects.filter(order=order)

    GST_RATE = 5
    subtotal = sum(item.qty * item.price for item in items)
    gst_amount = round((subtotal * GST_RATE) / 100, 2)
    grand_total = round(subtotal + gst_amount, 2)

    local_time = timezone.localtime(order.created_at)

    bill_lines = [
        "MAF MANDHI RESTAURANT",
        "-------------------------",
        f"Bill No: {order.bill_no}",
        f"Date: {local_time.strftime('%d-%m-%Y')}",
        f"Time: {local_time.strftime('%I:%M %p')}",
        f"Table: {order.table.number if order.table else 'N/A'}",
        "-------------------------",
        "Item        Qty   Amt"
    ]

    for item in items:
        amount = item.qty * item.price
        bill_lines.append(
            f"{item.product.name[:10]:<10} {item.qty:<5} {amount:.2f}"
        )

    bill_lines.extend([
        "-------------------------",
        f"Subtotal: {subtotal:.2f}",
        f"GST ({GST_RATE}%): {gst_amount:.2f}",
        "-------------------------",
        f"GRAND TOTAL: {grand_total:.2f}",
        "-------------------------",
        "Thank You",
        "Visit Again"
    ])

    print_bill_text(bill_lines)
    return redirect("/")


# =====================================================
# REPRINT BY BILL NUMBER
# =====================================================

def reprint_by_number(request):
    bill_no = request.GET.get("bill_no", "").strip()

    if bill_no.isdigit():
        bill_no = f"BILL-{int(bill_no):06d}"

    if not bill_no:
        return redirect("/")

    order = Order.objects.filter(
        bill_no=bill_no,
        is_closed=True
    ).first()

    if not order:
        return redirect("/")

    return reprint_bill(request, order.id)


# =====================================================
# SEARCH BILLS BY DATE
# =====================================================

def search_bills_by_date(request):
    from_date = request.GET.get("from_date")
    to_date = request.GET.get("to_date")

    orders = Order.objects.filter(is_closed=True)

    if from_date:
        orders = orders.filter(
            created_at__gte=make_aware(datetime.strptime(from_date, "%Y-%m-%d"))
        )

    if to_date:
        orders = orders.filter(
            created_at__lte=make_aware(datetime.strptime(to_date, "%Y-%m-%d"))
        )

    return render(request, "bill_search.html", {
        "orders": orders.order_by("-created_at"),
        "from_date": from_date,
        "to_date": to_date,
    })


# =====================================================
# DAILY SALES REPORT
# =====================================================

def daily_sales_report(request):
    date_str = request.GET.get("date")

    selected_date = (
        datetime.strptime(date_str, "%Y-%m-%d").date()
        if date_str else timezone.localdate()
    )

    orders = Order.objects.filter(
        is_closed=True,
        created_at__date=selected_date
    )

    return render(request, "daily_sales.html", {
        "orders": orders,
        "selected_date": selected_date,
        "total_sales": orders.aggregate(total=Sum("total"))["total"] or 0,
        "total_bills": orders.count(),
    })


# =====================================================
# MONTHLY SALES REPORT
# =====================================================

def monthly_sales_report(request):
    today = timezone.localdate()

    month = int(request.GET.get("month", today.month))
    year = int(request.GET.get("year", today.year))

    orders = Order.objects.filter(
        is_closed=True,
        created_at__year=year,
        created_at__month=month
    )

    return render(request, "monthly_sales.html", {
        "orders": orders,
        "month": month,
        "year": year,
        "total_sales": orders.aggregate(total=Sum("total"))["total"] or 0,
        "total_bills": orders.count(),
    })
