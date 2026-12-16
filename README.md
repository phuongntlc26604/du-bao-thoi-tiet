[README.md](https://github.com/user-attachments/files/36441000/README.md)
# Dự báo thời tiết Việt Nam

Trang dashboard đọc API thời tiết và hiển thị dự báo 10 ngày cho các tỉnh thành.

- `test_read_json_weather.py`: đọc API và dựng trang; chạy `python test_read_json_weather.py` để xem tại http://127.0.0.1:8001
- `build_site.py`: xuất trang ra file `index.html` tĩnh
- `.github/workflows/pages.yml`: GitHub Actions chạy `build_site.py` mỗi 3 giờ và đăng lên GitHub Pages
