**Một câu:** áp dụng JEPA cho sEMG, che theo khối kênh × thời gian, và chỉ ra rằng cách này chỉ có ích khi đủ nhiều kênh.

## Vấn đề

Gán nhãn tư thế tay cần đồng bộ sEMG với hệ thống bắt chuyển động, rất đắt. Thu sEMG không nhãn thì dễ. Tiền huấn luyện không nhãn có giúp dự đoán tốt hơn cho **người chưa gặp** không? [[emg:1]]

## Cách làm

1. **Tiền xử lý:** 2 kHz, lọc 20–850 Hz, trừ trung vị và chia chuẩn L2 theo từng kênh, từng người [[emg:4]].
2. **Token:** patch không chồng, nhúng bằng MLP từng patch để không rò rỉ; cộng embedding thời gian và kênh [[emg:5]].
3. **Che:** một khối quan sát 40–60%; ba khối đích 20–40% gồm chéo kênh, chéo thời gian, chéo cả hai; vòng qua chiều kênh [[emg:6]].
4. **Mạng:** encoder 6 khối rộng 768; predictor 4 khối rộng 384; loss L1; target encoder cập nhật bằng EMA 0.996 [[emg:7]] [[emg:16]].
5. **Tinh chỉnh:** một truy vấn học được gom mọi token, rồi MLP hai lớp ra góc khớp; loss MSE [[emg:7]].

## Kết quả

| Số kênh | Có giám sát | EMG-JEPA | Giảm |
|---|---|---|---|
| 8 | $15.91^\circ$ | $15.90^\circ$ | gần như 0 |
| 16 | $15.21^\circ$ | $14.67^\circ$ | 3.55% |
| 110 | $8.37^\circ$ | $7.94^\circ$ | 5.13% |

Nguồn: [[emg:9]]. Người kiểm thử không có trong tập huấn luyện [[emg:8]].

Hai lần cứu cấu hình 8 kênh đều thất bại: giả lập 8 kênh từ 110 kênh ($15.84^\circ$) và mạng chuyển 8 → 110 kênh ($15.95^\circ$) [[emg:11]]. Paper kết luận: thông tin không gian đã mất thì phép chiếu học được không khôi phục nổi.

## Đọc phản biện

- Ba cấu hình khác nhau cả thiết bị, số buổi thu (181, 684, 305) lẫn cách gán nhãn (UmeTrack với 8 và 16 kênh, bắt chuyển động với 110 kênh) [[emg:8]]. Vì vậy "ngưỡng 16 kênh" chưa tách được khỏi các yếu tố đó. So sánh **trong** mỗi cấu hình thì công bằng, so **giữa** các cấu hình thì không.
- Các bảng chỉ có trung bình, không có độ lệch chuẩn. Mức giảm $0.43^\circ$ ổn định tới đâu thì chưa biết.
- Ablation chỉ chạy trên bản 110 kênh [[emg:9]]; chưa chắc đúng với 16 kênh.
- Số chiều đầu ra ghi 22 ở phần chính và 20 ở phụ lục.

## Tự hỏi

1. Vì sao mask lại vòng qua chiều kênh mà không vòng qua thời gian?
2. Nếu dùng patch chồng nhau, phần nào của thiết kế phải sửa?
3. Muốn chứng minh "ngưỡng số kênh" chặt chẽ thì thu dữ liệu thế nào?
