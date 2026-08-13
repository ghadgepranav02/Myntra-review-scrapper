import os
def error_message_detail(error, error_detail):
    # Try to get traceback info from the provided error_detail (usually `sys`).
    try:
        _, _, exc_tb = error_detail.exc_info()
    except Exception:
        exc_tb = None

    if exc_tb is None:
        # No active traceback available; return a simpler message.
        return f"Error occurred: {error}"

    file_name = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
    error_message = "Error occurred python script name [{0}] line number [{1}] error message [{2}]".format(
        file_name, exc_tb.tb_lineno, str(error)
    )

    return error_message


class CustomException(Exception):
    def __init__(self, error_message, error_detail):
        """
        :param error_message: error message in string format
        """
        super().__init__(error_message)
        self.error_message = error_message_detail(
            error_message, error_detail=error_detail
        )

    def __str__(self):
        return self.error_message