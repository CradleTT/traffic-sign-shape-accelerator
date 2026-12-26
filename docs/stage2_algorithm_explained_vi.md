# Giải thích thuật toán Stage 2: parallel shape recognition

Tài liệu này giải thích toàn bộ thuật toán Stage 2 đúng theo RTL hiện tại (`integral_projection_unit.v`, `multiplierless_extent_unit.v`, `hardware_shape_decision.v`, `stage2_top.v`) và golden model (`golden_model/stage2_golden.py`, hàm `decide()`). Với mỗi bước, tài liệu nói rõ ba điều: bước đó làm gì, vì sao chọn cách đó, và chỗ nào về toán học cần phép nhân hoặc chia thì phần cứng thay bằng gì.

Các con số ví dụ trong tài liệu là tính tay để minh họa. Kết quả đo thật (34/40 = 85 % trên tập ảnh nền sạch, RTL khớp bit với golden model) lấy từ README.

---

## 0. Tổng quan: Stage 2 nhận gì và trả gì

**Đầu vào** là luồng edge từ Stage 1, mỗi clock một pixel, theo thứ tự raster:
- `edge_valid`, `edge_pixel` (1 bit), `edge_x[6:0]`, `edge_y[6:0]`.
- Vùng hợp lệ là x, y = 2..125 (124 × 124 pixel). Lý do: hai lần cửa sổ 3×3 (Gaussian rồi Gradient) mỗi lần mất 1 pixel viền.

**Đầu ra** là `shape_class[2:0]`, tính một lần sau khi có xung `frame_end`:
- `000` none, `001` tam giác, `010` tròn, `011` vuông / chữ nhật, `100` thoi, `101` bát giác, `111` uncertain.

Stage 2 chia làm hai pha.

| Pha | Khi nào | Khối | Làm gì |
|-----|---------|------|--------|
| **Pha 1: thu đặc trưng** | Trong lúc ảnh chạy qua (16.384 clock) | integral projection unit **song song** với multiplierless extent unit | Mỗi pixel edge cập nhật các bộ đếm và mảng theo hàng / cột |
| **Pha 2: quyết định** | Sau `frame_end`, khoảng 40 clock (26 đến 71) | hardware shape decision (FSM nhỏ) | Đọc các mảng, lọc nền, đo độ rộng hàng, chạy cây quyết định |

### Vì sao chọn kiến trúc này

Ý tưởng chính là **không lưu ảnh edge** (không có frame buffer). Thay vì nhớ 124 × 124 = 15.376 bit edge rồi xử lý sau, Stage 2 chỉ giữ những con số tóm tắt theo từng hàng và từng cột:

| Cách | Bộ nhớ cần | Số lần đọc ảnh |
|------|------------|----------------|
| Lưu toàn bộ ảnh edge rồi phân tích | 15.376 bit + logic duyệt ảnh lần 2 | 2 lượt |
| **Tóm tắt theo hàng / cột (cách đang dùng)** | 128 × 8 (P_H) + 128 × 8 (P_V) + 128 × (7 + 7 + 1) (RL, RR, HAS) ≈ 3,9 kbit | **1 lượt** |

Vì đặc trưng được tính ngay lúc pixel đi qua, kết quả có ngay khoảng 40 clock sau pixel cuối. Không phải đọc lại ảnh.

Các thuật toán nhận dạng hình dạng phổ biến khác **không** được chọn vì chúng cần bộ nhân hoặc bộ nhớ lớn:

| Thuật toán | Vì sao không hợp với đồ án này |
|------------|--------------------------------|
| Hough transform (tìm đường thẳng, đường tròn) | Cần `x·cosθ + y·sinθ` cho từng pixel và từng góc (rất nhiều phép nhân), cùng một mảng accumulator lớn |
| Image moments (Hu moments) | Cần `x²`, `y²`, `x·y` cho mỗi pixel và phép chia khi chuẩn hóa |
| Template matching / CNN | Cần MAC (nhân-cộng) và bộ nhớ trọng số, tức là DSP |
| Contour tracing + đếm đỉnh | Cần lưu toàn ảnh edge và duyệt nhiều lượt |

