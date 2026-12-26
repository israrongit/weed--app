"""Tests for the diary (log) and the friendly error page (lesson 29).

caplog is a built-in pytest fixture: it catches every log line written during the test.
"""

import logging

import app as web_app
from test_web import upload


def test_upload_and_wrong_password_are_written_to_the_log(client, logged_out_client, photo, caplog):
    caplog.set_level(logging.INFO)

    upload(client, photo)
    logged_out_client.post("/login", data={"password": "secret-guess-42"})

    text = caplog.text
    assert "Upload 'field.png' as" in text
    assert "Wrong password from" in text
    assert "secret-guess-42" not in text                 # a typed password must NEVER be logged


def test_a_crash_shows_a_friendly_page_and_the_details_go_to_the_log(client, photo, monkeypatch, caplog):
    def broken_detector(*args, **kwargs):
        raise RuntimeError("pretend the detector broke")
    monkeypatch.setattr(web_app.weed_detector, "detect", broken_detector)   # make it crash on purpose

    with open(photo, "rb") as f:
        response = client.post("/", data={"photo": (f, "field.png")}, content_type="multipart/form-data")

    assert response.status_code == 500                    # 500 = "the server had a problem"
    assert "Sorry, something went wrong" in response.data.decode()
    assert "pretend the detector broke" in caplog.text    # the real reason is in the log...
    assert "pretend the detector broke" not in response.data.decode()   # ...but not shown to visitors


def test_set_up_logging_writes_lines_to_the_file(tmp_path):
    log_file = tmp_path / "logs" / "app.log"
    handlers = web_app.set_up_logging(log_file)
    try:
        web_app.log.info("hello diary")
    finally:
        for handler in handlers:                          # undo, so other tests don't write to this file
            logging.getLogger().removeHandler(handler)
            handler.close()

    line = log_file.read_text(encoding="utf-8").strip()
    assert line.endswith("INFO    hello diary")           # time first, then level, then the text
