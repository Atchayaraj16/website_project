"""Custom DRF exception handler so internal errors never leak to clients."""
import logging

from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is not None:
        response.data = {
            'success': False,
            'error': response.data,
        }
        return response

    # Unhandled exception: log it server-side, return a generic message.
    logger.exception("Unhandled exception in API view: %s", exc)
    return Response(
        {'success': False, 'error': 'An unexpected server error occurred.'},
        status=500,
    )
