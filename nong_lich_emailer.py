"""Bot nông lịch: mỗi sáng thời tiết hôm nay, tiết khí và lịch âm.

Từ 30/12/2026 bot không gửi email riêng: mục hôm nay vào docs/digest.json và
email "Tổng hợp buổi sáng" của emailer-dashboard có mục "Nông lịch hôm nay".

    python nong_lich_emailer.py digest     # lưu mục hôm nay vào docs/digest.json (workflow chạy lệnh này)
    python nong_lich_emailer.py generate   # soạn email riêng vào thư mục email/
    python nong_lich_emailer.py send       # gửi qua Gmail (GMAIL_ADDRESS, GMAIL_APP_PASSWORD, NONG_LICH_RECIPIENT)
    python nong_lich_emailer.py preview    # preview.html / preview.txt từ dữ liệu mẫu, không gọi mạng

Thời tiết lấy từ Open-Meteo (miễn phí, không cần khoá), một lần gọi mỗi sáng.
Tiết khí và âm lịch tính tại chỗ bằng am_lich.py (giờ Việt Nam, UTC+7), bản
chép từ repo am-lich để hai bên tính giống nhau.

Tuỳ chọn (Repository variables trong GitHub, đều có giá trị mặc định):
- CITY_NAME: tên nơi xem thời tiết, mặc định "Hà Nội".
- LATITUDE / LONGITUDE: toạ độ, mặc định trung tâm Hà Nội (21.0285, 105.8542).
"""
import html
import json
import os
import shutil
import sys
from datetime import date, datetime, timedelta, timezone
from email.utils import formataddr

import am_lich
import botkit

SCRIPT_VERSION = 1
EMAIL_DIR = "email"
LAST_EMAIL_FILE = "latest.json"
SENDER_NAME = "Nông lịch"
USER_AGENT = "nong-lich-emailer/1.0 (personal morning email)"
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
TIMEZONE = "Asia/Ho_Chi_Minh"
VN = timezone(timedelta(hours=7))
UPCOMING_DAYS = 7

DEFAULT_CITY = "Hà Nội"
DEFAULT_LAT = 21.0285
DEFAULT_LON = 105.8542

# Theo thứ tự am_lich.TIET_KHI (0 = Xuân phân, kinh độ Mặt Trời 0°, mỗi tiết 15°).
TIET_KHI_NOTE = [
    "Giữa mùa xuân, ngày và đêm dài gần bằng nhau.",
    "Trời trong sáng, dịp tảo mộ (Tết Thanh minh).",
    "Mưa rào nhiều hơn, thuận cho lúa và hoa màu đang lên.",
    "Bắt đầu mùa hè.",
    "Lúa chiêm bắt đầu vào hạt, hạt chưa mẩy hẳn.",
    "Mùa gặt chiêm và gieo mạ mùa ở miền Bắc.",
    "Giữa mùa hè, ngày dài nhất năm.",
    "Bắt đầu nóng gắt.",
    "Nóng nhất trong năm.",
    "Bắt đầu mùa thu.",
    "Hết nóng, trời dịu dần.",
    "Sáng sớm có sương trắng, nắng nhạt dần.",
    "Giữa mùa thu, ngày và đêm dài gần bằng nhau.",
    "Sương lạnh, trời se lạnh.",
    "Sương mù xuất hiện, đêm lạnh hơn.",
    "Bắt đầu mùa đông.",
    "Trời lạnh dần (tên gọi theo phương Bắc: tuyết nhỏ).",
    "Lạnh hơn nữa (tên gọi theo phương Bắc: tuyết lớn).",
    "Giữa mùa đông, ngày ngắn nhất và đêm dài nhất năm.",
    "Bắt đầu những đợt rét đậm.",
    "Rét nhất trong năm.",
    "Bắt đầu mùa xuân.",
    "Mưa xuân, miền Bắc hay có mưa phùn, nồm ẩm.",
    "Sâu bọ thức dậy, sấm đầu mùa.",
]
assert len(TIET_KHI_NOTE) == len(am_lich.TIET_KHI) == 24

