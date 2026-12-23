import os
import re
import shutil
import time
from collections import deque
from datetime import datetime

from lib.report_output import install_report_output_filter
from lib.ocr_homoglyphs import install_ocr_homoglyphs
from lib.ocr_digits import install_digit_reader
from lib.exposure_retry import ExposureTracker

install_report_output_filter()
install_ocr_homoglyphs()
install_digit_reader()

STALL_OCR_LIMIT = 10  # consecutive wrongly read texts that mean the electronics is stuck
STALL_OCR_LIMIT_RETRY = 30  # same in the repeated run, e.g. missing texts in all of the ~30 languages

STALL_VIDEO_FRAMES = 3000  # display grabs kept in the rolling buffer (stored as small JPEGs)
STALL_VIDEO_PRE_SECONDS = 30  # seconds before the first wrong read that are always in the video
STALL_VIDEO_FPS = 24  # every grab is shown for the time it was really on the display, so the video plays in real time
STALL_VIDEO_MAX_HOLD = 2.0  # a grab is shown at most this long (seconds), the time stamp in the header shows the real time
STALL_REPORT_READS = 30  # wrong reads of the stalled first run that are written into the report (all are in the log)
STALL_VIDEO_DIR = "video_error"  # subfolder of the report directory (or of the working directory without one)
DEVICE_ERROR_DIR = "device_error"  # screenshots of the display when the reset did not bring the oven back
_VIDEO_WIDTH = 640
_HEADER_HEIGHT = 70
_GREEN, _RED, _WHITE = (90, 220, 90), (255, 90, 90), (235, 235, 235)


def _report_link(path, report_dir=None):
    """HTML link to a file for the report. The report and the video_error folder are copied to OneDrive side by
    side, so a link relative to the report works in both places; without a report dir it is an absolute file link."""
    from pathlib import Path

    name = os.path.basename(path)
    if report_dir and os.path.dirname(os.path.abspath(path)) == os.path.abspath(os.path.join(report_dir, STALL_VIDEO_DIR)):
        href = f"{STALL_VIDEO_DIR}/{name}"
    else:
        href = Path(os.path.abspath(path)).as_uri()
    return f'<a href="{href}" target="_blank" title="{path}">{name}</a>'


class DeviceStalled(BaseException):
    """Too many consecutive wrong text reads, the electronics is probably stuck.

    BaseException so the broad `except Exception` blocks in the tests can not swallow it.
    """


class DeviceInError(RuntimeError):
    """The oven did not come back after the reset (no standby clock), so the test could not run."""


def _short_detail(detail):
    """'expected: ... | read: ...' from the TEXT MISMATCH message (the html image of the display is dropped)."""
    detail = re.sub(r"<[^>]*>", "", str(detail))
    match = re.search(r"DOCUMENTATION:\s*(.*?)\s*READ FROM DISPLAY:\s*(.*)", detail, re.S)
    if match:
        detail = f"expected: {match.group(1)} | read: {match.group(2)}"
    return " ".join(detail.split())


