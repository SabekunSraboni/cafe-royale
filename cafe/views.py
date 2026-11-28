import os
import re
from PIL import Image
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from .models import CafeTable, MenuItem, CoffeeOrder, OfferEvent, CustomerReview


COFFEE_PRICES = {
    'Espresso': 220,
    'Latte': 320,
    'Cappuccino': 300,
    'Americano': 250,
}

MILK_PRICES = {
    'Regular': 0,
    'Oat': 60,
    'Almond': 70,
    'None': 0,
}

FLAVOR_PRICES = {
    'None': 0,
    'Caramel': 40,
    'Vanilla': 40,
    'Hazelnut': 50,
}


def calculate_order_bill(coffee, milk, flavor, snacks_text):
    base_price = COFFEE_PRICES.get(coffee, 250)
    milk_price = MILK_PRICES.get(milk, 0)
    flavor_price = FLAVOR_PRICES.get(flavor, 0)

    snacks_price = 0
    if snacks_text and snacks_text != "No Snacks":
        match = re.search(r'৳\s*([\d,]+)', snacks_text)
        if match:
            snacks_price = int(match.group(1).replace(',', ''))

    total = base_price + milk_price + flavor_price + snacks_price
    return {
        'base_price': base_price,
        'milk_price': milk_price,
        'flavor_price': flavor_price,
        'snacks_price': snacks_price,
        'total_price': total,
    }


def make_bean_transparent(src_path, dest_path):
    try:
        img = Image.open(src_path).convert("RGBA")
        datas = img.getdata()
        new_data = []
        for item in datas:
            if item[0] > 225 and item[1] > 225 and item[2] > 225:
                new_data.append((255, 255, 255, 0))
            else:
                new_data.append(item)
        img.putdata(new_data)
        img.save(dest_path, "PNG")
        return True
    except Exception:
        return False


def ensure_default_tables():
    if not CafeTable.objects.exists():
        CafeTable.objects.create(table_number="01 (Window Side)", seats=2)
        CafeTable.objects.create(table_number="02 (Royal Lounge)", seats=4)
        CafeTable.objects.create(table_number="03 (Garden Patio)", seats=4)
        CafeTable.objects.create(table_number="04 (VIP Booth)", seats=6)