# Mã thời tiết WMO mà Open-Meteo dùng.
WEATHER_TEXT = {
    0: "Trời quang", 1: "Ít mây", 2: "Có mây", 3: "Nhiều mây, âm u",
    45: "Sương mù", 48: "Sương mù đóng băng",
    51: "Mưa phùn nhẹ", 53: "Mưa phùn", 55: "Mưa phùn dày",
    56: "Mưa phùn lạnh", 57: "Mưa phùn lạnh dày",
    61: "Mưa nhỏ", 63: "Mưa vừa", 65: "Mưa to",
    66: "Mưa lạnh", 67: "Mưa lạnh to",
    71: "Tuyết rơi nhẹ", 73: "Tuyết rơi", 75: "Tuyết rơi dày", 77: "Mưa tuyết hạt",
    80: "Mưa rào nhẹ", 81: "Mưa rào", 82: "Mưa rào rất to",
    85: "Mưa tuyết nhẹ", 86: "Mưa tuyết to",
    95: "Dông", 96: "Dông kèm mưa đá", 99: "Dông kèm mưa đá to",
}


def weather_text(code):
    if code is None:
        return "Không rõ"
    return WEATHER_TEXT.get(int(code), f"Mã thời tiết {int(code)}")


# --- Settings --------------------------------------------------------------------


def _float(value, default):
    try:
        return float(value) if value not in (None, "") else default
    except ValueError:
        return default


def settings(env=None):
    env = os.environ if env is None else env
    return {
        "city": (env.get("CITY_NAME") or "").strip() or DEFAULT_CITY,
        "lat": _float(env.get("LATITUDE"), DEFAULT_LAT),
        "lon": _float(env.get("LONGITUDE"), DEFAULT_LON),
    }


# --- Calendar --------------------------------------------------------------------


def _jd(d):
    return am_lich.jd_from_date(d.day, d.month, d.year)


def _date_of_jd(jd):
    day, month, year = am_lich.jd_to_date(jd)
    return date(year, month, day)


def term_info(d):
    """The solar term (tiết khí) that d falls in: name, note, start date, day
    number within it, whether it starts today, and the next term with its date."""
    jd = _jd(d)
    index = am_lich.tiet_khi_index(jd)
    start = jd
    while not am_lich.tiet_khi_starts(start):
        start -= 1
    nxt = jd + 1
    while not am_lich.tiet_khi_starts(nxt):
        nxt += 1
    next_index = am_lich.tiet_khi_index(nxt)
    return {
        "name": am_lich.TIET_KHI[index],
        "note": TIET_KHI_NOTE[index],
        "longitude": index * 15,
        "start": _date_of_jd(start),
        "day_in_term": jd - start + 1,
        "starts_today": start == jd,
        "next_name": am_lich.TIET_KHI[next_index],
        "next_note": TIET_KHI_NOTE[next_index],
        "next_start": _date_of_jd(nxt),
        "days_to_next": nxt - jd,
    }


def lunar_info(d):
    info = am_lich.solar_to_lunar(d.day, d.month, d.year)
    return {
        "text": am_lich.lunar_text(d),
        "short": f"{info['day']}/{info['month']}" + (" nhuận" if info["leap"] else ""),
        "day": info["day"],
        "month": info["month"],
        "leap": info["leap"],
        "can_chi_day": am_lich.can_chi_day(info["jd"]),
        "can_chi_month": am_lich.can_chi_month(info["month"], info["year"]),
        "can_chi_year": am_lich.can_chi_year(info["year"]),
        "events": [e["name"] for e in am_lich.events_on(d) if not e.get("quiet")],
    }


def upcoming_events(today, days=UPCOMING_DAYS):
    """[(date, [names])] for the next `days` days after today: rằm, mùng một,
    holidays off work and the big lunar days (am-lich's own list)."""
    out = []
    for d, events in am_lich.upcoming(today + timedelta(days=1), days):
        names = [e["name"] for e in events
                 if not e.get("quiet") and (e["off"] or e["major"] or e["kind"] == "moon")]
        if names:
            out.append((d, names))
    return out


# --- Weather ---------------------------------------------------------------------


def fetch_weather(cfg):
    params = {
        "latitude": cfg["lat"],
        "longitude": cfg["lon"],
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
        "daily": ("weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,"
                  "precipitation_probability_max,wind_speed_10m_max,uv_index_max,sunrise,sunset"),
        "timezone": TIMEZONE,
        "forecast_days": 3,
    }
    resp = botkit.http_get(OPEN_METEO_URL, params=params, headers={"User-Agent": USER_AGENT},
                           timeout=20, attempts=2, wait=lambda attempt, resp: 5,
                           label="Open-Meteo")
    return parse_weather(resp.json())


def _num(value):
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None