Cách đang dùng (integral projection + extent theo hàng) chỉ cần **bộ đếm, bộ cộng, bộ so sánh và dịch bit**. Đó là lý do nó đạt 0 DSP và 1 pixel/clock.

---

## 1. Integral projection unit (khối hình chiếu tích phân)

### 1.1 Thuật toán

Hình chiếu tích phân đếm số pixel edge theo hàng và theo cột:

- `P_H[y]` = số pixel edge trên hàng y (hình chiếu ngang).
- `P_V[x]` = số pixel edge trên cột x (hình chiếu dọc).
- `max_ph = max(P_H)`, `max_pv = max(P_V)`.

Ví dụ: một biển vuông có viền rộng 100 px. Hàng chứa cạnh trên có `P_H` khoảng 100, còn hàng ở giữa chỉ có 2 đến 4 pixel edge (cạnh trái và cạnh phải). Một cột điện mảnh hoặc vài điểm nhiễu ở nền chỉ cho `P_H` hoặc `P_V` rất nhỏ.

### 1.2 Vì sao dùng

Hình chiếu cho biết **vùng nào thật sự chứa vật thể**. Bước lọc nền (mục 3.1) dùng nó để cắt bỏ các hàng / cột chỉ có vài pixel nhiễu. Nếu dùng khung bao thô `Xmin..Xmax`, một chấm nhiễu ở góc ảnh cũng đủ kéo khung ra hết ảnh.

### 1.3 Cách làm trong phần cứng (không nhân, không chia)

**P_H (đếm theo hàng):**
- Bộ đếm `row_cnt` cộng thêm `edge_pixel` (0 hoặc 1) mỗi clock: `row_sum = row_cnt + e`.
- Khi đến cột cuối (`x == X_LAST = 125`), ghi `row_sum` vào `P_H[y]` và xóa bộ đếm về 0.
- Chỉ cần **một bộ cộng 8 bit**.

**P_V (đếm theo cột):**
- Mỗi clock làm read-modify-write: `P_V[x] <= P_V[x] + e`.
- Mẹo: ở hàng hợp lệ đầu tiên (`y == 2`), mạch **ghi đè** `P_V[x] <= e` thay vì cộng. Nhờ vậy không cần một vòng xóa mảng 128 clock trước mỗi frame.

**Đánh địa chỉ:**
- Mảng được đánh địa chỉ thẳng bằng `x` hoặc `y`.
- Không có địa chỉ dạng `y × 128 + x`, nên không cần phép nhân địa chỉ.

**max:**
- Mỗi lần có giá trị mới thì so sánh: `if (row_sum > max_ph) max_ph <= row_sum`.
- Chỉ là **một bộ so sánh và một thanh ghi**.

**Độ rộng bit:**
- Mỗi hàng có tối đa 124 pixel edge, nên 8 bit là đủ (tối đa 255).

---

## 2. Multiplierless extent unit (khối biên ngang theo hàng)

### 2.1 Thuật toán

Với mỗi hàng y, khối ghi lại ba giá trị:

- `RL[y]` = tọa độ x của pixel edge **trái nhất** trên hàng.
- `RR[y]` = tọa độ x của pixel edge **phải nhất** trên hàng.
- `HAS[y]` = 1 nếu hàng có ít nhất một pixel edge.

Độ rộng của vật thể tại hàng y là `RR[y] − RL[y] + 1`.

Khối cũng tính khung bao toàn cục `Xmin/Xmax/Ymin/Ymax` và `N_pixels`. Các giá trị này hiện chỉ dùng để debug và báo cáo; cây quyết định không dùng chúng, và synthesis sẽ loại bỏ phần mạch này nếu chúng không được nối ra ngoài.

### 2.2 Vì sao dùng

**Biên dạng độ rộng theo chiều cao** (width profile) là đặc trưng phân biệt hình dạng rất tốt:

| Hình | Độ rộng khi đi từ đỉnh xuống giữa |
|------|-----------------------------------|
| Tam giác (đỉnh trên) | Tăng tuyến tính từ 0, ở giữa chỉ bằng 1/2 đáy |
| Thoi | Tăng tuyến tính từ 0, ở giữa bằng 100 % |
| Tròn | Tăng nhanh theo căn bậc hai: `2·√(t(1−t))` |
| Bát giác | Bắt đầu từ khoảng 41 % (cạnh trên phẳng), rồi tăng |
| Vuông | Luôn bằng 100 % |

Biển báo thật có viền dày nên Stage 1 cho ra **hai đường edge** (mép ngoài và mép trong viền). Lấy pixel trái nhất và phải nhất trên hàng thì luôn ra **mép ngoài**, tức đúng đường bao hình dạng. Các edge bên trong (chữ, hình vẽ trong biển) không ảnh hưởng. Đây là ưu điểm lớn so với việc đếm pixel.

### 2.3 Cách làm trong phần cứng

Toàn bộ khối chỉ dùng thanh ghi, mux và bộ so sánh; không có phép tính số học nặng.

- `row_l`: nhận giá trị `x` ở pixel edge đầu tiên của hàng (khi `row_has` còn bằng 0), sau đó giữ nguyên. Đây chỉ là một mux, không có phép tính.
- `row_r`: nhận `x` ở **mỗi** pixel edge, nên cuối hàng nó giữ giá trị x của edge cuối cùng. Cũng chỉ là một mux.
- Cuối hàng ghi `RL[y]`, `RR[y]`, `HAS[y]` vào LUTRAM.
- Khung bao toàn cục: bốn bộ so sánh 7 bit (`in_x < x_min`, ...).
- `N_pixels`: một bộ đếm 15 bit.

---

## 3. Hardware shape decision (cây quyết định phần cứng)

FSM: `S_IDLE → S_LO → S_HI → S_CHECK → S_SAMPLE → S_DECIDE → S_DONE`. Mỗi clock đọc một địa chỉ mảng (LUTRAM đọc bất đồng bộ).

### 3.1 Bước 1: lọc nền bằng integral projection (S_LO, S_HI)

**Thuật toán:**
- Ngưỡng hàng: `thr_h = max(1, max_ph × 1/8)`. Ngưỡng cột `thr_v` tính tương tự từ `max_pv`.
- `y0` = hàng **đầu tiên** có `P_H ≥ thr_h`; `y1` = hàng **cuối cùng** có `P_H ≥ thr_h`.
- `x0`, `x1` tìm tương tự trên `P_V`.
- Kích thước vật thể: `W = x1 − x0 + 1`, `H = y1 − y0 + 1`.

**Vì sao:**
- Hàng / cột có vật thể thật thì có nhiều pixel edge.
- Hàng / cột chỉ có nhiễu hoặc một cột điện mảnh thì có rất ít.
- Ngưỡng **tương đối** (1/8 của max) giúp thuật toán tự thích nghi với kích thước biển: biển to thì max lớn, ngưỡng cũng lớn theo.
- `max(1, …)` để khi `max < 8` (ngưỡng dịch ra 0) mạch không giữ lại các hàng trống.
- Hệ số 1/8 (`TRIM_SHIFT = 3`) được chọn bằng thực nghiệm trên golden model.

**Chỗ cần phép nhân / chia và cách thay:**

`max × 1/8` về toán là phép chia cho 8. Vì 8 = 2³, phép chia này chính là **dịch phải 3 bit**:

```
thr_h = max_ph >> 3          // RTL: th_h_raw = max_ph >> TRIM_SHIFT
```

Trong FPGA, dịch bit với số bước cố định chỉ là **nối dây lệch đi 3 vị trí**: 0 LUT, 0 delay. Bit thấp bị bỏ, nghĩa là làm tròn xuống (floor).

Ví dụ: `max_ph = 100 = 0110_0100₂`.
- `100 >> 3 = 0000_1100₂ = 12`.
- Giá trị chính xác là 12,5, sai số 0,5 do làm tròn xuống. Hàng nào có từ 12 pixel edge trở lên thì được giữ.

`max(1, x)` là một bộ so sánh với 0 và một mux.