def home(request):
    ensure_default_tables()

    tables = CafeTable.objects.all()
    menu_items = MenuItem.objects.all()
    offers = OfferEvent.objects.all()
    reviews = CustomerReview.objects.all().order_by('-created_at')[:6]
    message = ""
    reward_unlocked = False
    user_stars = 0
    receipt_data = None

    if request.user.is_authenticated:
        user_stars = CoffeeOrder.objects.filter(user=request.user, is_redeemed=False).count()

    hero_banner_url = None
    card_latte_url = None
    coffee_bean_url = None
    menu_poster_url = None
    media_path = settings.MEDIA_ROOT

    if os.path.exists(media_path):
        all_media = [
            f for f in os.listdir(media_path)
            if os.path.isfile(os.path.join(media_path, f))
               and f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp'))
               and f != 'clean_bean_transparent.png'
        ]

        poster_files = [f for f in all_media if 'moura' in f.lower() or 'menu' in f.lower()]
        if poster_files:
            poster_files.sort(key=lambda x: os.path.getmtime(os.path.join(media_path, x)), reverse=True)
            menu_poster_url = settings.MEDIA_URL + poster_files[0]

        excluded_files = set(poster_files)
        raw_files = [f for f in all_media if f not in excluded_files]
        raw_files.sort(key=lambda x: os.path.getmtime(os.path.join(media_path, x)), reverse=True)

        if not menu_poster_url and len(raw_files) >= 4:
            menu_poster_url = settings.MEDIA_URL + raw_files[0]
            raw_files = raw_files[1:]

        if len(raw_files) >= 1:
            latest_bean_path = os.path.join(media_path, raw_files[0])
            clean_bean_path = os.path.join(media_path, 'clean_bean_transparent.png')
            if make_bean_transparent(latest_bean_path, clean_bean_path):
                coffee_bean_url = settings.MEDIA_URL + 'clean_bean_transparent.png'
            else:
                coffee_bean_url = settings.MEDIA_URL + raw_files[0]

        if len(raw_files) >= 2:
            hero_banner_url = settings.MEDIA_URL + raw_files[1]
        if len(raw_files) >= 3:
            card_latte_url = settings.MEDIA_URL + raw_files[2]
        elif len(raw_files) == 2:
            card_latte_url = hero_banner_url

    if request.method == "POST":
        if not request.user.is_authenticated:
            return redirect('/auth/?next=/#menu')

        name = request.user.first_name or request.user.username
        order_source = request.POST.get('order_source', 'studio')

        # নতুন রিভিউ সাবমিট করলে
        if order_source == 'review':
            rating = int(request.POST.get('rating', 5))
            comment = request.POST.get('comment', '').strip()
            if comment:
                CustomerReview.objects.create(
                    user=request.user,
                    customer_name=name,
                    rating=max(1, min(5, rating)),
                    comment=comment
                )
                message = f"Thank you {name}! Your {rating}-Star Royal Review has been published."

        # ১. স্লাইড-আউট কার্ট থেকে অর্ডার (bKash / Nagad / Cash সহ)
        elif order_source == 'cart':
            table_id = request.POST.get('cart_table')
            cart_summary = request.POST.get('cart_items_summary', 'Bakery Selection')
            cart_total = request.POST.get('cart_total_amount', '0')
            pay_method = request.POST.get('payment_method', 'Cash')
            trx_id = request.POST.get('transaction_id', '').strip()
            selected_table = CafeTable.objects.filter(id=table_id).first()

            order = CoffeeOrder.objects.create(
                user=request.user,
                customer_name=name,
                table=selected_table,
                coffee_type="Royal Cart Order",
                milk_type="N/A",
                flavor="None",
                snacks=cart_summary,
                payment_method=pay_method,
                transaction_id=trx_id
            )
            user_stars = CoffeeOrder.objects.filter(user=request.user, is_redeemed=False).count()
            table_label = selected_table.table_number if selected_table else "Selected Table"

            if user_stars >= 5:
                reward_unlocked = True
                message = f"🎉 CONGRATULATIONS {name.upper()}! You reached 5/5 Royal Stars ★! Go to 'My Stars ★' to claim your FREE Signature Coffee."
            else:
                stars_left = 5 - user_stars
                message = f"Royal Cart Order Confirmed ({pay_method}) for {name} at Table {table_label}! Total: ৳{cart_total} • Stars: {user_stars}/5 ★ ({stars_left} more left)."

            receipt_data = {
                'order_id': f"CR-{order.id:04d}",
                'customer_name': name,
                'table': table_label,
                'coffee': "Royal Cart Selection",
                'milk': "Included",
                'flavor': "Standard",
                'snacks': cart_summary,
                'payment_method': pay_method,
                'transaction_id': trx_id,
                'base_price': 0,
                'milk_price': 0,
                'flavor_price': 0,
                'snacks_price': cart_total,
                'total_price': cart_total,
                'created_at': order.created_at,
                'is_free_milestone': reward_unlocked,
            }

        # ২. ৩ডি কফি স্টুডিও থেকে অর্ডার (bKash / Nagad / Cash সহ)
        else:
            table_id = request.POST.get('table')
            coffee = request.POST.get('coffee_type')
            milk = request.POST.get('milk_type')
            flavor = request.POST.get('flavor')
            snacks = request.POST.get('snacks')
            pay_method = request.POST.get('payment_method', 'Cash')
            trx_id = request.POST.get('transaction_id', '').strip()

            selected_table = CafeTable.objects.filter(id=table_id).first()

            order = CoffeeOrder.objects.create(
                user=request.user,
                customer_name=name,
                table=selected_table,
                coffee_type=coffee,
                milk_type=milk,
                flavor=flavor,
                snacks=snacks,
                payment_method=pay_method,
                transaction_id=trx_id
            )
            user_stars = CoffeeOrder.objects.filter(user=request.user, is_redeemed=False).count()
            table_label = selected_table.table_number if selected_table else "Selected Table"
            bill = calculate_order_bill(coffee, milk, flavor, snacks)

            if user_stars >= 5:
                reward_unlocked = True
                message = f"🎉 CONGRATULATIONS {name.upper()}! You reached 5/5 Royal Stars ★! Go to 'My Stars ★' to claim your FREE Coffee."
            else:
                stars_left = 5 - user_stars
                message = f"Order Confirmed ({pay_method}) for {name} at Table {table_label}! Total Bill: ৳{bill['total_price']} • Stars: {user_stars}/5 ★ ({stars_left} more left)."

            receipt_data = {
                'order_id': f"CR-{order.id:04d}",
                'customer_name': name,
                'table': table_label,
                'coffee': coffee,
                'milk': milk,
                'flavor': flavor,
                'snacks': snacks,
                'payment_method': pay_method,
                'transaction_id': trx_id,
                'created_at': order.created_at,
                'is_free_milestone': reward_unlocked,
                **bill,
            }

    return render(request, 'index.html', {
        'tables': tables,
        'menu_items': menu_items,
        'offers': offers,
        'reviews': reviews,
        'message': message,
        'reward_unlocked': reward_unlocked,
        'user_stars': user_stars,
        'hero_banner_url': hero_banner_url,
        'card_latte_url': card_latte_url,
        'coffee_bean_url': coffee_bean_url,
        'menu_poster_url': menu_poster_url,
        'receipt_data': receipt_data,
    })


