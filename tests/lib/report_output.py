"""Keep print output out of HTML reports while retaining tester logging.

Two layers, so it works with different versions of the tester: the stream that buffers the output of a test
does not keep anything, and the saved output of the result object is emptied before the report is rendered.
The output still goes to the terminal and the tester log, only the report does not get it.
"""
from functools import wraps

from tester.helpers.unittest_addons import result


def _make_log_stream(base):
    class _ReportLogStream(base):
        _report_filtered = True

        def write(self, text):
            written = super().write(text)
            self.seek(0)
            self.truncate()
            return written

    return _ReportLogStream


def _without_output(save_output_data):
    @wraps(save_output_data)
    def _save_output_data(self, *args, **kwargs):
        value = save_output_data(self, *args, **kwargs)
        self._stdout_data = ""
        self._stderr_data = ""
        return value

    _save_output_data._report_filtered = True
    return _save_output_data


def install_report_output_filter():
    stream = getattr(result, "TeeStringIO", None)
    if stream is not None and not getattr(stream, "_report_filtered", False):
        result.TeeStringIO = _make_log_stream(stream)
    for value in list(vars(result).values()):
        save = vars(value).get("_save_output_data") if isinstance(value, type) else None
        if save is not None and not getattr(save, "_report_filtered", False):
            value._save_output_data = _without_output(save)
