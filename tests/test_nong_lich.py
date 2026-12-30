"""Offline tests for nong_lich_emailer.py (no network, no email)."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from datetime import date
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import am_lich  # noqa: E402
import nong_lich_emailer as bot  # noqa: E402

SAMPLE = os.path.join(HERE, "fixtures", "open_meteo.json")


def sample_weather():
    with open(SAMPLE, encoding="utf-8") as f:
        return bot.parse_weather(json.load(f))


class LunarTest(unittest.TestCase):
    def test_tet_dates(self):
        for d in (date(2025, 1, 29), date(2026, 2, 17), date(2027, 2, 6)):
            info = bot.lunar_info(d)
            self.assertEqual((info["day"], info["month"], info["leap"]), (1, 1, False), d)
            self.assertIn("Tết Nguyên đán (mùng 1)", info["events"])

    def test_today_text(self):
        info = bot.lunar_info(date(2026, 12, 28))
        self.assertEqual(info["text"], "20 tháng Mười một năm Bính Ngọ")
        self.assertEqual(info["short"], "20/11")
        self.assertEqual(info["can_chi_year"], "Bính Ngọ")

    def test_year_names(self):
        self.assertEqual(bot.lunar_info(date(2027, 3, 1))["can_chi_year"], "Đinh Mùi")


class TermTest(unittest.TestCase):
    # Ngày bắt đầu tiết khí năm 2026 theo giờ Việt Nam.
    STARTS_2026 = {
        date(2026, 1, 5): "Tiểu hàn", date(2026, 2, 4): "Lập xuân", date(2026, 3, 5): "Kinh trập",
        date(2026, 3, 20): "Xuân phân", date(2026, 6, 21): "Hạ chí", date(2026, 8, 7): "Lập thu",
        date(2026, 9, 23): "Thu phân", date(2026, 12, 22): "Đông chí",
    }

    def test_known_starts(self):
        for d, name in self.STARTS_2026.items():
            term = bot.term_info(d)
            self.assertTrue(term["starts_today"], d)
            self.assertEqual(term["name"], name, d)
            self.assertEqual(term["day_in_term"], 1)

    def test_inside_a_term(self):
        term = bot.term_info(date(2026, 12, 28))
        self.assertEqual(term["name"], "Đông chí")
        self.assertFalse(term["starts_today"])
        self.assertEqual(term["start"], date(2026, 12, 22))
        self.assertEqual(term["day_in_term"], 7)
        self.assertEqual(term["next_name"], "Tiểu hàn")
        self.assertEqual(term["next_start"], date(2027, 1, 5))
        self.assertEqual(term["days_to_next"], 8)

    def test_24_terms_a_year(self):
        names = [bot.term_info(date(2026, 1, 1))["name"]]
        d = date(2026, 1, 1)
        seen = 0
        while d.year == 2026:
            if bot.term_info(d)["starts_today"]:
                seen += 1
            d = date.fromordinal(d.toordinal() + 1)
        self.assertEqual(seen, 24)
        self.assertEqual(len(bot.TIET_KHI_NOTE), 24)
        self.assertEqual(names, ["Đông chí"])


class WeatherTest(unittest.TestCase):
    def test_parse_sample(self):
        w = sample_weather()
        self.assertEqual(len(w["days"]), 3)
        today = w["days"][0]
        self.assertEqual(today["date"], date(2026, 12, 28))
        self.assertEqual(today["tmin"], 12.1)
        self.assertEqual(today["sunrise"], "06:33")
        self.assertEqual(w["current"]["temp"], 13.4)

    def test_empty_answer_raises(self):
        with self.assertRaises(ValueError):
            bot.parse_weather({"daily": {}})

    def test_weather_text(self):
        self.assertEqual(bot.weather_text(61), "Mưa nhỏ")
        self.assertEqual(bot.weather_text(95.0), "Dông")
        self.assertEqual(bot.weather_text(None), "Không rõ")
        self.assertIn("42", bot.weather_text(42))

    def test_advice(self):
        cold = bot.advice({"tmax": 12, "tmin": 9})
        self.assertTrue(cold[0].startswith("Rét hại"))
        self.assertTrue(bot.advice({"tmax": 17, "tmin": 12})[0].startswith("Rét đậm"))
        self.assertTrue(any("Nắng nóng" in t for t in bot.advice({"tmax": 37, "tmin": 28, "uv": 11})))
        self.assertTrue(any("UV" in t for t in bot.advice({"tmax": 37, "tmin": 28, "uv": 11})))
        self.assertTrue(any("ô" in t for t in bot.advice({"tmax": 30, "tmin": 25, "rain_prob": 80})))
        self.assertEqual(bot.advice({"tmax": 28, "tmin": 22, "rain_prob": 10}), [])

    def test_fetch_uses_one_call(self):
        with open(SAMPLE, encoding="utf-8") as f:
            payload = json.load(f)
        resp = mock.Mock()
        resp.json.return_value = payload
        with mock.patch.object(bot.botkit, "http_get", return_value=resp) as get:
            w = bot.fetch_weather(bot.settings({}))
        self.assertEqual(get.call_count, 1)
        params = get.call_args.kwargs["params"]
        self.assertEqual((params["latitude"], params["longitude"]), (21.0285, 105.8542))
        self.assertEqual(params["timezone"], "Asia/Ho_Chi_Minh")
        self.assertEqual(len(w["days"]), 3)


class SettingsTest(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(bot.settings({}), {"city": "Hà Nội", "lat": 21.0285, "lon": 105.8542})

    def test_override(self):
        cfg = bot.settings({"CITY_NAME": "Huế", "LATITUDE": "16.46", "LONGITUDE": "107.59"})
        self.assertEqual(cfg, {"city": "Huế", "lat": 16.46, "lon": 107.59})
        self.assertEqual(bot.settings({"LATITUDE": "abc"})["lat"], 21.0285)


class EmailTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.old = os.getcwd()
        os.chdir(self.tmp)

    def tearDown(self):
        os.chdir(self.old)
        shutil.rmtree(self.tmp)

    def test_compose_sample(self):
        subject, text, html_body = bot.compose(date(2026, 12, 28), bot.settings({}), sample_weather())
        self.assertEqual(subject, "Nông lịch 28/12 · 20/11 âm · Đông chí · Hà Nội 12–17°C, nhiều mây, âm u")
        self.assertIn("Tiết sau: Tiểu hàn ngày 5/1 (còn 8 ngày)", text)
        self.assertIn("Ngày mai 29/12: Mưa nhỏ", text)
        self.assertIn("1/1 (24 tháng Mười một): Tết Dương lịch", text)
        self.assertIn("<li>Rét đậm", html_body)
        self.assertNotIn("<script", html_body)

    def test_term_start_in_subject(self):
        w = sample_weather()
        subject, text, _ = bot.compose(date(2027, 1, 5), bot.settings({}), None, "lỗi")
        self.assertIn("Bắt đầu Tiểu hàn", subject)
        self.assertIn("Hôm nay bắt đầu tiết Tiểu hàn", text)
        self.assertIn("không lấy được dự báo thời tiết", text)
        self.assertTrue(w)

    def test_generate_writes_draft(self):
        subject = bot.generate(date(2026, 12, 28), bot.settings({}), fetch=lambda cfg: sample_weather())
        draft = bot.botkit.read_draft(bot.EMAIL_DIR)
        self.assertEqual(draft["subject"], subject)
        self.assertEqual(draft["meta"], {"send": True, "weather": True})
        self.assertIn("Thời tiết Hà Nội", draft["text"])

    def test_generate_without_weather_still_sends(self):
        def broken(cfg):
            raise OSError("down")
        with mock.patch.dict(os.environ, {"GITHUB_ACTIONS": ""}):
            subject = bot.generate(date(2026, 12, 28), bot.settings({}), fetch=broken)
        draft = bot.botkit.read_draft(bot.EMAIL_DIR)
        self.assertEqual(draft["meta"], {"send": True, "weather": False})
        self.assertIn("Đông chí", subject)
        self.assertNotIn("Hà Nội 12", subject)

    def test_digest_has_the_email_sections(self):
        blocks = bot.digest(date(2026, 12, 28), bot.settings({}), fetch=lambda cfg: sample_weather())
        saved = bot.botkit.load_json(os.path.join("docs", "digest.json"))
        self.assertEqual(saved["blocks"], blocks)
        headings = [b["heading"] for b in blocks]
        self.assertIn("Tiết khí", headings)
        self.assertIn("Thời tiết Hà Nội", headings)
        self.assertTrue(any(l.startswith("- Rét đậm") for b in blocks for l in b["lines"]))
        self.assertTrue(saved["text"][0].startswith(headings[0] + ": Âm lịch"))

    def test_upcoming_has_tet(self):
        events = dict(bot.upcoming_events(date(2027, 2, 1)))
        self.assertIn("Tết Nguyên đán (mùng 1)", events[date(2027, 2, 6)])
        self.assertIn("Giao thừa (Tất niên)", events[date(2027, 2, 5)])

    def test_send_needs_recipient(self):
        with mock.patch.dict(os.environ, {"GMAIL_ADDRESS": "a@b.c", "GMAIL_APP_PASSWORD": "x"}, clear=True):
            with self.assertRaises(SystemExit):
                bot.cmd_send()


class AmLichCopyTest(unittest.TestCase):
    def test_copy_has_the_functions_the_bot_uses(self):
        for name in ("solar_to_lunar", "lunar_text", "tiet_khi_index", "tiet_khi_starts",
                     "events_on", "upcoming", "can_chi_day", "can_chi_month", "can_chi_year"):
            self.assertTrue(callable(getattr(am_lich, name)), name)


if __name__ == "__main__":
    unittest.main()