**Cách quét:**
- `S_LO` tăng `y0` (và `x0`) từ 2 lên cho đến khi gặp giá trị vượt ngưỡng.
- `S_HI` giảm `y1` (và `x1`) từ 125 xuống.
- Hàng và cột quét song song (hai cổng đọc `rd_row`, `rd_col`).
- Chỉ cần bộ đếm ±1 và bộ so sánh `≥`.

**Phép trừ cho W, H:**
- `W = x1 − x0 + 1` là phép trừ, tức một bộ cộng với số bù 2. Không phải phép nhân.

### 3.2 Bước 2: kiểm tra kích thước và tỉ lệ khung (S_CHECK)

**Thuật toán:**
1. Không có edge (`max_ph == 0`), hoặc `W < 16`, hoặc `H < 16` → `000 none`. Vật quá nhỏ thì không đủ pixel để đo hình dạng tin cậy.
2. `W / H > 2` hoặc `H / W > 2` → `111 uncertain`. Biển báo thông dụng (tam giác, tròn, vuông, thoi, bát giác) có tỉ lệ khung gần 1:1. Khung quá dẹt là dấu hiệu đối tượng không phải biển, hoặc biển bị che / cắt.

**Chỗ cần phép chia và cách thay:**

`W / H > 2` cần phép chia. Nhân chéo hai vế với H (H > 0 nên chiều bất đẳng thức không đổi):

```
W / H > 2   ⇔   W > 2·H   ⇔   W > (H << 1)
```

`H << 1` là dịch trái 1 bit, chỉ là nối dây. Sau đó còn **một bộ so sánh 9 bit**.

Ví dụ: W = 90, H = 40.
- `H << 1 = 80`, và `90 > 80` → `111 uncertain`.
- Kiểm tra lại bằng chia: 90 / 40 = 2,25 > 2. Hai cách cho cùng kết quả.

`W < 16` là so sánh với hằng số, tương đương kiểm tra các bit cao của W.

### 3.3 Bước 3: lấy mẫu độ rộng hàng (S_SAMPLE)

**Thuật toán:**
- Lấy 4 hàng mẫu ở các vị trí 1/16, 1/8, 1/4, 1/2 chiều cao, tính từ đỉnh `y0`.
- Tại mỗi vị trí, đọc 5 hàng liên tiếp (±2 hàng quanh vị trí đó).
- Với mỗi hàng, tính độ rộng **đã kẹp vào khung [x0, x1]**:

```
cl    = max(RL[y], x0)
cr    = min(RR[y], x1)
width = cr − cl + 1    (bằng 0 nếu HAS[y] = 0 hoặc cr < cl)
```

- Lấy max của 5 độ rộng, được `r1`, `r2`, `r4`, `r8` (chỉ số k nghĩa là vị trí k/16 chiều cao).

**Vì sao:**
- **Vì sao lấy mẫu gần đỉnh:** phần đỉnh là chỗ các hình khác nhau nhiều nhất (xem bảng ở mục 3.4). Từ giữa xuống đáy, đa số hình đều rộng gần 100 %.
- **Vì sao lấy max trong ±2 hàng:** đường edge có thể bị đứt vài pixel do nhiễu, và vị trí lấy mẫu bị làm tròn. Lấy max của 5 hàng giúp kết quả ổn định hơn.
- **Vì sao kẹp vào [x0, x1]:** nếu một hàng có thêm một chấm nhiễu ở ngoài vùng biển, `RL` hoặc `RR` bị kéo ra xa. Kẹp lại bảo đảm độ rộng không vượt quá khung đã lọc nền.

**Chỗ cần phép nhân / chia và cách thay:**

Vị trí lấy mẫu về toán là `y0 + H × k / 16`. Đồ án **chọn cố ý** các tỉ lệ là lũy thừa của 2, nên mỗi vị trí chỉ là một phép dịch phải:

| Vị trí | Công thức toán | Phần cứng |
|--------|----------------|-----------|
| 1/16 H | H × 1/16 | `H >> 4` |
| 1/8 H | H × 2/16 | `H >> 3` |
| 1/4 H | H × 4/16 | `H >> 2` |
| 1/2 H | H × 8/16 | `H >> 1` |

