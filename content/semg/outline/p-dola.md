**Một câu:** hành động là thứ gây ra thay đổi, nên đưa thẳng **hiệu** đặc trưng vào mô hình động học ngược.

## Vấn đề

Các mô hình latent action trước đây đưa cả hai khung hình vào rồi hy vọng cổ chai tự lọc ra hành động. DOLA cài thẳng giả định "hành động tương quan với độ thay đổi" vào kiến trúc [[dola:2]].

## Cách làm

1. **Encoder** ResNet-34 khởi tạo ngẫu nhiên: $s_t = f(o_t)$, học cùng các phần khác [[dola:3]].
2. **Hiệu:** $\Delta s_t = s_{t+1}-s_t$.
3. **IDM** transformer hai chiều: $z = q(\Delta s)$. Lúc suy luận, các cửa sổ chồng nhau được lấy trung bình.
4. **FDM** transformer nhân quả, tự hồi quy: từ $s_t$ và chuỗi $z$ đoán các $s$ sau.
5. **Loss** [[dola:4]]: $\mathcal L = \mathrm{MSE}(\hat s, \mathrm{sg}[s]) + \mathcal L_{act} + 0.01\,\mathcal L_{cov}$. $\mathcal L_{act}$ chỉ tính trên mẫu có nhãn.

Mặc định $h = 8$, $z$ 128 chiều.

## Kết quả

| | Push-T | LIBERO | MimicGen | VizDoom |
|---|---|---|---|---|
| Probe MSE: DOLA ↓ | 0.01 | 0.10 | 0.17 | 0.39 |
| Probe MSE: DreamDojo ↓ | 0.05 | 0.13 | 0.24 | 0.42 |
| Policy: oracle ↑ | 0.64 | 0.90 | 0.92 | 1.00 |
| Policy: DOLA ↑ | 0.56 | 0.84 | 0.90 | 0.98 |
| Policy: DreamDojo ↑ | 0.57 | 0.71 | 0.82 | 0.96 |

Nguồn: [[dola:6]]. DOLA có 47 triệu tham số, DreamDojo 710 triệu.

- **Chéo robot:** thêm dữ liệu Panda, UR5e học tác vụ mới từ 50% lên 72% [[dola:7]].
- **Robot thật:** chạy kế hoạch từ video sinh ra, 21/25 lần thành công [[dola:8]].

## Đọc phản biện

- Bỏ hiệu: probe Push-T từ 0.01 lên 0.62 [[dola:9]]. Đây là bằng chứng mạnh nhất cho ý chính.
- Thay encoder học từ đầu bằng ResNet ImageNet đóng băng: tệ nhất trong các ablation (+0.31) [[dola:9]].
- 21/25 là sau khi đã **lọc kế hoạch**: 327 lần sinh video mới chọn được 25 kế hoạch [[dola:23]]. Con số 84% nói về bước thực thi, không nói về cả hệ thống.
- Chéo robot vòng hở hoàn toàn chỉ 4/50, dù mỗi bước sai chưa tới 1.6 mm [[dola:19]].
- IDM hai chiều có thể giấu thông tin tương lai vào $z$ [[dola:24]].
- Không có cơ chế riêng cho camera chuyển động; paper nêu đây là nguồn thay đổi không do tác tử [[dola:2]].

## Tự hỏi

1. Nếu IDM là hàm đồng nhất và $z$ đủ rộng, FDM tối ưu là gì? Loss bằng bao nhiêu?
2. Vì sao $R^2$ trạng thái trên VizDoom giảm ít (0.55 → 0.49)?
3. Muốn dùng DOLA cho video góc nhìn thứ nhất thì mượn gì từ EgoLAM?