def parse_weather(data):
    """Open-Meteo answer -> {"current": {...} or None, "days": [{...}, ...]}."""
    daily = data.get("daily") or {}
    times = daily.get("time") or []
    if not times:
        raise ValueError("Open-Meteo answer has no daily forecast")

    def col(name, i):
        values = daily.get(name) or []
        return values[i] if i < len(values) else None

    days = []
    for i, t in enumerate(times):
        days.append({
            "date": date.fromisoformat(t),
            "code": _num(col("weather_code", i)),
            "tmax": _num(col("temperature_2m_max", i)),
            "tmin": _num(col("temperature_2m_min", i)),
            "rain_mm": _num(col("precipitation_sum", i)),
            "rain_prob": _num(col("precipitation_probability_max", i)),
            "wind": _num(col("wind_speed_10m_max", i)),
            "uv": _num(col("uv_index_max", i)),
            "sunrise": (col("sunrise", i) or "")[11:16],
            "sunset": (col("sunset", i) or "")[11:16],
        })
    cur = data.get("current") or {}
    current = None
    if _num(cur.get("temperature_2m")) is not None:
        current = {
            "time": (cur.get("time") or "")[11:16],
            "temp": _num(cur.get("temperature_2m")),
            "feels": _num(cur.get("apparent_temperature")),
            "humidity": _num(cur.get("relative_humidity_2m")),
            "code": _num(cur.get("weather_code")),
            "wind": _num(cur.get("wind_speed_10m")),
        }
    return {"current": current, "days": days}


def advice(day):
    """Short reminders for one day's forecast."""
    tips = []
    tmax, tmin = day.get("tmax"), day.get("tmin")
    if tmax is not None and tmin is not None:
        mean = (tmax + tmin) / 2
        if mean <= 13:
            tips.append("Rét hại (nhiệt độ trung bình ngày không quá 13°C): mặc thật ấm, giữ ấm cho người già, trẻ nhỏ và vật nuôi.")
        elif mean <= 15:
            tips.append("Rét đậm (nhiệt độ trung bình ngày không quá 15°C): mặc ấm khi ra ngoài.")
    if tmin is not None and tmin <= 18 and not tips:
        tips.append("Sáng và tối trời lạnh, nhớ mang áo ấm.")
    if tmax is not None and tmax >= 35:
        tips.append("Nắng nóng (từ 35°C): uống đủ nước, tránh ra nắng buổi trưa.")
    prob, mm = day.get("rain_prob"), day.get("rain_mm")
    if (prob is not None and prob >= 60) or (mm is not None and mm >= 5):
        tips.append("Có thể mưa, nhớ mang ô hoặc áo mưa.")
    uv = day.get("uv")
    if uv is not None and uv >= 8:
        tips.append(f"Tia UV rất cao ({uv:g}): che chắn kỹ khi ra ngoài.")
    wind = day.get("wind")
    if wind is not None and wind >= 40:
        tips.append(f"Gió mạnh (tới {wind:.0f} km/h).")
    return tips


# --- Text ------------------------------------------------------------------------


def _temp_range(day):
    if day.get("tmin") is None or day.get("tmax") is None:
        return "?"
    return f"{day['tmin']:.0f}–{day['tmax']:.0f}°C"


def _rain(day):
    parts = []
    if day.get("rain_prob") is not None:
        parts.append(f"khả năng mưa {day['rain_prob']:.0f}%")
    if day.get("rain_mm"):
        parts.append(f"{day['rain_mm']:g} mm")
    return ", ".join(parts)


def _dm(d):
    return f"{d.day}/{d.month}"


def _solar_text(d):
    return f"{am_lich.THU[(d.weekday() + 1) % 7]}, {d.day}/{d.month}/{d.year}"


def build_subject(today, lunar, term, weather, city):
    parts = [f"Nông lịch {_dm(today)}", f"{lunar['short']} âm"]
    parts.append(("Bắt đầu " if term["starts_today"] else "") + term["name"])
    today_w = _weather_today(weather, today)
    if today_w:
        parts.append(f"{city} {_temp_range(today_w)}, {weather_text(today_w['code']).lower()}")
    return " · ".join(parts)


def _weather_today(weather, today):
    if not weather:
        return None
    for day in weather["days"]:
        if day["date"] == today:
            return day
    return None


