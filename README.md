# Nông lịch -> Email every morning

Live page: https://tuongphanbase.github.io/nong-lich-emailer/ (Lịch nhà nông xưa)

Every morning from about 5:00 (Vietnam time) this saves the day's part of the
morning summary email to `docs/digest.json`. Since 30/12/2026 it sends no
email of its own: emailer-dashboard's "Tổng hợp buổi sáng" email (from 7:00)
has a "Nông lịch hôm nay" section with:

- **Âm lịch**: today's lunar date, with the can chi of the day, month and
  year, and any holiday today.
- **Tiết khí**: which of the 24 solar terms today is in (since when, which
  day of it), a line on what it means, and the next term with its date.
  On the day a term starts, the subject says so.
- **Thời tiết**: today's forecast for Hà Nội (sky, low–high, chance of rain,
  wind, UV, sunrise and sunset), the temperature at send time, short
  reminders (rét đậm / rét hại, nắng nóng, rain, high UV, strong wind) and the
  next two days.
- **7 ngày tới**: rằm, mùng một, days off and the big lunar days coming up.

Runs on GitHub Actions, like the other `*-emailer` repos, and shows on
[emailer-dashboard](https://tuongphanbase.github.io/emailer-dashboard/).

## Data

- Weather: [Open-Meteo forecast API](https://open-meteo.com/en/docs), free,
  no key. One request per morning. If it fails, the email still goes out
  with the calendar part, and the run gets a `bot-status` warning.
- Lunar date and solar terms are computed locally in `am_lich.py` (Hồ Ngọc
  Đức's algorithm, Vietnam time UTC+7). It is a copy of the file in
  [am-lich](https://github.com/tuongphanbase/am-lich), so both repos give
  the same dates: when you fix it there, copy it here too.
- `botkit.py` (Gmail send, retries, once-a-day check) is shared by all the
  bots; the original is in emailer-dashboard. Don't edit this copy by hand:
  edit it there and run `python tools/sync_botkit.py ..`.

## Setup

The workflow needs no secrets now. To send a separate email by hand
(`generate`, then `send`), set `GMAIL_ADDRESS`, `GMAIL_APP_PASSWORD` and
`NONG_LICH_RECIPIENT`.

Optional repository Variables:

- `CITY_NAME`: place name in the email, default `Hà Nội`
- `LATITUDE`, `LONGITUDE`: where the forecast is for, default 21.0285, 105.8542

## Run locally

```
pip install -r requirements.txt
python nong_lich_emailer.py digest           # today's part of the morning summary into docs/digest.json
python nong_lich_emailer.py preview          # preview.html / preview.txt from the sample forecast
python nong_lich_emailer.py generate         # today's email into email/ (one Open-Meteo call)
python -m unittest discover tests
```