def book_table(request):
    ensure_default_tables()
    tables = CafeTable.objects.all().order_by('table_number')
    booking_message = ""
    booked_table = None

    if request.method == "POST":
        table_id = request.POST.get('table_id')
        guest_name = request.POST.get('guest_name', '').strip()
        booking_time = request.POST.get('booking_time', '7:30 PM')
        special_note = request.POST.get('special_note', '').strip()

        if request.user.is_authenticated and not guest_name:
            guest_name = request.user.first_name or request.user.username

        selected_table = get_object_or_404(CafeTable, id=table_id)
        if not selected_table.is_occupied:
            selected_table.is_occupied = True
            selected_table.save()
            booked_table = selected_table
            note_text = f" • Note: {special_note}" if special_note else ""
            booking_message = f"Royal Reservation Confirmed for {guest_name or 'Guest'} at Table {selected_table.table_number} ({selected_table.seats} Seats) for {booking_time}{note_text}."

    return render(request, 'book_table.html', {
        'tables': tables,
        'booking_message': booking_message,
        'booked_table': booked_table,
    })


# ১. শুধুমাত্র সাধারণ কাস্টমারদের লগইন ও রেজিস্ট্রেশন (/auth/)
def member_auth(request):
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect('desk_manager')
        return redirect('order_tracker')

    error = ""
    mode = request.GET.get('mode', 'login')

    if request.method == "POST":
        action = request.POST.get('action')
        username = request.POST.get('username', '').strip().lower()
        password = request.POST.get('password', '').strip()

        if action == 'register':
            full_name = request.POST.get('full_name', '').strip()
            if User.objects.filter(username=username).exists():
                error = "This username is already taken. Please choose another."
                mode = 'register'
            elif len(password) < 4:
                error = "Password must be at least 4 characters long."
                mode = 'register'
            else:
                user = User.objects.create_user(username=username, password=password, first_name=full_name or username)
                login(request, user)
                return redirect(request.GET.get('next', 'home'))
        else:
            user = authenticate(request, username=username, password=password)
            if user is not None:
                if user.is_staff:
                    error = "Staff & Desk Managers must sign in through the Official Staff Portal."
                else:
                    login(request, user)
                    return redirect(request.GET.get('next', 'order_tracker'))
            else:
                error = "Invalid customer username or password."

    return render(request, 'auth.html', {'error': error, 'mode': mode})


