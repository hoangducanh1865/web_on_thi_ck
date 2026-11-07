# Bảng phủ chủ đề Deep Learning

Sinh bởi `scripts/coverage.py`. Mỗi ô là các câu của đề đó thuộc chủ đề.

| Chủ đề | Slide | Đề gốc 20252 (khôi phục) | Đề mới: Dễ | Đề mới: Trung bình | Đề mới: Khó | Đề mới: Tổng hợp | Tổng |
|---|---|---|---|---|---|---|---|
| Nhập môn và hàm mục tiêu | L1 | **0** | 01, 02 | 01, 02 | 01, 02 | 01, 02 | 8 |
| Mạng nơ-ron và lan truyền ngược | L2 | **0** | 03, 04 | 03, 04 | 03, 04 | 03, 04 | 8 |
| Tính toán CNN | L3 p11-33 | 10a, 10b, 10c, 10d, 10e, 10f, 10g | 05, 06, 07 | 05, 06, 07 | 05, 06, 07 | 05, 06, 07 | 19 |
| Kiến trúc CNN | L3 p34-72 | 23 | 08, 09, 10 | 08, 09, 10 | 08, 09, 10 | 08, 09, 10 | 13 |
| Kích hoạt, khởi tạo, chuẩn hóa | L4 | 19 | 11, 12, 13 | 11, 12, 13 | 11, 12, 13 | 11, 12, 13 | 13 |
| Tối ưu và tốc độ học | L5 p3-36 | 01, 09, 18, 20 | 14, 15, 16 | 14, 15, 16 | 14, 15, 16 | 14, 15, 16 | 16 |
| Chống overfitting, augmentation, transfer | L5 p37-62 | 21, 22 | 17, 18, 19 | 17, 18, 19 | 17, 18, 19 | 17, 18, 19 | 14 |
| Phần cứng và phần mềm | L6 | **0** | 20, 21 | 20, 21 | 20, 21 | 20, 21 | 8 |
| Phát hiện đối tượng | L7 Object detection | **0** | 22, 23, 24 | 22, 23, 24 | 22, 23, 24 | 22, 23, 24 | 12 |
| Họ YOLO | L7 Object detection p68-105, L7 YOLOv1 v2, YOLOv2, YOLOv3 | 08 | 25, 26, 27 | 25, 26, 27 | 25, 26, 27 | 25, 26, 27 | 13 |
| Phân đoạn ảnh | L8 | 14 | 28, 29, 30 | 28, 29, 30 | 28, 29, 30 | 28, 29, 30 | 13 |
| RNN, LSTM, GRU | L9 | 06a, 06b, 06c, 07, 15 | 31, 32, 33 | 31, 32, 33 | 31, 32, 33 | 31, 32, 33 | 17 |
| Biểu diễn từ | L10 | 16, 17 | 34, 35 | 34, 35 | 34, 35 | 34, 35 | 10 |
| Dịch máy và chú ý | L11 | 02, 03, 24, 25, 26, 27 | 36, 37 | 36, 37 | 36, 37 | 36, 37 | 14 |
| Mô hình sinh | L12 | 04, 05, 11a, 11b, 11c, 11d, 11e, 11f, 12, 13 | 38, 39, 40 | 38, 39, 40 | 38, 39, 40 | 38, 39, 40 | 22 |

## Theo độ khó

| Đề | Dễ | Trung bình | Khó | Tổng |
|---|---|---|---|---|
| Đề gốc 20252 (khôi phục) | 17 | 21 | 2 | 40 |
| Đề mới: Dễ | 40 | 0 | 0 | 40 |
| Đề mới: Trung bình | 0 | 40 | 0 | 40 |
| Đề mới: Khó | 0 | 0 | 40 | 40 |
| Đề mới: Tổng hợp | 12 | 21 | 7 | 40 |

## Không ra câu hỏi

- `L7_build_yolo_v2_from_scratch_source_code.pdf`: mã nguồn cài đặt, không có
  kiến thức mới so với các slide YOLO khác.
- Tổng ops của khối Inception có bottleneck, L3 p60: con số 353M trên slide
  không khớp với các số hạng liệt kê trên chính slide đó (tổng thực tế 288.6M).
- Ưu tiên FN của Tversky, L8 p39: slide ghi α=0.7, β=0.3 ưu tiên giảm FN,
  trái với công thức cùng slide (α nhân FP).