def build_sections(today, lunar, term, weather, city, upcoming, weather_error=None):
    """The email as a list of (heading, [lines]); both the text and the HTML use it."""
    sections = []
    cal = [
        f"Âm lịch: {lunar['text']}",
        f"Ngày {lunar['can_chi_day']}, tháng {lunar['can_chi_month']}, năm {lunar['can_chi_year']}",
    ]
    if lunar["events"]:
        cal.append("Hôm nay: " + "; ".join(lunar["events"]))
    sections.append((_solar_text(today), cal))

    if term["starts_today"]:
        t = [f"Hôm nay bắt đầu tiết {term['name']} (Mặt Trời ở kinh độ {term['longitude']}°). {term['note']}"]
    else:
        t = [f"{term['name']} (từ {_dm(term['start'])}, ngày thứ {term['day_in_term']}). {term['note']}"]
    t.append(f"Tiết sau: {term['next_name']} ngày {_dm(term['next_start'])} "
             f"(còn {term['days_to_next']} ngày). {term['next_note']}")
    sections.append(("Tiết khí", t))

    w = []
    today_w = _weather_today(weather, today)
    if today_w:
        line = f"Hôm nay: {weather_text(today_w['code'])}, {_temp_range(today_w)}"
        rain = _rain(today_w)
        if rain:
            line += f", {rain}"
        w.append(line)
        cur = weather.get("current")
        if cur:
            now = f"Lúc {cur['time']}: {cur['temp']:.0f}°C"
            if cur.get("feels") is not None:
                now += f" (cảm giác {cur['feels']:.0f}°C)"
            if cur.get("humidity") is not None:
                now += f", độ ẩm {cur['humidity']:.0f}%"
            w.append(now)
        extra = []
        if today_w.get("wind") is not None:
            extra.append(f"gió tới {today_w['wind']:.0f} km/h")
        if today_w.get("uv") is not None:
            extra.append(f"UV {today_w['uv']:g}")
        if today_w.get("sunrise") and today_w.get("sunset"):
            extra.append(f"mặt trời mọc {today_w['sunrise']}, lặn {today_w['sunset']}")
        if extra:
            w.append(extra[0][0].upper() + ", ".join(extra)[1:])
        w.extend("- " + tip for tip in advice(today_w))
        for day in weather["days"]:
            if day["date"] > today:
                label = "Ngày mai" if day["date"] == today + timedelta(days=1) else _solar_text(day["date"]).split(",")[0]
                line = f"{label} {_dm(day['date'])}: {weather_text(day['code'])}, {_temp_range(day)}"
                rain = _rain(day)
                if rain:
                    line += f", {rain}"
                w.append(line)
    else:
        w.append("Sáng nay không lấy được dự báo thời tiết" + (f" ({weather_error})" if weather_error else "") + ".")
    sections.append((f"Thời tiết {city}", w))

    if upcoming:
        sections.append((f"{UPCOMING_DAYS} ngày tới", [
            f"{_dm(d)} ({am_lich.lunar_text(d).split(' năm ')[0]}): " + "; ".join(names)
            for d, names in upcoming
        ]))
    return sections


FOOTER = "Thời tiết: Open-Meteo (open-meteo.com). Âm lịch và tiết khí tính theo giờ Việt Nam (UTC+7)."


def build_plain_text(sections):
    out = []
    for heading, lines in sections:
        out.append(heading)
        out.extend("  " + line for line in lines)
        out.append("")
    out.append(FOOTER)
    return "\n".join(out) + "\n"


def build_html(sections):
    esc = html.escape
    parts = ['<div style="font-family:Arial,Helvetica,sans-serif;font-size:15px;color:#222;max-width:620px">']
    for heading, lines in sections:
        parts.append(f'<h3 style="margin:18px 0 6px;color:#2f5d34">{esc(heading)}</h3>')
        bullets = [line[2:] for line in lines if line.startswith("- ")]
        for line in lines:
            if not line.startswith("- "):
                parts.append(f'<p style="margin:4px 0">{esc(line)}</p>')
        if bullets:
            parts.append('<ul style="margin:4px 0 4px 18px;padding:0">'
                         + "".join(f"<li>{esc(b)}</li>" for b in bullets) + "</ul>")
    parts.append(f'<p style="margin-top:20px;font-size:12px;color:#777">{esc(FOOTER)}</p></div>')
    return "\n".join(parts)


# --- Commands --------------------------------------------------------------------


def today_vn(now=None):
    return (now or datetime.now(VN)).astimezone(VN).date()


def _clear_email_dir():
    shutil.rmtree(EMAIL_DIR, ignore_errors=True)
    os.makedirs(EMAIL_DIR)


def _write(name, text):
    with open(os.path.join(EMAIL_DIR, name), "w", encoding="utf-8") as f:
        f.write(text)


def compose(today, cfg, weather, weather_error=None):
    """(subject, text, html) for today."""
    lunar = lunar_info(today)
    term = term_info(today)
    sections = build_sections(today, lunar, term, weather, cfg["city"], upcoming_events(today),
                              weather_error)
    subject = build_subject(today, lunar, term, weather, cfg["city"])
    return subject, build_plain_text(sections), build_html(sections)


