**Một câu:** học mã hành động từ video góc nhìn thứ nhất, buộc mã giữ chuyển động cổ tay và nhả chuyển động đầu.

## Vấn đề

Camera gắn trên đầu nên thay đổi trong ảnh trộn hai nguồn: tay và đầu. Mã học bằng cách đoán khung hình tương lai sẽ chở cả hai. Để dạy robot, chỉ cần phần tay [[ego:2]].

## Cách làm

1. **Slot:** đặc trưng DINOv2 đóng băng → gom thành $K$ slot theo vật thể. Hai loss: tái tạo đặc trưng khung hiện tại, và đoán patch nào ở khung sau giống patch hiện tại [[ego:3]]. Loss tương đồng tính **giữa các patch**, không phải giữa các slot. Xong thì đóng băng.
2. **IDM + truy vấn tay:** mỗi tay một truy vấn, gom đặc trưng ở từng khung; $z = f(q_{t+\Delta}-q_t)$, 128 chiều [[ego:3]].
3. **FDM:** đoán slot tương lai từ $(S_t, z_t, n_t)$, với $n_t$ là chuyển động đầu đo được [[ego:3]].
4. **Giám sát tay:** chỗ cần nhìn ($\mathcal L_{hand}$, theo keypoint) và chuyển động cần đọc ra ($\mathcal L_{action}$, tịnh tiến và quay của hai cổ tay trong hệ đầu lúc trước) [[ego:4]].
5. **Bền với camera:** đối kháng bằng GRL và nhất quán góc nhìn [[ego:4]].

Lúc dùng chỉ cần hai ảnh RGB; không cần tư thế tay hay đầu [[ego:3]].

$$\mathcal L = \lambda_{fdm}\mathcal L_{fdm}+\lambda_{hand}\mathcal L_{hand}+\lambda_{action}\mathcal L_{action}+\lambda_{adv}\mathcal L_{adv}+\lambda_{inv}\mathcal L_{inv}$$

## Kết quả

- **LARYBench:** tốt nhất ở cả sáu cột trong tám mô hình; độ chính xác trung bình 67.85%, MSE trung bình 0.391 [[ego:6]].
- **Đọc chuyển động tay:** $R^2 = 0.5343$; GeoLAM 0.4312; LAOM 0.0564 [[ego:7]].
- **LIBERO** (thành công, %) [[ego:7]]:

| | Spatial | Object | Goal |
|---|---|---|---|
| BC trực tiếp | 59.27 | 41.07 | 51.60 |
| GeoLAM | 74.33 | 65.87 | 67.47 |
| EgoLAM | **81.40** | **77.33** | **79.40** |

Trung bình ba bộ: +28.73 pp so với BC [[ego:8]].

## Đọc phản biện

- Loss chuyển động tay là giám sát thật, có nhãn. Đây không phải phương pháp hoàn toàn không nhãn; nó thay nhãn robot bằng nhãn tay người.
- Dữ liệu 1056.9 giờ tính theo lưới lấy mẫu, có thể đếm một đoạn video nhiều lần [[ego:5]].
- Lợi thế khi quay đầu nhiều chỉ thấy ở tịnh tiến, và nhóm đó cũng có đầu tịnh tiến nhiều hơn [[ego:12]].
- Đích cổ tay dạy policy tốt hơn cả mã $z$, nhưng mới thử trên hai tác vụ [[ego:12]].

## Tự hỏi

1. Nếu người đeo đứng yên đầu hoàn toàn, thành phần nào của mô hình thành thừa?
2. Vì sao phải trừ mã của cặp khung giống nhau khi tính IC?
3. Vật bị tay che khuất thì truy vấn tay còn gom được gì?