Trong RTL: `h_sh = h >> (4 − kidx)` với `kidx = 0..3`. Đây là một **barrel shifter nhỏ** (mux 4 đầu vào), không cần bộ chia. Sau đó cộng: `y_raw = y0 + h_sh + j`.

Ví dụ: H = 100, y0 = 14.
- `100 >> 4 = 6`, `100 >> 3 = 12`, `100 >> 2 = 25`, `100 >> 1 = 50`.
- Các hàng mẫu là 20, 26, 39, 64, mỗi hàng đọc thêm ±2.
- Giá trị chính xác là 6,25 / 12,5 / 25 / 50. Sai số làm tròn tối đa dưới 1 hàng, và cửa sổ ±2 hàng đã bao phủ sai số này.

Nếu chọn vị trí như 1/3 chiều cao thì phải chia cho 3 (hoặc nhân với 0,333…), tức cần bộ chia hay bộ nhân thật. Đó là lý do đồ án chỉ dùng các tỉ lệ 2⁻ⁿ.

**Các phép còn lại:**
- `max(RL, x0)`, `min(RR, x1)`, `max(width, best)`: mỗi phép là **một bộ so sánh và một mux**.
- `cr − cl + 1`: một bộ trừ 7 bit.
- Kẹp `y` vào [y0, y1]: hai bộ so sánh. RTL cộng thêm 2 vào cả hai vế để tránh số âm khi `yc − 2 < 0`.

### 3.4 Bước 4: cây quyết định (S_DECIDE)

#### 3.4.1 Đặc trưng lý thuyết

Bảng dưới cho tỉ lệ `r / W` của **hình lý tưởng** (đường bao ngoài, đỉnh nằm trên), tính theo hình học:

| Hình | r1 / W (1/16 H) | r2 / W (1/8 H) | r4 / W (1/4 H) | r8 / W (1/2 H) |
|------|-----------------|----------------|----------------|----------------|
| Tam giác (đỉnh trên) | 0,06 | 0,13 | 0,25 | **0,50** |
| Vuông | **1,00** | 1,00 | 1,00 | 1,00 |
| Thoi | 0,13 | **0,25** | 0,50 | 1,00 |
| Bát giác đều | 0,54 | 0,66 | 0,91 | 1,00 |
| Tròn | 0,48 | 0,66 | 0,87 | 1,00 |

Công thức dùng để tính bảng (t = vị trí / H):
- Tam giác: `t`.
- Thoi: `2t` (khi t ≤ 1/2).
- Tròn: `2·√(t(1 − t))`.
- Bát giác đều cạnh phẳng ở trên: `0,414 + 2t` (khi t ≤ 0,293).

#### 3.4.2 Thứ tự cây quyết định và vì sao

| Thứ tự | Điều kiện | Kết quả | Vì sao |
|--------|-----------|---------|--------|
| 1 | `r8 / W < 13/16` (0,81) | `001` tam giác | Chỉ tam giác hẹp ở giữa chiều cao (0,5); mọi hình khác đạt khoảng 1,0. Tam giác ngược (biển "nhường đường") cũng có r8 = 0,5 nên cũng rơi vào nhánh này. |
| 2 | `r1 / W ≥ 11/16` (0,69) | `011` vuông | Chỉ hình vuông rộng gần hết ngay sát đỉnh. Tròn và bát giác chỉ khoảng 0,5. |
| 3 | `r2 / W < 7/16` (0,44) | `100` thoi | Thoi còn rất hẹp ở 1/8 chiều cao (0,25); tròn và bát giác khoảng 0,66. |
| 4 | `r4 / W < 14/16` (0,875) | `101` bát giác | Phân biệt bát giác với tròn. |
| 5 | còn lại | `010` tròn | |

Cây được xếp theo thứ tự **từ đặc trưng tách biệt rõ nhất đến yếu nhất**. Mỗi nút chỉ cần tách các hình còn lại sau những nút trước.