def read_weather(today, cfg, fetch=fetch_weather):
    """(weather, error). A failure leaves the calendar part, with a warning on the run."""
    try:
        weather = fetch(cfg)
        if _weather_today(weather, today) is None:
            raise ValueError("no forecast for today")
        return weather, None
    except Exception as e:  # noqa: BLE001 - the calendar part still goes out
        print(f"Weather fetch failed: {e}", file=sys.stderr)
        if os.environ.get("GITHUB_ACTIONS") == "true":
            print("::warning title=bot-status::Không lấy được thời tiết từ Open-Meteo; "
                  "email chỉ có âm lịch và tiết khí.", flush=True)
        return None, "lỗi khi đọc Open-Meteo"


def digest(today, cfg, fetch=fetch_weather):
    """Save today's part of the morning summary email (docs/digest.json):
    the same sections as the email, one block each."""
    weather, error = read_weather(today, cfg, fetch)
    sections = build_sections(today, lunar_info(today), term_info(today), weather, cfg["city"],
                              upcoming_events(today), error)
    blocks = [{"type": "lines", "heading": heading, "lines": lines} for heading, lines in sections]
    text = [f"{heading}: {line.removeprefix('- ')}" if i == 0 else line.removeprefix("- ")
            for heading, lines in sections for i, line in enumerate(lines)]
    botkit.save_digest(blocks=blocks, text=text, note="Thời tiết: Open-Meteo")
    return blocks


def cmd_digest():
    today = today_vn()
    cfg = settings()
    print(f"nong_lich_emailer.py version {SCRIPT_VERSION}, today {today} ({am_lich.lunar_text(today)}), "
          f"weather for {cfg['city']} ({cfg['lat']}, {cfg['lon']})")
    digest(today, cfg)
    botkit.mark_daily_done()
    print(f"Saved {botkit.DIGEST_FILE}")


def generate(today, cfg, fetch=fetch_weather):
    """Write today's draft into EMAIL_DIR and return its subject. A weather
    failure still sends the calendar part, with a warning on the run."""
    _clear_email_dir()
    weather, error = read_weather(today, cfg, fetch)
    subject, text, html_body = compose(today, cfg, weather, error)
    _write("subject.txt", subject)
    _write("body.txt", text)
    _write("body.html", html_body)
    _write("meta.json", json.dumps({"send": True, "weather": weather is not None}))
    return subject


def cmd_generate():
    today = today_vn()
    cfg = settings()
    print(f"nong_lich_emailer.py version {SCRIPT_VERSION}, today {today} ({am_lich.lunar_text(today)}), "
          f"weather for {cfg['city']} ({cfg['lat']}, {cfg['lon']})")
    print(f"Generated email: {generate(today, cfg)}")


def cmd_send():
    sender, password, recipient = botkit.require_env("GMAIL_ADDRESS", "GMAIL_APP_PASSWORD", "NONG_LICH_RECIPIENT")
    draft = botkit.read_draft(EMAIL_DIR)
    if draft["meta"] is None:
        print("No meta.json found - run 'generate' first.", file=sys.stderr)
        sys.exit(1)
    if not draft["meta"].get("send"):
        print("Nothing to send this run.")
        return
    msg = botkit.build_email(draft["subject"], formataddr((SENDER_NAME, sender)), recipient,
                             draft["text"], draft["html"], charset="utf-8")
    botkit.send_email(msg, sender, password)
    print("Sent!")
    botkit.mark_daily_done()
    botkit.save_json(LAST_EMAIL_FILE, {"subject": draft["subject"], "preview": draft["text"][:1500],
                                       "sent_at": datetime.now(timezone.utc).isoformat(timespec="seconds")})


SAMPLE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tests", "fixtures", "open_meteo.json")


def cmd_preview():
    """preview.html / preview.txt for the sample forecast (28/12/2026), no network."""
    with open(SAMPLE_FILE, encoding="utf-8") as f:
        weather = parse_weather(json.load(f))
    subject, text, html_body = compose(weather["days"][0]["date"], settings({}), weather)
    with open("preview.html", "w", encoding="utf-8") as f:
        f.write(html_body)
    with open("preview.txt", "w", encoding="utf-8") as f:
        f.write(subject + "\n\n" + text)
    print("Wrote preview.html and preview.txt")


def main():
    commands = {"digest": cmd_digest, "generate": cmd_generate, "send": cmd_send, "preview": cmd_preview}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        print("Usage: python nong_lich_emailer.py [digest|generate|send|preview]", file=sys.stderr)
        sys.exit(2)
    commands[sys.argv[1]]()


if __name__ == "__main__":
    main()
