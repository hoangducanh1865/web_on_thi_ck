Một trang để ôn trước khi làm đề. Mỗi dòng là một công thức hoặc một phản xạ.

## Tín hiệu và token

| Cần tính | Công thức | Thử nhanh |
|---|---|---|
| Tần số tối đa | $f_s/2$ | 2 kHz → 1000 Hz |
| Tần số bị gập | $\lvert f-kf_s\rvert$ | 1200 Hz ở 2 kHz → 800 Hz |
| Độ phân giải | $\Delta f = 1/\text{độ dài patch}$ | 100 ms → 10 Hz |
| Số bin giữ lại | $(f_2-f_1)/\Delta f+1$ | 20–850 → 84 |
| Token theo thời gian | $1+\lfloor(L-P)/S\rfloor$ | 900, 100, 40 → 21 |
| $m$ token phủ | $P+(m-1)S$ | 6 → 300 ms |
| Nhịp đặc trưng | $1/S$ | 40 ms → 25 Hz |
| Patch chạm vùng che $R$ | $\approx (R+P)/S$ | 200 ms → 7 hoặc 8 |
| Patch chồng lộ sạch | $S\le P/2$ | 40 ≤ 50: lộ |

## Biểu diễn

| Cần tính | Công thức | Thử nhanh |
|---|---|---|
| Tầm nhớ EMA | $1/(1-m)$ | 0.996 → 250 bước |
| Smooth L1 | $r^2/2$ nếu $\lvert r\rvert\le1$, ngoài ra $\lvert r\rvert-1/2$ | $\rho(2)=1.5$ |
| $\mathcal L_{var}$ khi sụp hẳn | $\gamma-0.01$ | 0.99 |
| Cận chống sụp | $B_A=\mathbb E\,\rho((a-a')/2)$ | $R_A<B_A$ ⇒ không sụp |
| $R^2$ từ MSE | $1-\mathrm{MSE}/\mathrm{Var}$ | 0.05 trên mốc 1.10 → 0.95 |

## Chuyển động và thời gian

| Cần tính | Công thức | Thử nhanh |
|---|---|---|
| Đổi hệ | $p^A = Rp^B+t$ | luôn viết chỉ số hệ |
| Dịch chuyển giả do quay đầu | $2r\sin(\theta/2)\approx r\theta$ | 0.5 m, 20° → 17 cm |
| Góc giữa hai phép quay | $\arccos\frac{\mathrm{tr}(R_1^\top R_2)-1}{2}$ | trace 3 → 0° |
| Thiên lệch tích luỹ | $Kb$ | 250 bước → 250 lần |
| Nhiễu tích luỹ | $\sigma\sqrt K$ | 250 bước → 15.8 lần |
| Cổng hằng $G$ nhớ | $-1/\ln(1-G)$ bước | 0.269 → 3.2 |
| Kalman một chiều | $K=P^-/(P^-+R)$ | bằng nhau → 0.5 |
| Tham số LSTM | $4[(n+h)h+2h]$ | 220, 512 → 1,503,232 |

## Thống kê

| Cần tính | Công thức | Thử nhanh |
|---|---|---|
| SE của tỉ lệ | $\sqrt{p(1-p)/n}$ | 21/25 → 0.073 |
| Giảm tương đối | (cũ − mới)/cũ | 11.2 → 9.04: 19.3% |
| Phương sai của hiệu | $\mathrm{Var}X+\mathrm{Var}Y-2\mathrm{Cov}$ | so theo cặp |

## Phản xạ khi đọc một paper mới

1. Đích của loss có đổi theo mạng không? Có → tìm cơ chế chống sụp.
2. Đầu vào của predictor có chứa phần đáp án không? → thử đổi mẫu bị che.
3. $z$ có thể gian lận bằng cách nào? → cổ chai, bối cảnh, tương lai.
4. Nhiễu nào đi kèm hành động? → nhãn đúng hệ, đưa nhiễu cho FDM, đối kháng, nhất quán.
5. Một bước đúng thì cả chuỗi có đúng không? → thiên lệch nhân $K$.
6. Đo bằng probe hay bằng tác vụ? Hai cái có mâu thuẫn không?
7. Ablation đổi đúng một thứ chưa? Mốc nào? Phương sai của cái gì?
8. Tác giả tự nhận chưa đo điều gì?
