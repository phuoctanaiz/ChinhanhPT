# ChinhanhPT

Ứng dụng chỉnh ảnh bằng AI, chạy offline trên PC Windows 10/11 (64-bit).

Kế hoạch: xây từng phần, mỗi phần một pull request.

0. Khung app: cửa sổ chính, mở/lưu ảnh, phóng to thu nhỏ, build .exe tự động
1. Chỉnh cơ bản: cắt, xoay, sáng/tương phản/màu, bộ lọc, hoàn tác, so sánh trước/sau
2. Bộ máy AI (ONNX Runtime + DirectML) và nâng độ phân giải
3. Xóa phông, tách nền
4. Phục hồi khuôn mặt, khử nhiễu, làm nét
5. Xóa vật thể
6. Tô màu ảnh đen trắng
7. Xử lý hàng loạt và thư viện ảnh
8. Bộ cài và tự cập nhật

## Chạy từ mã nguồn (Windows)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
python -m chinhanhpt
```

Chạy test: `pytest -q`

## Tải bản .exe để thử

Mỗi lần đẩy code, GitHub Actions build sẵn app. Vào tab **Actions**, mở lần chạy mới nhất của "Build Windows", tải file **ChinhanhPT-windows** ở mục Artifacts, giải nén và chạy `ChinhanhPT.exe`.

## Cấu trúc

- `src/chinhanhpt/core`: xử lý ảnh (mở/lưu, chỉnh màu, bộ lọc, lịch sử hoàn tác), không phụ thuộc giao diện
- `src/chinhanhpt/ui`: cầu nối Python và giao diện QML
- `src/chinhanhpt/qml`: giao diện
- `tests`: test tự động