Các ngưỡng 13, 11, 7, 14 **không** lấy từ bảng lý thuyết. Chúng được chọn bằng grid search (`golden_model/tune_decision.py`, thử q = 1..16 cho mỗi nút) trên ảnh GTSRB / VNTS thật, vì edge thật dày hơn và có nhiễu so với hình lý tưởng. Bảng lý thuyết chỉ giải thích **vì sao mỗi nút có thể tách được**.

**Lưu ý trung thực về nhánh tròn / bát giác:**
- Theo bảng, tròn và bát giác đều có r4 rất gần nhau (0,87 và 0,91).
- Bát giác lý tưởng thậm chí còn rộng hơn tròn ở 1/4 H, nên về lý thuyết hai hình gần như không tách được bằng r4.
- Ngưỡng `14/16` hoạt động trên dữ liệu thật nhờ khác biệt nhỏ do viền và góc cắt, nhưng biên an toàn rất nhỏ.
- Bằng chứng: hình bát giác đều vẽ tổng hợp bị xếp thành tròn (đã ghi trong `docs/stage2_design.md`). Trong danh sách ảnh sai của tập 40 ảnh (README), `cir_03` (tròn) bị nhận thành bát giác, và `dia_16` (thoi) cũng rơi vào nhánh bát giác.
- Đây là điểm yếu nhất của cây quyết định. Nên nêu rõ trong báo cáo.

#### 3.4.3 Thay phép chia `r / W` bằng dịch bit và bộ cộng

Điều kiện gốc là `r / W < q / 16` (q là hằng số 13, 11, 7 hoặc 14). Có hai chỗ cần thay:

**Bước a: bỏ phép chia.** Nhân hai vế với `16·W` (W > 0 nên chiều bất đẳng thức không đổi):

```
r / W < q / 16    ⇔    16·r < q·W    ⇔    (r << 4) < q·W
```

- `16·r = r << 4`: dịch trái 4 bit (nối dây thêm 4 số 0 vào cuối), RTL viết `{r8, 4'b0000}`.
- Mẫu số được chọn là 16 = 2⁴ cũng **cố ý**: để vế trái chỉ là phép dịch. Độ phân giải ngưỡng là 1/16 = 6,25 %, đủ mịn cho các khoảng cách giữa các hình trong bảng 3.4.1.

**Bước b: bỏ phép nhân `q·W`.** Vì q là **hằng số** (tham số module), phân tích q thành tổng các lũy thừa của 2 theo các bit 1 trong biểu diễn nhị phân:

| q | Nhị phân | q·W bằng shift-add | Số bộ cộng |
|---|----------|--------------------|------------|
| 13 (`Q_MID`) | `01101` | `(W << 3) + (W << 2) + W` | 2 |
| 11 (`Q_TOP`) | `01011` | `(W << 3) + (W << 1) + W` | 2 |
| 7 (`Q_DIA`) | `00111` | `(W << 2) + (W << 1) + W` | 2 |
| 14 (`Q_OCT`) | `01110` | `(W << 3) + (W << 2) + (W << 1)` | 2 |

Trong RTL, hàm `mul_q` lặp qua 5 bit của q: `if (q[b]) mul_q = mul_q + (v << b)`.
- Vì q là hằng số, công cụ synthesis biết trước bit nào bằng 1 và chỉ sinh ra **các bộ cộng cố định**.
- Mạch không có bộ nhân và không dùng DSP.
- Hàm này viết bằng `+` và `<<`, không có ký tự `*`.

Tổng cộng: 4 nút × 2 bộ cộng 13 bit, cộng 4 bộ so sánh 13 bit.

(Có thể tiết kiệm thêm bằng biểu diễn CSD, ví dụ `7W = (W << 3) − W` chỉ cần 1 bộ trừ. RTL hiện tại chưa dùng cách này vì lợi ích rất nhỏ.)

**Độ rộng bit:**
- W, r ≤ 124 cần 8 bit (`DW = 8`).
- `(r << 4) ≤ 1984` và `q·W ≤ 15 × 124 = 1860`, nên dùng 13 bit (`MW = 13`). Đủ, không tràn.