# ২. শুধুমাত্র ডেস্ক ম্যানেজার ও স্টাফদের আলাদা লগইন (/staff-login/)
def staff_login_view(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('desk_manager')

    error = ""
    if request.method == "POST":
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        user = authenticate(request, username=username, password=password)

        if user is not None and user.is_staff:
            login(request, user)
            return redirect('desk_manager')
        elif user is not None and not user.is_staff:
            error = "Access Denied: This portal is strictly for authorized Desk Managers & Staff."
        else:
            error = "Invalid Staff ID or Password."

    return render(request, 'staff_login.html', {'error': error})


def member_logout(request):
    was_staff = request.user.is_authenticated and request.user.is_staff
    logout(request)
    if was_staff:
        return redirect('staff_login')
    return redirect('home')


@login_required(login_url='/auth/')
def order_tracker(request):
    claim_message = ""

    if request.method == "POST" and request.POST.get('action') == 'claim_reward':
        active_orders = CoffeeOrder.objects.filter(user=request.user, is_redeemed=False)
        if active_orders.count() >= 5:
            ids_to_redeem = list(active_orders.values_list('id', flat=True)[:5])
            CoffeeOrder.objects.filter(id__in=ids_to_redeem).update(is_redeemed=True)
            claim_message = "✅ Free Coffee Done! Your 5 Royal Stars ★ have been redeemed and your star status is back to normal (0/5 ★)."

    user_orders = CoffeeOrder.objects.filter(user=request.user).order_by('-created_at')
    active_stars = CoffeeOrder.objects.filter(user=request.user, is_redeemed=False).count()
    redeemed_orders_count = CoffeeOrder.objects.filter(user=request.user, is_redeemed=True).count()
    unlocked_free_coffees = redeemed_orders_count // 5
    progress_percent = min((active_stars / 5) * 100, 100)
    can_claim = active_stars >= 5

    return render(request, 'orders.html', {
        'orders': user_orders,
        'member_name': request.user.first_name or request.user.username,
        'total_stars': active_stars,
        'current_cycle_stars': active_stars,
        'unlocked_free_coffees': unlocked_free_coffees,
        'progress_percent': int(progress_percent),
        'can_claim': can_claim,
        'claim_message': claim_message,
    })


# ৩. কাস্টমার ও স্ক্রিন ডিসপ্লের জন্য Read-Only Live Status Board
def barista_dashboard(request):
    orders = CoffeeOrder.objects.all().order_by('-created_at')

    brewing_count = orders.filter(status='Brewing').count()
    ready_count = orders.filter(status='Ready').count()
    completed_count = orders.filter(status='Completed').count()

    return render(request, 'barista.html', {
        'orders': orders,
        'brewing_count': brewing_count,
        'ready_count': ready_count,
        'completed_count': completed_count,
    })


# ৪. শুধুমাত্র ডেস্ক ম্যানেজার / স্টাফদের জন্য কন্ট্রোল ড্যাশবোর্ড (/desk-manager/)
@staff_member_required(login_url='/staff-login/')
def desk_manager_dashboard(request):
    if request.method == "POST":
        action = request.POST.get('action')
        if action == 'update_status':
            order_id = request.POST.get('order_id')
            new_status = request.POST.get('status')
            order = get_object_or_404(CoffeeOrder, id=order_id)
            order.status = new_status
            order.save()
        elif action == 'toggle_table':
            table_id = request.POST.get('table_id')
            table = get_object_or_404(CafeTable, id=table_id)
            table.is_occupied = not table.is_occupied
            table.save()
        return redirect('desk_manager')

    orders = CoffeeOrder.objects.all().order_by('-created_at')
    tables = CafeTable.objects.all().order_by('table_number')

    return render(request, 'desk_manager.html', {
        'orders': orders,
        'tables': tables,
        'brewing_count': orders.filter(status='Brewing').count(),
        'ready_count': orders.filter(status='Ready').count(),
        'completed_count': orders.filter(status='Completed').count(),
    })


def admin_stats_context(request):
    if not request.path.startswith('/admin/'):
        return {}
    return {
        'total_orders_count': CoffeeOrder.objects.count(),
        'brewing_orders_count': CoffeeOrder.objects.filter(status='Brewing').count(),
        'available_tables_count': CafeTable.objects.filter(is_occupied=False).count(),
        'total_tables_count': CafeTable.objects.count(),
        'menu_items_count': MenuItem.objects.count(),
    }