class _FrameRecorder:
    """Display grabs of one test, so a failed test can be played back as a video.

    A rolling buffer keeps the latest grabs. At the first stall the grabs from before the first wrong read
    are pinned, so the video still starts while the electronics worked, however long the repeated run is.
    """

    def __init__(self, size, pre):
        self.frames = deque(maxlen=size)
        self.pinned = []
        self.pre = pre
        self.step = ""
        self.grab_hooked = False  # False: the display grabs are not seen, the compared images are recorded
        self._seq = 0
        self._streak_start = None  # time of the first frame of the current run of wrong reads

    def add(self, image):
        try:
            import cv2
            import numpy as np

            image = getattr(image, "image", image)  # LED displays keep the picture in .image
            ok, jpg = cv2.imencode(".jpg", np.asarray(image, dtype=np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
        except Exception:
            return
        if ok:
            self._seq += 1
            self.frames.append({"seq": self._seq, "time": time.time(), "step": self.step, "jpg": jpg.tobytes(),
                                "failed": False, "name": "", "detail": ""})

    def mark(self, failed, name, detail, image=None):
        if not self.grab_hooked and image is not None:
            self.add(image)
        # the compare that follows a grab belongs to the last grabbed display
        if not self.frames:
            return
        frame = self.frames[-1]
        frame["failed"] = frame["failed"] or bool(failed)
        frame["name"] = name
        if detail or not frame["detail"]:
            frame["detail"] = _short_detail(detail)
        if not failed:
            self._streak_start = None
        elif self._streak_start is None:
            self._streak_start = frame["time"]

    def pin(self):
        """Keep the grabs from the `pre` seconds before the wrong reads that stalled the first run."""
        if self.pinned or not self.frames:
            return
        start = (self._streak_start if self._streak_start is not None else self.frames[-1]["time"]) - self.pre
        self.pinned = [frame for frame in self.frames if frame["time"] >= start]

    def all_frames(self):
        last_pinned = self.pinned[-1]["seq"] if self.pinned else 0
        return self.pinned + [frame for frame in self.frames if frame["seq"] > last_pinned]

    def failed_reads(self):
        """(time, step, name, detail) of every wrong text read in the recorded grabs."""
        return [
            (time.strftime("%H:%M:%S", time.localtime(frame["time"])), frame["step"], frame["name"], frame["detail"])
            for frame in self.all_frames() if frame["failed"]
        ]

    @staticmethod
    def _draw_header(canvas, lines):
        import cv2
        import numpy as np

        try:
            from PIL import Image, ImageDraw, ImageFont

            font = ImageFont.truetype("arial.ttf", 15)  # also draws the Greek and Cyrillic texts
            image = Image.fromarray(cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(image)
            for index, (text, color) in enumerate(lines):
                draw.text((6, 3 + index * 22), text[:95], font=font, fill=color)
            return cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2BGR)
        except Exception:
            for index, (text, color) in enumerate(lines):
                ascii_text = text[:95].encode("ascii", "replace").decode()
                cv2.putText(canvas, ascii_text, (6, 18 + index * 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                            color[::-1], 1, cv2.LINE_AA)
            return canvas

    def _compose(self, frame, size):
        import cv2
        import numpy as np

        width, height = size
        canvas = np.zeros((height, width, 3), np.uint8)
        image = cv2.imdecode(np.frombuffer(frame["jpg"], np.uint8), cv2.IMREAD_COLOR)
        if image is not None:
            canvas[_HEADER_HEIGHT:] = cv2.resize(image, (width, height - _HEADER_HEIGHT))
        stamp = time.strftime("%H:%M:%S", time.localtime(frame["time"])) + f".{int(frame['time'] % 1 * 10)}"
        verdict = "FAIL" if frame["failed"] else ("ok" if frame["name"] else "")
        lines = [
            (f"{stamp}  {frame['step']}", _WHITE),
            (f"{verdict}  {frame['name']}".strip(), _RED if frame["failed"] else _GREEN),
            (frame["detail"], _RED if frame["failed"] else _WHITE),
        ]
        return self._draw_header(canvas, lines)

    def save(self, path_base):
        """Write the buffered grabs as a video, returns the path or None."""
        import cv2
        import numpy as np

        frames = self.all_frames()
        if not frames:
            return None
        last = cv2.imdecode(np.frombuffer(frames[-1]["jpg"], np.uint8), cv2.IMREAD_COLOR)
        if last is None:
            return None
        height, width = last.shape[:2]
        video_height = int(round(height * _VIDEO_WIDTH / width / 2)) * 2
        size = (_VIDEO_WIDTH, video_height + _HEADER_HEIGHT)
        writer = None
        for extension, codec in ((".mp4", "mp4v"), (".avi", "MJPG")):
            path = path_base + extension
            writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*codec), STALL_VIDEO_FPS, size)
            if writer.isOpened():
                break
            writer.release()
            writer = None
        if writer is None:
            return None
        try:
            for index, frame in enumerate(frames):
                hold = frames[index + 1]["time"] - frame["time"] if index + 1 < len(frames) else 1.0
                repeat = max(1, int(round(min(hold, STALL_VIDEO_MAX_HOLD) * STALL_VIDEO_FPS)))
                composed = self._compose(frame, size)
                for _ in range(repeat):
                    writer.write(composed)
        finally:
            writer.release()
        if path.endswith(".mp4"):
            _to_browser_mp4(path)
        return path


def _to_browser_mp4(path):
    """Re-encode the OpenCV 'mp4v' (MPEG-4 Part 2) video to H.264, the only mp4 codec browsers play.

    The file stays as it is when ffmpeg is not available or fails.
    """
    import subprocess

    try:
        import imageio_ffmpeg

        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as ex:
        print(f"[STALL] video stays mp4v, browsers can not play it (pip install imageio-ffmpeg): {ex}")
        return
    temp = path + ".h264.mp4"
    command = [ffmpeg, "-y", "-loglevel", "error", "-i", path, "-c:v", "libx264", "-pix_fmt", "yuv420p",
               "-preset", "veryfast", "-crf", "23", "-movflags", "+faststart", temp]
    try:
        subprocess.run(command, check=True, timeout=300, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        os.replace(temp, path)
    except Exception as ex:
        print(f"[STALL] H.264 conversion of the video failed, it stays mp4v: {ex}")
        if os.path.exists(temp):
            os.remove(temp)


class StallGuardMixin:
    """Detect stuck electronics, reset the device and run the test again, but only once.

    The first run is stopped after STALL_OCR_LIMIT consecutive wrong reads. The repeated run goes to
    the end even if the limit is reached again, it is stopped with an error only after
    STALL_OCR_LIMIT_RETRY consecutive wrong reads.

    Put it before the DeviceTestCase base and call `_count_ocr_read` at the end of `compare_text`,
    outside of the subTest (subTest swallows exceptions).
    """

    def _stall_reset_device(self):
        self.device_off()

    # defaults, a test class can override the limits
    _ocr_fail_streak = 0
    _stall_recovery = False
    _stall_retry = False
    stall_ocr_limit = STALL_OCR_LIMIT
    stall_ocr_limit_retry = STALL_OCR_LIMIT_RETRY

    def _count_ocr_read(self, read_failed, text_name="", detail="", image=None):
        recorder = self.__dict__.get("_frame_recorder")
        if recorder is not None:
            recorder.mark(read_failed, str(text_name), detail, image)
        if self._stall_recovery:
            return
        streak = self._ocr_fail_streak + 1 if read_failed else 0
        self._ocr_fail_streak = streak
        retry = self._stall_retry
        limit = self.stall_ocr_limit_retry if retry else self.stall_ocr_limit
        if streak >= limit:
            where = "in the repeated run" if retry else "in the first run"
            raise DeviceStalled(f"{streak} consecutive wrong text reads {where}, last: {text_name}")

    def _start_recording(self):
        """Record every display grab of the test; the hooks are instance attributes, so no test code changes."""
        recorder = self._frame_recorder = _FrameRecorder(STALL_VIDEO_FRAMES, STALL_VIDEO_PRE_SECONDS)
        tracker = self._exposure_tracker = ExposureTracker()
        grab_image = getattr(self, "grab_image", None)
        crop_image = getattr(self, "crop_image", None)
        text_name = getattr(self, "text_name", None)

        if grab_image is not None:
            recorder.grab_hooked = True

            def recorded_grab_image(*args, **kwargs):
                image = grab_image(*args, **kwargs)
                if image is not None:
                    recorder.add(image)
                    tracker.grabbed(image, args, kwargs)
                return image
            self.grab_image = recorded_grab_image

        if crop_image is not None:
            def tracked_crop_image(*args, **kwargs):
                result = crop_image(*args, **kwargs)
                if args:
                    tracker.cropped(args[0], args[1:], kwargs, result)
                return result
            self.crop_image = tracked_crop_image

        if text_name is not None:
            def recorded_text_name(name, *args, **kwargs):
                recorder.step = str(name)
                return text_name(name, *args, **kwargs)
            self.text_name = recorded_text_name

    def _stop_recording(self):
        for name in ("grab_image", "crop_image", "text_name"):
            self.__dict__.pop(name, None)

    def _save_stall_video(self):
        """Save the video into <report dir>/video_error as <class>_<test>_<date>_<time>.mp4, copied to OneDrive like the report."""
        recorder = self.__dict__.get("_frame_recorder")
        if recorder is None:
            return None
        try:
            base = getattr(self, "_report_dir", None) or os.getcwd()
            folder = os.path.join(base, STALL_VIDEO_DIR)
            os.makedirs(folder, exist_ok=True)
            name = re.sub(r"[^\w.-]+", "_",
                          f"{type(self).__name__}_{self._testMethodName}_{datetime.now():%Y-%m-%d_%H-%M-%S}")
            path = recorder.save(os.path.join(folder, name))
        except Exception as ex:
            print(f"[STALL] could not save the video: {ex}")
            return None
        if path:
            print(f"[STALL] video of the failed test: {path}")
            onedrive_dir = getattr(self, "_onedrive_dir", None)
            if onedrive_dir:
                try:
                    od_folder = os.path.join(onedrive_dir, STALL_VIDEO_DIR)
                    os.makedirs(od_folder, exist_ok=True)
                    shutil.copy2(path, os.path.join(od_folder, os.path.basename(path)))
                except Exception as ex:
                    print(f"[STALL] OneDrive copy of the video failed: {ex}")
        return path

    def _save_stall_log(self, video_path, stall, reads):
        """Text file with the stall and every wrong read of the first run, next to the video (copied to OneDrive)."""
        if not video_path:
            return None
        path = os.path.splitext(video_path)[0] + ".txt"
        lines = [f"{type(self).__name__}.{self._testMethodName}", str(stall), f"video: {video_path}", ""]
        lines += [f"{when} {step} | {name} | {detail}" for when, step, name, detail in reads]
        try:
            with open(path, "w", encoding="utf-8") as file:
                file.write("\n".join(lines) + "\n")
        except Exception as ex:
            print(f"[STALL] could not save the log: {ex}")
            return None
        onedrive_dir = getattr(self, "_onedrive_dir", None)
        if onedrive_dir:
            try:
                shutil.copy2(path, os.path.join(onedrive_dir, STALL_VIDEO_DIR, os.path.basename(path)))
            except Exception as ex:
                print(f"[STALL] OneDrive copy of the log failed: {ex}")
        return path

    def _report_snapshot(self):
        # lengths of the report lists, HtmlTestResult stores every subTest in these lists
        result = self._outcome.result
        return {
            name: len(getattr(result, name))
            for name in ("successes", "failures", "errors", "subtests", "skipped",
                         "expectedFailures", "unexpectedSuccesses")
            if hasattr(result, name)
        }

    def _report_rollback(self, snapshot):
        # drop everything the stalled attempt wrote to the report
        result = self._outcome.result
        for name, length in snapshot.items():
            del getattr(result, name)[length:]
        self._outcome.success = True

    def _callTestMethod(self, method):
        self._ocr_fail_streak = 0
        self._stall_recovery = False
        self._stall_retry = False
        snapshot = self._report_snapshot()
        self._start_recording()
        # the runner's Pause button: close the connections to the oven so another computer can connect,
        # open them again when the run goes on (tester.helpers.pause)
        try:
            from tester.helpers import pause

            pause.set_hooks(self._pause_disconnect, self._pause_reconnect)
        except Exception:
            pause = None
        try:
            self._run_with_stall_retry(method, snapshot)
        finally:
            self._stop_recording()
            if pause is not None:
                pause.set_hooks(None, None)

    def _pause_disconnect(self):
        """Pause: close the display, DUT and DAS connections (the services accept one client)."""
        tester = getattr(self, "tester", None)
        if tester is None:
            return
        print("[PAUSE] disconnecting from the oven services (display, DUT, DAS)")
        for name, step in (
            ("display", lambda: tester.device.display[0].disconnect()),
            ("device", lambda: tester.device.disconnect()),
            ("das", lambda: tester.das.disconnect()),
        ):
            try:
                step()
            except Exception as ex:
                print(f"[PAUSE] disconnect of {name}: {ex}")

    def _pause_reconnect(self):
        """Resume: connect again (DAS, DUT services, display, walker) like after a device reset."""
        reconnect = getattr(self, "_reconnect_device", None)
        if reconnect is not None:
            print("[PAUSE] reconnecting to the oven services")
            reconnect()
            return
        # test classes without their own _reconnect_device: the same steps with the tester
        tester = getattr(self, "tester", None)
        config_root = os.environ.get("TEST_CONF_DIR")
        if tester is None or not config_root:
            print("[PAUSE] can not reconnect (no tester or TEST_CONF_DIR), the test goes on without connections")
            return
        print("[PAUSE] reconnecting to the oven services")
        tester._set_up_das(config_root)
        tester._create_new_device()
        tester._set_up_device(config_root)
        tester._set_up_walker()
        self.t = tester
        self.w = tester.walker
        self.device = tester.device
        self.executor = tester.executor
        try:
            tester.device.display[0].connect()
        except Exception as ex:
            print(f"[PAUSE] display connect: {ex}")

    def _device_screenshot(self):
        """(path, html) of the whole display grabbed now, to see what the oven showed; (None, '') when it fails."""
        try:
            import numpy as np
            from PIL import Image

            image = np.asarray(self.grab_image(set_exposure=-5))
            base = getattr(self, "_report_dir", None) or os.getcwd()
            folder = os.path.join(base, DEVICE_ERROR_DIR)
            os.makedirs(folder, exist_ok=True)
            name = re.sub(r"[^\w.-]+", "_",
                          f"{type(self).__name__}_{self._testMethodName}_{datetime.now():%Y-%m-%d_%H-%M-%S}")
            path = os.path.join(folder, name + ".png")
            Image.fromarray(image).save(path)
        except Exception as ex:
            print(f"[DEVICE ERROR] could not grab the display: {ex}")
            return None, ""
        html = ""
        try:
            from tester.helpers.unittest_addons import numpy_array2html_image

            html = numpy_array2html_image(image)
        except Exception as ex:
            print(f"[DEVICE ERROR] could not embed the screenshot: {ex}")
        onedrive_dir = getattr(self, "_onedrive_dir", None)
        if onedrive_dir:
            try:
                od_folder = os.path.join(onedrive_dir, DEVICE_ERROR_DIR)
                os.makedirs(od_folder, exist_ok=True)
                shutil.copy2(path, os.path.join(od_folder, os.path.basename(path)))
            except Exception as ex:
                print(f"[DEVICE ERROR] OneDrive copy of the screenshot failed: {ex}")
        return path, html

    def _device_error(self, reason):
        """The reset did not bring the oven back (no standby clock): the electronics is in error and the test did
        not really run. The report gets one clear error with the screenshot, the remaining tests of the class
        are skipped (setUp skips a class with `_setup_error`)."""
        path, html = self._device_screenshot()
        video = self._save_stall_video()
        short = f"Device in error: {reason}; the test was not executed"
        print(f"[DEVICE ERROR] {short}")
        details = [short]
        if path:
            details.append(f"Screenshot of the display: {path}")
        if video:
            details.append(f"Video of the failed test: {_report_link(video, getattr(self, '_report_dir', None))}")
        if html:
            details.append(html)
        type(self)._setup_error = DeviceInError(short)
        return DeviceInError("\n".join(details))

    def _run_with_stall_retry(self, method, snapshot):
        recorder = self._frame_recorder
        try:
            super()._callTestMethod(method)
        except DeviceStalled as ex:
            print(f"[STALL] {ex} -> device reset and repeat the test once")
            recorder.pin()  # the grabs from before the first wrong read stay in the video
            first_run_video = self._save_stall_video()  # what the oven showed before the reset
            first_run_reads = recorder.failed_reads()
            first_run_log = self._save_stall_log(first_run_video, ex, first_run_reads)
            self._report_rollback(snapshot)  # the stalled attempt is not shown in the report
            recorder.step = "STALL: device reset"
            self._stall_recovery = True  # compare_text inside the reset must not count
            try:
                self._stall_reset_device()
            except Exception as reset_error:
                raise self._device_error(reset_error) from reset_error
            finally:
                self._stall_recovery = False
            self._ocr_fail_streak = 0
            self._stall_retry = True  # the repeated run is stopped only by STALL_OCR_LIMIT_RETRY
            recorder.step = "repeated run after the reset"
            # the stalled attempt was removed from the report: leave a passing note that it happened
            report_dir = getattr(self, "_report_dir", None)
            video_note = f"; video of the first run: {_report_link(first_run_video, report_dir)}" if first_run_video else ""
            log_note = f"; log: {_report_link(first_run_log, report_dir)}" if first_run_log else ""
            with self.subTest(msg=f"STALL: {ex}; device reset, the test is repeated{video_note}{log_note}"):
                pass
            # every wrong read of the first run stays in the report as a passing note, so it can be checked
            for when, step, name, detail in first_run_reads[:STALL_REPORT_READS]:
                with self.subTest(msg=f"STALL first run {when} {step} | {name} | {detail}"[:600]):
                    pass
            if len(first_run_reads) > STALL_REPORT_READS:
                with self.subTest(msg=f"STALL first run: {len(first_run_reads) - STALL_REPORT_READS} more wrong "
                                      f"reads are in the log"):
                    pass
            try:
                super()._callTestMethod(method)
            except DeviceStalled as final:
                # the video starts in the first run, while the electronics still worked
                path = self._save_stall_video()
                if path:
                    link = _report_link(path, getattr(self, "_report_dir", None))
                    final.args = (f"{final}\nVideo of the failed test: {link}",)
                raise
