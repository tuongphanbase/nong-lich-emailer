# Lịch nhà nông xưa

Trang web: https://tuongphanbase.github.io/nong-lich-emailer/

Chọn ngày và miền để xem ngày ấy các cụ làm ruộng gì, kiêng gì, ăn gì. Mỗi mục có sách và số trang. Chỗ nào sách không ghi thì trang để trống, không đoán.

## Trang có gì

- Miền Bắc và miền Nam có mục cho đủ 12 tháng âm. Miền Trung còn trống tháng 1, 2, 3 và 12, phần lớn lấy từ sách về Quảng Bình.
- Điều kiêng kỵ được kể lại như tục xưa, không phải lời khuyên.
- Chưa chắc: các sách ghi mùa gặt miền Bắc lệch nhau; Gia Định thành thông chí đọc qua bản dịch tiếng Pháp, chưa đối chiếu chữ Hán.

## Tệp

Trang nằm trong thư mục `docs/` của kho bot nông lịch, tách khỏi phần gửi email.

- `index.html`: trang hoàn chỉnh, một tệp duy nhất, không cần máy chủ. Đừng sửa tay tệp này.
- `du-lieu.json`: toàn bộ mục, bảng mùa vụ miền Nam, danh sách sách. Sửa nội dung ở đây.
- `ma/`: khung trang, kiểu, mã. `ma/amlich.js` chép từ tuongphanbase/am-lich, commit ghi trong `ma/amlich.phien-ban.txt`.
- `dung.py`: ghép các tệp trên thành `index.html`.
- `thu/lich.test.js`: thử ngày âm và tiết khí với các ngày đã biết.

## Sửa và dựng lại

    python3 dung.py
    node thu/lich.test.js

Thêm mục mới thì phải đọc tận sách. Ghi miền `v` (B, T, N), loại `l` (dong, kieng, an, le, troi), nguồn `n`, trang `tr`, và một trong các cách ghi thời gian: `th` tháng âm, `ng` [tháng, từ ngày, đến ngày] âm, `dg` tháng dương, `tk` tiết khí, `qn` quanh năm, `kt` sách không ghi tháng.

Nguồn và giấy phép: xem `GHI-CONG.md`.
