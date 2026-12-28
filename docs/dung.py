"""Ghép khung, kiểu, lịch, dữ liệu thành một tệp index.html. Chạy: python3 dung.py"""
import json,pathlib
g=pathlib.Path(__file__).parent; doc=lambda p:(g/p).read_text('utf-8')
d=json.dumps(json.loads(doc('du-lieu.json')),ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
h=doc('ma/khung.html').replace('/*KIEU*/',doc('ma/kieu.css')).replace('/*LICH*/',doc('ma/amlich.js')).replace('/*TRANG*/',doc('ma/trang.js').replace('/*DULIEU*/null',d))
(g/'index.html').write_text(h,'utf-8'); print(len(h.encode()))
