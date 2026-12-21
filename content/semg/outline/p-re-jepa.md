**Một câu:** JEPA nhiều tầng cho sEMG, bắt biểu diễn dự đoán phải khôi phục được biên độ và pha, rồi giải mã bằng một bộ nhớ có cổng.

## Vấn đề

Chỉ dự đoán biểu diễn thì có thể bỏ mất chi tiết tín hiệu cần cho theo dõi [[re:2]]. Chỉ tái tạo tín hiệu thì mô hình dễ học cả những dao động không liên quan đến tác vụ [[re:1]]. Re-JEPA ghép cả hai: dự đoán biểu diễn **trước**, tái tạo tín hiệu **từ biểu diễn dự đoán** sau [[re:3]].

## Cách làm

1. **Token:** 900 ms × 16 kênh, patch 100 ms, bước 40 ms → 336 token, 200 chiều [[re:4]].
2. **Che theo vùng vật lý:** 6 hình chữ nhật, 4 kênh × 400 mẫu; mọi patch chạm vùng đều bị che [[re:12]].
3. **Đích nhiều tầng:** encoder 12 khối, lấy tầng 3, 6, 9, 12; đích từ encoder EMA, có stop-gradient; Smooth L1 [[re:5]].
4. **Tái tạo:** gộp bốn tầng **dự đoán** thành lưới đủ 336 vị trí, hai decoder riêng cho log biên độ và pha. Lưới chỉ chứa đầu ra của predictor, không chèn đặc trưng sạch [[re:5]]. Gradient chảy ngược về encoder online.
5. **Mục tiêu:** $\mathcal L_{pre} = \lambda_{lat}\mathcal L_{lat}+\lambda_A\mathcal L_A+\lambda_\phi\mathcal L_\phi+\mathcal L_{aux}$ [[re:3]].
6. **GPM:** 8 token trạng thái + 2 token điều kiện đọc 96 token sEMG cuối; cổng cập nhật; ra gia số 20 góc [[re:5]] [[re:6]].

## Kết quả

Bộ emg2pose, cho biết tư thế đầu. MAE góc (độ) [[re:7]]:

| Mô hình | Chéo người | Chéo giai đoạn | Cả hai |
|---|---|---|---|
| vemg2pose | 7.70 | 11.20 | 11.00 |
| NHN | 7.30 | 10.12 | 10.16 |
| LaBraM + GPM | 7.27 | 10.01 | 10.00 |
| Re-JEPA + LSTM | 7.30 | 9.60 | 9.95 |
| Re-JEPA + GPM | **6.91** | **9.04** | **9.36** |

- Thêm tái tạo (J → J+R): giảm 4.6%, 8.4%, 7.0%; lợi nhiều nhất ở động tác chưa thấy [[re:7]].
- Đóng băng encoder: tầng 9 tốt hơn tầng 12, và cả hai tốt hơn bản gộp [[re:20]]. Sâu hơn không có nghĩa là dễ đọc hơn.
- Bỏ VICReg: gần như không đổi [[re:7]].

## Đọc phản biện

- So với LaBraM là so **cả hệ thống**: khác lưới token, khác lịch tinh chỉnh [[re:7]].
- GPM so với LSTM không phải ablation một yếu tố [[re:21]].
- Điều kiện $R_A < B_A$ mới có lý thuyết, chưa có phép đo [[re:19]].
- Tầng 12 phản ứng mạnh hơn với nhiễu loạn ngữ cảnh nhưng theo dõi kém tầng 9 [[re:8]]: nhạy ngữ cảnh không đồng nghĩa hữu ích.
- Nội suy 25 → 50 Hz khiến cả đường giải mã không được bảo đảm nhân quả [[re:13]].

## Tự hỏi

1. Nếu decoder được nhận thêm đặc trưng sạch của phần nhìn thấy, định lý chống sụp còn đúng không?
2. Vì sao dùng tầng 9 tốt nhất khi đóng băng mà paper vẫn giữ bản gộp làm cấu hình chính?
3. Muốn chạy thời gian thực thì phải bỏ hoặc thay bước nào?
