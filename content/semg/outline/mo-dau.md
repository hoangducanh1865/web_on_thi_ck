Chương này biến bốn paper thành một môn học. Bốn paper chung một câu hỏi: **làm sao học được biểu diễn của chuyển động khi gần như không có nhãn?** Hai paper học từ tín hiệu cơ (sEMG), hai paper học từ video.

| Paper | Dữ liệu vào | Học cái gì khi chưa có nhãn | Dùng để làm gì |
|---|---|---|---|
| EMG-JEPA | sEMG 8, 16, 110 kênh | Biểu diễn của khối tín hiệu bị che | Ước lượng tư thế tay |
| Re-JEPA | sEMG 16 kênh | Biểu diễn bị che, cộng biên độ và pha | Theo dõi tư thế tay liên tục |
| EgoLAM | Video góc nhìn thứ nhất | Mã hành động giữa hai khung hình | Dạy robot từ video người |
| DOLA | Video robot | Mã hành động từ hiệu hai quan sát | Dạy robot từ video không nhãn |

## Tám dạng bài

1. **Tín hiệu và token hoá.** Từ mẫu 2 kHz đến lưới token. Bài tính nhiều nhất.
2. **Che và rò rỉ thông tin.** Che cái gì, che bao nhiêu, và phần đã che có lọt qua đường khác không.
3. **Chống sụp biểu diễn.** Vì sao mạng không trả về hằng số.
4. **Latent action và hiệu theo thời gian.** IDM, FDM, vì sao lấy hiệu.
5. **Tách chuyển động đầu.** Hệ toạ độ, gradient đảo dấu, biến nhiễu.
6. **Giải mã có trạng thái.** Cộng dồn sai số, LSTM, cổng, liên hệ với bộ lọc Kalman.
7. **Grounding, probe và policy.** Gắn nghĩa cho biểu diễn bằng ít nhãn, và đo nó.
8. **Đọc ablation và thiết kế thí nghiệm.** Con số nào chứng minh được điều gì.

Mỗi bài đi theo đúng một khuôn: nhận dạng → nền tảng → so sánh các paper → ví dụ giải mẫu → mẹo giải nhanh → bẫy hay gặp.

## Cách học

- Đọc một dạng, tự làm ví dụ mẫu trước khi mở lời giải, rồi bấm **Luyện** ở trang môn học.
- Với tự luận: viết ra giấy trước, mở lời giải sau, tích từng ý mình có. Tích thật tay thì điểm mới có ích.
- Câu làm sai tự quay lại sau 1, 3, 7 và 21 ngày ở mục **Ôn giãn cách**. Đây là phần quan trọng nhất để nhớ lâu.
- Xong dạng 3 thì làm notebook 1, xong dạng 7 thì làm notebook 2. Mỗi bài có ô kiểm tra chạy bằng `assert`, và thí nghiệm nào cũng yêu cầu bạn đoán trước kết quả.

## Quy ước

- Số viết theo kiểu trong paper: dấu chấm là dấu thập phân ($6.91^\circ$), dấu phẩy ngăn hàng nghìn ($3{,}614{,}740$).
- "pp" là điểm phần trăm. Từ 50% lên 72% là tăng 22 pp, nhưng là tăng tương đối 44%.
- Nhãn như [[re:5]] là trang trong file PDF; bấm vào để mở đúng trang. EMG-JEPA là bản ẩn danh đang phản biện, chưa có bản công khai nên chỉ ghi số trang.
- Phần nào không có nhãn trang là kiến thức nền chuẩn hoặc suy luận được chứng minh ngay tại chỗ.

| Ký hiệu | Nghĩa |
|---|---|
| $C, L, P, S$ | số kênh, số mẫu của cửa sổ, độ dài patch, bước trượt |
| $T, N$ | số vị trí thời gian, tổng số token |
| $\mathrm{sg}[\cdot]$ | stop-gradient: giữ giá trị, chặn đạo hàm |
| $\bar\theta$ | tham số target encoder, cập nhật bằng EMA |
| $s_t, z_t, a_t$ | đặc trưng quan sát, latent action, hành động thật |
| $\rho(\cdot)$ | Smooth L1 với ngưỡng chuyển tiếp 1 |

## Đọc thêm từ gốc

Các ý tưởng nền trong chương đến từ những bài sau. Đọc phần phương pháp là đủ.

- [Attention Is All You Need](https://arxiv.org/abs/1706.03762): attention, encoder nhiều tầng.
- [BYOL](https://arxiv.org/abs/2006.07733) và [SimSiam](https://arxiv.org/abs/2011.10566): học không cần mẫu âm, stop-gradient.
- [VICReg](https://arxiv.org/abs/2105.04906): ràng buộc phương sai và hiệp phương sai.
- [I-JEPA](https://arxiv.org/abs/2301.08243) và [V-JEPA](https://arxiv.org/abs/2404.08471): dự đoán trong không gian biểu diễn.
- [Slot Attention](https://arxiv.org/abs/2006.15055): gom đặc trưng theo vật thể.
- [DANN](https://arxiv.org/abs/1505.07818): lớp đảo gradient.
- [LAPO](https://arxiv.org/abs/2312.10812) và [LAPA](https://arxiv.org/abs/2410.11758): latent action từ video.
- [VQ-BeT](https://arxiv.org/abs/2403.03181): policy mà DOLA dùng để so sánh.
- [emg2pose](https://arxiv.org/abs/2412.02725): bộ dữ liệu của Re-JEPA.
- [Biểu diễn phép quay liên tục](https://arxiv.org/abs/1812.07035): vì sao góc Euler khó học.
