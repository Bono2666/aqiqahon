from datetime import timedelta
from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from .forms import LoginForm
from django.views.decorators.cache import cache_control


def _auto_schedule_confirmed_orders(user):
    from apps.models import Order, AreaUser

    three_months_ago = timezone.now() - timedelta(days=90)
    area_ids = AreaUser.objects.filter(user=user).values_list('area_id', flat=True)

    unscheduled_orders = Order.objects.filter(
        order_status='CONFIRMED',
        schedule_status='UNSCHEDULED',
        delivery_date__gte=three_months_ago,
        regional_id__in=area_ids,
    )

    return unscheduled_orders.count()


def _next_url(request):
    """Tujuan setelah login (?next=), hanya ke situs ini sendiri."""
    target = request.GET.get('next') or ''
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()},
                                                   require_https=request.is_secure()):
        return target
    return 'home'


@cache_control(no_cache=True, must_revalidate=True, no_store=True)
def login_view(request):
    if request.method != "POST" and request.user.is_authenticated:
        # Sudah login (mis. tombol Back ke halaman login): langsung ke aplikasi.
        return redirect(_next_url(request))

    form = LoginForm(request.POST or None)

    msg = None

    if request.method == "POST":

        if form.is_valid():
            user_id = form.cleaned_data.get("user_id")
            password = form.cleaned_data.get("password")
            user = authenticate(user_id=user_id, password=password)
            if user is not None:
                login(request, user)
                _auto_schedule_confirmed_orders(user)
                return redirect(_next_url(request))
            else:
                msg = 'Invalid User ID/Password'
        else:
            msg = 'Error validating the form.'

    return render(request, "accounts/login.html", {"form": form, "msg": msg})


def forbidden_view(request):
    return render(request, "home/forbidden.html")


def csrf_failure(request, reason=''):
    """Pengganti halaman "403 Forbidden" bawaan saat token CSRF tidak cocok/kedaluwarsa
    (tombol diklik dua kali, tombol Back, atau halaman terlalu lama terbuka).
    Permintaan tidak diproses; pengguna diarahkan kembali dengan wajar."""
    if request.path == reverse('login'):
        if request.user.is_authenticated:
            # Login pertama sudah berhasil; kiriman kedua cukup diteruskan.
            return redirect(_next_url(request))
        form = LoginForm()
        msg = 'Halaman login sudah kedaluwarsa. Silakan login kembali.'
        response = render(request, "accounts/login.html", {"form": form, "msg": msg})
        response['Cache-Control'] = 'no-cache, must-revalidate, no-store'
        return response

    messages.warning(request, 'Halaman sudah kedaluwarsa (terlalu lama terbuka atau tombol ditekan dua kali), '
                              'sehingga data belum tersimpan. Silakan periksa lalu simpan ulang.')
    referer = request.META.get('HTTP_REFERER', '')
    if referer and url_has_allowed_host_and_scheme(referer, allowed_hosts={request.get_host()},
                                                   require_https=request.is_secure()):
        return redirect(referer)
    return redirect('home' if request.user.is_authenticated else 'login')
