import logging

from django.core.exceptions import ObjectDoesNotExist
from django.http import Http404

logger = logging.getLogger('django.request')


class MissingObjectAs404Middleware:
    """Data yang dibuka sudah tidak ada (dihapus, link lama, ID diketik salah):
    tampilkan "halaman tidak ditemukan" (404), bukan error 500.

    Banyak view memakai Model.objects.get(...) tanpa penanganan DoesNotExist; middleware ini
    menangani semuanya di satu tempat. Traceback tetap dicatat agar bug sungguhan terlihat di log.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        if isinstance(exception, ObjectDoesNotExist):
            logger.warning('Not Found (data tidak ada): %s', request.path, exc_info=exception)
            raise Http404(str(exception))
        return None