**Ví dụ số đầy đủ.** Một biển tam giác sau khi lọc nền có `W = 100`, `H = 90`. Giả sử đo được `r8 = 52`.

```
Vế trái:  r8 << 4 = 52 << 4 = 832
          (52 = 0011_0100b  ->  0011_0100_0000b = 832)

Vế phải:  13·W = (100 << 3) + (100 << 2) + 100
               = 800 + 400 + 100 = 1300

So sánh:  832 < 1300  ->  shape_class = 001 (tam giác)
```

Kiểm tra lại bằng số thực: 52 / 100 = 0,52 < 13/16 = 0,8125. Hai cách cho cùng kết quả.

Phép biến đổi này là **tương đương chính xác** (không phải xấp xỉ), vì cả hai vế đều là số nguyên và không có làm tròn. Phần xấp xỉ duy nhất là việc chọn ngưỡng theo bước 1/16.

---

## 4. Tổng kết: mọi chỗ "cần nhân / chia" trong Stage 2 và cách thay

| # | Phép toán theo lý thuyết | Thay bằng | Phần cứng | Chính xác hay xấp xỉ |
|---|--------------------------|-----------|-----------|----------------------|
| 1 | Địa chỉ ảnh `y × 128 + x` | Không cần, vì mảng đánh địa chỉ thẳng bằng x hoặc y (không có frame buffer) | Không có | Chính xác |
| 2 | Ngưỡng lọc nền `max × 1/8` | `max >> 3` | Nối dây | Xấp xỉ (floor, sai < 1) |
| 3 | Tỉ lệ khung `W / H > 2` | `W > (H << 1)` | 1 bộ so sánh | **Chính xác** |
| 4 | Vị trí lấy mẫu `H × k / 16` | `H >> 4`, `>> 3`, `>> 2`, `>> 1` | Mux dịch 4 đầu vào + bộ cộng | Xấp xỉ (floor, sai < 1 hàng, bù bằng cửa sổ ±2 hàng) |
| 5 | Tỉ lệ độ rộng `r / W < q / 16` | `(r << 4) < q·W` | Nối dây + bộ so sánh | **Chính xác** |
| 6 | Nhân hằng `q·W` | Tổng các `W << b` theo bit 1 của q | 2 bộ cộng mỗi nút | **Chính xác** |
| 7 | Đếm `P_H`, `P_V`, `N_pixels` | Bộ đếm +1 | Bộ cộng | Chính xác |

Kết quả implementation trên Vivado 2024.2 (xc7k70tfbv676-1, 100 MHz): **0 DSP** cho toàn hệ thống. Tất cả phép xấp xỉ ở dòng 2 và 4 đã nằm sẵn trong golden model (Python dùng cùng phép dịch như RTL). Các ngưỡng được tune trên chính phiên bản xấp xỉ đó, và RTL khớp bit với golden model trên toàn bộ 40 ảnh test.

Một điều chưa làm: so sánh độ chính xác giữa phiên bản dùng phép chia số thực và phiên bản shift. Nếu báo cáo cần số liệu "approximate calculating làm giảm độ chính xác bao nhiêu %", có thể chạy thêm thí nghiệm này trên golden model.

---

## 5. Thời gian xử lý

| Pha | Số clock |
|-----|----------|
| Thu đặc trưng (song song với Stage 1, 1 pixel/clock) | 0 clock thêm, chạy cùng lúc ảnh đi qua |
| `S_LO` + `S_HI` (quét từ hai đầu) | Bằng số hàng / cột trống phía trên + phía dưới vật thể (hàng và cột quét song song) |
| `S_SAMPLE` | 4 vị trí × 5 hàng + 1 (thanh ghi địa chỉ hàng `y_smp_r`) = 21 |
| `S_CHECK`, `S_DECIDE`, ... | Vài clock |
| **Tổng sau `frame_end`** | **Trung bình 40 clock** (26 đến 71 trên 40 ảnh test; trường hợp xấu nhất 250) |

Ở 100 MHz, 40 clock tương đương khoảng 0,4 µs. Toàn bộ một ảnh mất khoảng 16.436 clock, tức khoảng 164 µs.
