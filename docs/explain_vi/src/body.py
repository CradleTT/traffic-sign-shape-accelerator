from svg import *
FN=[0]
def fig(c,cap,w='100%'):
    FN[0]+=1
    inner=c if c.startswith('<svg') else f'<img src="{c}" style="width:{w}">'
    return f'<figure>{inner}<figcaption><b>Hình {FN[0]}.</b> {cap}</figcaption></figure>'
def tb(head,rows,cls='',cap=None):
    h=''.join(f'<th>{x}</th>' for x in head)
    b=''.join(f'<tr{" class=pick" if r[0].startswith("*") else ""}>'+''.join(f'<td>{x.lstrip("*") if i==0 else x}</td>' for i,x in enumerate(r))+'</tr>' for r in rows)
    return (f'<p class=tc>{cap}</p>' if cap else '')+f'<table class="{cls}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'
def src(t): return f'<div class=src><b>Lựa chọn này từ đâu ra?</b> {t}</div>'
def note(t): return f'<div class=note>{t}</div>'
P=[]
a=P.append

a('''<section class=cover><p class=kicker>Tài liệu giải thích đồ án</p>
<h1 class=title>Hệ thống phần cứng nhận dạng hình dạng biển báo giao thông</h1>
<p class=sub>Design and Implementation of a Accelerator Traffic Sign Shape Recognition System</p>
<p class=lead>Từng khối hoạt động thế nào, dùng thuật toán gì, và vì sao chọn thuật toán đó thay vì thuật toán khác.</p>
<div class=facts><div><b>1 pixel/clock</b><span>đọc ảnh một lượt, không lưu ảnh cạnh</span></div><div><b>0 DSP</b><span>chỉ dịch bit, cộng, trừ, so sánh</span></div><div><b>100 MHz</b><span>đạt timing trên Kintex-7, WNS +0,842 ns</span></div><div><b>34/40 ảnh đúng</b><span>85 % trên tập ảnh nền sạch</span></div></div>
<p class=foot>Nội dung bám theo RTL và golden model ngày 26/12/2026. Thuật ngữ kỹ thuật giữ nguyên tiếng Anh.</p></section>''')
a('<section class=toc><h2 class=nonum>Mục lục</h2>@@TOC@@</section>')

a('<h1>1. Bức tranh toàn cảnh</h1>')
a('''<h2>1.1 Bài toán</h2><p>Đầu vào là một ảnh xám 128×128, mỗi pixel 4 bit (0 là đen, 15 là trắng), trong ảnh có một biển báo. Đầu ra là một mã 3 bit cho biết biển báo hình gì:</p>''')
a(tb(['shape_class','Ý nghĩa','shape_class','Ý nghĩa'],[['000','không có vật thể, hoặc quá nhỏ','100','thoi'],['001','tam giác','101','bát giác'],['010','tròn','110','để dành, chưa dùng'],['011','vuông / chữ nhật','111','không chắc chắn (khung quá dẹt)']]))
a('''<p>Toàn bộ việc này do mạch số tự làm. Không có CPU, không có phần mềm chạy bên trong. Mạch là một dây chuyền: pixel đi vào ở một đầu, mỗi clock một pixel, và mã hình dạng ra ở đầu kia.</p>
<h2>1.2 Ý tưởng chính</h2><p>Muốn biết hình dạng thì chỉ cần nhìn <b>đường viền</b>, và cụ thể hơn là nhìn xem <b>bề rộng của biển thay đổi thế nào từ đỉnh xuống giữa</b>. Tam giác hẹp ở đỉnh và mở dần. Hình vuông rộng ngay từ hàng đầu. Hình thoi hẹp ở đỉnh nhưng đến giữa thì rộng hết cỡ. Hệ thống đo đúng những bề rộng đó, qua hai giai đoạn:</p>
<ul><li><b>Stage 1</b> biến ảnh xám thành ảnh cạnh: mỗi pixel thành 1 bit, bằng 1 nếu nằm trên cạnh.</li><li><b>Stage 2</b> tóm tắt ảnh cạnh theo từng hàng và từng cột, rồi đo bề rộng ở 4 độ cao và đưa vào một cây quyết định.</li></ul>''')
a(fig(overall(),'Sơ đồ tổng thể. Màu vàng là khối có bộ nhớ, màu tím là khối điều khiển hoặc quyết định.'))
a(fig('f_stage1.png','Một ảnh test thật (tri_03) đi qua Stage 1. Ảnh cuối là thứ Stage 2 nhận được.','90%'))
a('''<h2>1.3 Bốn ràng buộc định hình mọi lựa chọn</h2><p>Phần lớn câu hỏi "vì sao không dùng thuật toán X" được trả lời bằng một trong bốn ràng buộc sau:</p>''')
a(tb(['Ràng buộc','Nghĩa là gì','Hệ quả khi chọn thuật toán'],[
['Không dùng <code>*</code> và <code>/</code>','Không có phép nhân, chia trong đường dữ liệu, nên 0 DSP','Hệ số phải là lũy thừa của 2, hoặc tổng vài lũy thừa của 2'],
['1 pixel mỗi clock','Khối nào cũng phải nhận pixel mới ở từng clock','Loại các thuật toán cần nhiều bước cho một pixel'],
['Đọc ảnh một lượt','Không lưu ảnh cạnh để duyệt lại','Loại các thuật toán phải quay lại xem pixel cũ'],
['Chấp nhận xấp xỉ có kiểm soát','approximate calculating là chủ ý','Mỗi xấp xỉ được đo bằng golden model viết bằng Python']]))
a('''<h2>1.4 Vài khái niệm cần nắm trước</h2>
<p><b>Thứ tự raster.</b> Ảnh được đọc như đọc sách: trái sang phải, trên xuống dưới. Pixel (x, y) có x là cột, y là hàng, cả hai đếm từ 0 đến 127.</p>
<p><b>Pipeline và latency.</b> Phép tính dài được cắt thành nhiều đoạn, giữa các đoạn đặt thanh ghi. Mỗi đoạn ngắn nên clock chạy nhanh được. Đổi lại, kết quả ra muộn vài clock; độ trễ đó gọi là latency. Tốc độ vẫn là 1 pixel/clock, giống dây chuyền lắp ráp.</p>
<p><b>Tín hiệu valid.</b> Đi kèm dữ liệu, bằng 1 khi dữ liệu là thật. Tọa độ x, y cũng đi kèm, nhờ vậy khối sau luôn biết mình đang cầm pixel nào.</p>
<p><b>Dịch bit thay cho nhân chia.</b> <code>a &lt;&lt; 2</code> là nhân 4, <code>a &gt;&gt; 3</code> là chia 8 bỏ phần dư. Dịch một số bước cố định chỉ là nối dây lệch đi, không tốn cổng logic nào.</p>
<h2>1.5 Cách đọc các mục "Lựa chọn này từ đâu ra?"</h2><p>Mỗi khối có một ô ghi rõ gốc của lựa chọn. Có ba loại, và khi bảo vệ nên phân biệt chúng:</p>
<ul><li><b>Ràng buộc phần cứng:</b> gần như bắt buộc nếu muốn 1 pixel/clock và 0 DSP.</li><li><b>Quyết định thiết kế:</b> tác giả chọn trước, dựa trên phân tích, không phải từ một cuộc so sánh trên dữ liệu.</li><li><b>Thực nghiệm:</b> con số lấy từ việc chạy golden model Python trên 40 ảnh thật. Các phương án thay thế chỉ được mô phỏng bằng Python (26/12/2026), chưa viết RTL. Chênh lệch 1 ảnh (2,5 %) chưa đủ để kết luận bên nào tốt hơn.</li></ul>''')

a('<h1>2. Stage 1: từ ảnh xám đến ảnh cạnh</h1>')
a('''<h2>2.1 Master FSM: khối điều khiển (<code>FSM.v</code>)</h2>
<h3>Nhiệm vụ</h3><p>Đây là khối status management, tức "nhạc trưởng" của hệ thống. Nó quyết định lúc nào đọc ảnh, đang đọc pixel nào, và báo khi nào hết ảnh.</p><h3>Cách hoạt động</h3>''')
a(fig(fsm(),'Năm trạng thái của master FSM và số clock ở mỗi trạng thái.'))
a('''<ul><li>Trong PREFILL và COMPUTE, mỗi clock FSM bật <code>rd_en</code>, tăng địa chỉ đọc và tăng tọa độ. Khi x đến 127 thì x quay về 0 và y tăng 1.</li>
<li>PREFILL là hai hàng đầu tiên. Lúc này line buffer chưa đủ 3 hàng nên chưa có kết quả hợp lệ. Tín hiệu điều khiển của PREFILL và COMPUTE giống nhau; tách ra để trạng thái phản ánh đúng việc pipeline đang làm.</li>
<li>FLUSH cần thiết vì khi đọc xong pixel cuối, các pixel cuối vẫn còn nằm trong pipeline. FSM chờ đến khi pixel cạnh cuối cùng (125, 125) đi ra.</li>
<li>Sau đó <code>frame_end</code> bật đúng 1 clock, ở clock thứ 16.396 tính từ lúc nhả reset. Đây là lệnh "ra quyết định đi" gửi cho Stage 2.</li></ul>
<h3>Thuật toán và lý do chọn</h3><p>Hai kỹ thuật ở đây là <b>máy trạng thái hữu hạn</b> và <b>bộ đếm tọa độ</b> (coordinate counters).</p>''')
a(tb(['Phương án','Ưu điểm','Vì sao không chọn'],[
['*FSM + bộ đếm (đang dùng)','Vài thanh ghi, đúng từng clock, tự chạy sau reset','Đang dùng'],
['CPU điều khiển qua thanh ghi','Linh hoạt, dễ đổi chương trình','Tốn cả một lõi CPU chỉ để đếm. Phiên bản đầu của đồ án đi theo hướng này và đã bỏ'],
['Tính địa chỉ <code>y×128 + x</code>','Không cần bộ đếm địa chỉ riêng','Với độ rộng bất kỳ thì cần phép nhân. Riêng 128 có thể ghép bit {y, x}, nhưng bộ đếm +1 đúng cho mọi kích thước ảnh']]))
a(src('Dùng FSM thay CPU là quyết định thiết kế, đi cùng định hướng thuần phần cứng. Tự chạy sau reset, xử lý một ảnh rồi dừng ở DONE cũng là quyết định của tác giả (01/12/2026).'))

a('''<h2>2.2 Image BRAM: bộ nhớ ảnh (<code>image_bram.v</code>)</h2>
<h3>Cách hoạt động</h3><p>Một mảng 16.384 ô, mỗi ô 4 bit, được nạp sẵn từ file <code>.hex</code>. Đưa địa chỉ vào ở clock này thì dữ liệu ra ở clock sau. Vì chậm 1 clock nên FSM cũng làm trễ <code>rd_en</code> đi 1 clock thành <code>pix_valid</code>, để valid và dữ liệu luôn khớp nhau.</p><h3>Lý do chọn</h3>''')
a(tb(['Phương án','Chi phí cho 65.536 bit','Nhận xét'],[
['*Block RAM (đang dùng)','2 khối RAMB36','Bộ nhớ có sẵn trong FPGA, không chiếm LUT'],
['LUT dùng làm RAM','Ít nhất 1.024 LUT (mỗi LUT chứa 64 bit)','Nhiều hơn toàn bộ thiết kế hiện tại (625 LUT)'],
['DDR ngoài chip','Cần bộ điều khiển bộ nhớ','Thừa cho một ảnh 8 KB, độ trễ lại không cố định']]))
a('''<p><b>Vì sao 4 bit mà không phải 8 bit?</b> Để tìm viền biển báo chỉ cần thấy sáng tối khác nhau, không cần 256 mức xám. Dùng 4 bit thì bộ nhớ ảnh và line buffer giảm một nửa, các bộ cộng cũng ngắn đi 4 bit. Cái giá là mất chi tiết ở vùng chuyển sáng tối nhẹ.</p>''')
a(src('4 bit là quyết định thiết kế ngay từ đầu. Chưa có thí nghiệm so độ chính xác giữa 4 bit và 8 bit, nên không nên nói "4 bit không làm giảm độ chính xác". Nên nói: 34/40 là kết quả đạt được với ảnh 4 bit.'))

a('''<h2>2.3 Line buffer: nhớ hai hàng gần nhất (<code>Line Buffer.v</code>)</h2>
<h3>Vấn đề cần giải quyết</h3><p>Bộ lọc 3×3 cần 3 pixel nằm chồng nhau ở 3 hàng. Nhưng pixel chỉ đến từng cái một, và pixel ngay phía trên nó đã đi qua từ 128 clock trước. Vậy phải nhớ lại hai hàng gần nhất.</p><h3>Cách hoạt động</h3>''')
a(fig(linebuf2(),'Line buffer nối vào cửa sổ 3×3. Pixel mới vào từ trái, cửa sổ dịch dần sang phải trong hình.'))
a('''<p>Mỗi line buffer là một RAM nhỏ, đánh địa chỉ theo cột. Tại cột đang xét, mạch làm hai việc trong một clock: <b>đọc giá trị cũ ra trước, rồi ghi giá trị mới vào chỗ đó</b>. Giá trị cũ của <code>lb1</code> chính là pixel hàng trên. Nó được đẩy tiếp vào <code>lb0</code> để hàng sau dùng làm "hàng trên nữa".</p>
<p>Vì đọc RAM mất 1 clock, <code>lb0</code> nhận dữ liệu muộn hơn <code>lb1</code> một nhịp. Nếu cứ để vậy thì ba pixel ra sẽ lệch cột. Mạch có thêm các thanh ghi trễ để cả ba thẳng cột. Tổng latency là 2 clock.</p><h3>Lý do chọn</h3>''')
a(tb(['Phương án','Bộ nhớ','Vì sao'],[
['*Hai line buffer (đang dùng)','2 × 128 × 4 = 1.024 bit','Vừa đủ thông tin cho cửa sổ 3×3, giữ được 1 pixel/clock'],
['Đọc lại từ bộ nhớ ảnh','Không thêm','Mỗi vị trí cần 5 đến 9 lần đọc, tốc độ giảm từng ấy lần'],
['Lưu cả ảnh trung gian','Khoảng 64.000 bit','Gấp hơn 60 lần line buffer mà không có lợi gì thêm'],
['Chuỗi 256 thanh ghi','1.024 flip-flop','Chạy được nhưng nhiều hơn hai lần số flip-flop của cả thiết kế (412)']]))
a(src('Ràng buộc phần cứng. Line buffer là cấu trúc chuẩn cho mọi bộ lọc cửa sổ chạy theo dòng pixel, không phải phát minh của đồ án; Shi và cộng sự (2019) mô tả đúng cách tổ chức này cho FPGA.'))

a('''<h2>2.4 Cửa sổ 3×3 (<code>Window_Gen.v</code>, <code>LBuffer_WinGen.v</code>)</h2>
<h3>Cách hoạt động</h3><p>Chín thanh ghi 4 bit xếp thành lưới 3×3. Mỗi clock, cả lưới dịch một cột và nhận cột mới từ line buffer. Vậy là mỗi clock có đủ 9 pixel quanh một điểm. Khi pixel mới nhất là (x, y) thì tâm cửa sổ là (x−1, y−1).</p>
<p><b>Xử lý viền ảnh.</b> Cửa sổ chỉ hợp lệ khi x ≥ 2 và y ≥ 2, nếu không nó sẽ vắt từ cuối hàng này sang đầu hàng kia. Các bộ đếm đi kèm loại những cửa sổ đó. Mỗi lần lọc 3×3 mất 1 pixel mỗi cạnh, nên ảnh từ 128×128 còn 126×126 sau Gaussian và 124×124 sau gradient. Tọa độ cạnh hợp lệ vì thế là 2 đến 125.</p><h3>Lý do chọn</h3>''')
a(tb(['Lựa chọn','Phương án khác','Vì sao'],[
['*Cửa sổ 3×3','5×5 hoặc lớn hơn','5×5 cần 4 line buffer thay vì 2, và 25 thanh ghi thay vì 9'],
['*Cắt bỏ viền','Thêm số 0 quanh ảnh, hoặc lặp lại pixel viền','Thêm số 0 tạo ra cạnh giả quanh ảnh. Lặp pixel cần thêm mạch chọn. Biển báo thường nằm giữa ảnh nên mất 2 pixel mỗi cạnh ít ảnh hưởng']]))
a(src('Lưới thanh ghi là ràng buộc phần cứng. Cắt viền, chấp nhận vùng 124×124, là quyết định của tác giả (01/12/2026).'))

a('''<h2>2.5 Gaussian cross: làm mượt ảnh (<code>Convolution_Engine.v</code>)</h2>
<h3>Vì sao phải làm mượt</h3><p>Dò cạnh là đo chênh lệch giữa các pixel lân cận. Nhiễu cũng là chênh lệch, nên dễ bị nhầm là cạnh. Làm mượt nghĩa là thay mỗi pixel bằng trung bình có trọng số của nó và hàng xóm, để nhiễu lẻ bị san phẳng.</p>
<h3>Thuật toán</h3><p>Bộ lọc dùng 5 điểm hình chữ thập, pixel giữa có trọng số 4, bốn hàng xóm có trọng số 1, tổng là 8:</p>
<div class=eq><table class=k><tr><td>0</td><td>1</td><td>0</td></tr><tr><td>1</td><td><b>4</b></td><td>1</td></tr><tr><td>0</td><td>1</td><td>0</td></tr></table><span>÷ 8</span><pre>s = (p11 << 2) + p01 + p10 + p12 + p21      // 0..120
g = (s + 4) >> 3                            // 0..15</pre></div>''')
a(fig(gauss(),'Đường dữ liệu của Gaussian cross: hai tầng thanh ghi, latency 2 clock.'))
a('''<p><b>Vì sao cộng 4?</b> <code>&gt;&gt; 3</code> bỏ phần dư, tức luôn làm tròn xuống. Cộng trước một nửa của 8 thì thành làm tròn đến số gần nhất. Ví dụ s = 47: 47/8 = 5,875. Không cộng thì ra 5, có cộng thì (47 + 4) &gt;&gt; 3 = 6.</p>
<p><b>Vì sao không cần mạch bão hòa?</b> Trường hợp lớn nhất là mọi pixel bằng 15: s = 120, và (120 + 4) &gt;&gt; 3 = 15. Kết quả không thể vượt 15.</p>
<p><b>Ví dụ thật</b> từ ảnh tri_03 tại (x, y) = (48, 40): giữa 11, trên 10, trái 8, phải 11, dưới 10. Ta có s = 44 + 10 + 8 + 11 + 10 = 83, g = 87 &gt;&gt; 3 = 10.</p><h3>So với các bộ lọc khác</h3>''')
a(tb(['Bộ lọc','Số bộ cộng','Ảnh gốc','Thêm nhiễu σ = 0,5','Thêm nhiễu σ = 1'],[
['Không lọc','0','34/40','31,1','24,9'],
['*Gaussian cross 5 điểm','5','34/40','31,6','29,6'],
['Gaussian 3×3 đủ 9 điểm (÷ 16)','9','35/40','33,1','32,4'],
['Trung bình cộng 9 điểm','8, và phải chia 9','33/40','chưa đo','chưa đo'],
['Trung vị (median)','Mạng so sánh để sắp xếp 9 số','33/40','chưa đo','chưa đo']],'num',
'Bảng so sánh bộ lọc. σ tính theo mức xám 4 bit; cột nhiễu là trung bình 10 lần chạy trên 40 ảnh, mỗi bộ lọc được chọn lại ngưỡng T tốt nhất.'))
a('''<p>Đọc bảng này một cách thẳng thắn:</p><ul>
<li>Trên 40 ảnh gốc, làm mượt <b>không</b> làm tăng số ảnh đúng. Tập ảnh này vốn sạch.</li>
<li>Khi thêm nhiễu mạnh (σ = 1), Gaussian cross giúp rõ: 29,6 so với 24,9. Đó là lý do giữ nó.</li>
<li>Gaussian 9 điểm chịu nhiễu tốt hơn cross. Cross được chọn vì rẻ hơn (5 bộ cộng thay vì 9), không phải vì chính xác hơn.</li>
<li>Trung bình 9 điểm cần chia 9, không phải lũy thừa của 2, nên trái với ràng buộc không dùng phép chia.</li></ul>''')
a(src('Gaussian cross và cách làm tròn là quyết định của tác giả (01/12/2026). Bảng trên được chạy sau đó để kiểm tra lại. Về làm tròn: bỏ "+4" cho 35/40, giữ "+4" cho 34/40, chênh 1 ảnh. Đồ án giữ làm tròn vì sai số so với phép chia thật nhỏ hơn. Việc dùng hệ số là lũy thừa của 2 cho bộ lọc Gaussian đã được Cintra và cộng sự (2024) nghiên cứu.'))

a('''<h2>2.6 Gradient cross và ngưỡng: tìm cạnh (<code>gradient_cross_engine.v</code>)</h2>
<h3>Thuật toán</h3><p>Cạnh là nơi độ sáng thay đổi đột ngột. Đo thay đổi theo chiều ngang bằng (phải trừ trái), theo chiều dọc bằng (dưới trừ trên), rồi cộng hai trị tuyệt đối:</p>
<pre class=block>d = |p12 - p10| + |p21 - p01|        // 0..30
edge_pixel = (d >= T)                // T = 3</pre>''')
a(fig(grad(),'Đường dữ liệu của gradient cross, latency 2 clock.'))
a('''<p><b>Trị tuyệt đối không cần số âm.</b> Mạch so sánh hai số trước, rồi lấy số lớn trừ số nhỏ. Vì vậy không cần bit dấu.</p>
<p><b>Ví dụ thật</b> (tiếp theo điểm ở mục 2.5): sau làm mượt, trái 8, phải 11, trên 9, dưới 10. d = 3 + 1 = 4 ≥ 3, nên điểm này là cạnh.</p>
<h3>Vì sao cộng trị tuyệt đối thay vì căn bậc hai?</h3><p>Độ lớn gradient đúng theo toán là √(Gx² + Gy²), cần hai phép nhân và một phép khai căn. Cách |Gx| + |Gy| chỉ cần cộng. Nó cho giá trị lớn hơn tối đa khoảng 1,41 lần ở cạnh chéo 45°, và bằng đúng ở cạnh ngang và dọc. Vì sau đó chỉ so với một ngưỡng, sai lệch này không gây hại: cả hai cách đều cho 34/40.</p><h3>So với các toán tử khác</h3>''')
a(tb(['Toán tử (sau Gaussian cross)','Chi phí','Ảnh đúng','Nhận xét'],[
['*|Gx| + |Gy|, 4 điểm','Hiệu và trị tuyệt đối cho 2 hướng, 1 bộ cộng','34/40','Rẻ nhất trong nhóm chính xác'],
['√(Gx² + Gy²)','Thêm 2 phép nhân và khai căn','34/40','Đắt hơn, không lợi thêm'],
['max(|Gx|, |Gy|)','Tương đương, thay bộ cộng bằng so sánh','34/40','Cũng là lựa chọn hợp lý'],
['Sobel (8 điểm, T = 12)','Thêm khoảng 8 bộ cộng, số dài hơn 2 bit','35/40','Hơn 1 ảnh, chưa đủ để kết luận tốt hơn'],
['Laplacian 4 điểm','Tương đương','21/40','Kém hẳn: nhạy với nhiễu, viền bị đứt'],
['Canny (1986)','Cần hướng gradient, làm mảnh cạnh và nối cạnh','không đo','Bước nối cạnh lan theo cạnh qua nhiều pixel, không hợp với xử lý một lượt']],'num3'))
a('''<p>Với Sobel, cần nói đúng: nó cũng làm được bằng dịch bit và cộng, không cần DSP. Đồ án không chọn Sobel vì phần làm mượt đã có ở khối Gaussian phía trước, còn lợi ích đo được chỉ là 1 ảnh.</p>
<h3>Vì sao T = 3?</h3>''')
a(tb(['Ngưỡng T','1','2','3','4','5','6','7','8'],[['Số ảnh đúng / 40','19','22','<b>34</b>','32','27','24','19','17']],'num'))
a('''<p>T nhỏ thì nền cũng thành cạnh. T lớn thì viền bị đứt. T = 3 cho kết quả tốt nhất. Ngưỡng là một cổng vào của mạch (<code>edge_threshold</code>), nên đổi được mà không cần tổng hợp lại.</p>
<p><b>Vì sao đầu ra chỉ 1 bit?</b> Stage 2 chỉ cần biết "có cạnh hay không" để đếm và lấy vị trí. Giữ 5 bit độ lớn sẽ làm bộ đếm dài hơn mà không dùng đến.</p>''')
a(src('Công thức gradient cross, thứ tự làm mượt trước rồi mới dò cạnh, và đầu ra 1 bit là quyết định của tác giả. T = 3 là kết quả thực nghiệm.'))
a('''<h2>2.7 Ghép lại thành pipeline (<code>stage1_edge_pipeline.v</code>)</h2><p>Hai lần lọc 3×3 nối tiếp nên cần hai bộ "line buffer + cửa sổ". Bộ thứ hai rộng 126 vì ảnh sau Gaussian chỉ còn 126 cột. Latency cộng lại là 3 + 2 + 3 + 2 = <b>10 clock</b>. Cạnh tại (x, y) ra 10 clock sau khi pixel (x+2, y+2) đi vào, vì cửa sổ phải thấy đủ hàng xóm phía dưới và bên phải.</p>
<p><b>Có thể gộp hai lần lọc thành một không?</b> Gaussian rồi gradient tương đương một bộ lọc 5×5 duy nhất nếu không làm tròn ở giữa. Bộ 5×5 vẫn cần 4 line buffer nên không tiết kiệm bộ nhớ, còn phép cộng thì phức tạp hơn. Tách hai tầng giúp kiểm tra từng tầng riêng với golden model.</p>''')

a('<h1>3. Stage 2: từ ảnh cạnh đến hình dạng</h1>')
a('''<p>Stage 2 làm việc theo hai pha. Trong lúc ảnh chạy qua, hai khối <b>integral projection unit</b> và <b>multiplierless extent unit</b> cùng nhận một dòng cạnh và ghi tóm tắt. Đây là nghĩa của "parallel shape recognition": hai khối chạy song song, không phải nhận nhiều biển cùng lúc. Khi có <code>frame_end</code>, khối <b>hardware shape decision</b> đọc các bảng tóm tắt và ra kết quả.</p>
<h2>3.1 Vì sao tóm tắt theo hàng và cột?</h2><p>Đây là lựa chọn quan trọng nhất của Stage 2. Các hướng khác đều gặp ít nhất một ràng buộc ở mục 1.3:</p>''')
a(tb(['Hướng tiếp cận','Cần gì','Vướng ở đâu'],[
['*Tóm tắt theo hàng, cột','128 × (8 + 8 + 7 + 7 + 1) = 3.968 bit, bộ đếm và so sánh','Không vướng'],
['Hough transform (Duda và Hart, 1972)','Với 180 góc: 180 × 351 = 63.180 ô đếm. Ảnh test có trung bình 3.325 pixel cạnh, tính trực tiếp cần khoảng 1,2 triệu phép nhân','Bộ nhớ và phép nhân; đường tròn còn cần thêm một chiều cho bán kính'],
['Moment ảnh (Hu, 1962)','x², y², xy cho mỗi pixel, rồi chuẩn hóa','Phép nhân và phép chia'],
['Dò theo đường viền rồi đếm đỉnh (Dusek và Gede, 2021)','Lưu cả ảnh cạnh, đi theo viền từng pixel','Phải truy cập ngẫu nhiên, không làm được trong một lượt'],
['So đường viền với mẫu (Belim và cộng sự, 2023)','So các điểm viền với phương trình của từng hình, chọn sai số nhỏ nhất','Phải có toàn bộ viền rồi mới tính được; cần phép nhân'],
['CNN','Hàng nghìn đến hàng triệu phép nhân-cộng, bộ nhớ trọng số, dữ liệu huấn luyện','DSP và bộ nhớ: hệ thống của Smaali và cộng sự (2025) dùng ít nhất 146 DSP. Có thể chính xác hơn, nhất là với nền phức tạp, nhưng trái mục tiêu 0 DSP'],
['Tỉ lệ lấp đầy: diện tích / (W×H)','Đếm pixel bên trong hình','Không phân biệt được tam giác và thoi: cả hai đều bằng 0,5. Tròn 0,785 và bát giác 0,828 rất gần nhau']]))
a(note('<b>Tỉ lệ lấp đầy là ý tưởng ban đầu của đồ án</b> (so với 0,5 và 0,75). Khi mở rộng từ 3 lên 5 hình, nó không còn đủ vì thoi trùng với tam giác. Ngoài ra Stage 1 chỉ cho viền, nên đếm pixel cạnh không phải là diện tích. Vì vậy đồ án chuyển sang đo bề rộng từng hàng.'))

a('''<h2>3.2 Integral projection unit (<code>integral_projection_unit.v</code>)</h2>
<h3>Thuật toán</h3><p>Đếm số pixel cạnh trên mỗi hàng và mỗi cột:</p><ul><li><code>P_H[y]</code>: số pixel cạnh trên hàng y.</li><li><code>P_V[x]</code>: số pixel cạnh trên cột x.</li><li><code>max_ph</code>, <code>max_pv</code>: giá trị lớn nhất của mỗi bảng.</li></ul>
<p>Hình dung như chiếu đèn qua ảnh từ bên cạnh và từ trên xuống, bóng đổ dày ở đâu thì vật thể nằm ở đó.</p>''')
a(fig('f_proj.png','Hai hình chiếu của ảnh tri_03. Xanh: hàng và cột được giữ. Xám: bị loại vì quá ít cạnh. Khung đỏ là kết quả.','82%'))
a('''<h3>Cách hoạt động trong mạch</h3><ul>
<li><b>Theo hàng:</b> một bộ đếm cộng 1 mỗi khi gặp cạnh. Đến cột cuối (x = 125) thì ghi vào <code>P_H[y]</code> và về 0.</li>
<li><b>Theo cột:</b> đọc <code>P_V[x]</code>, cộng thêm 0 hoặc 1, ghi lại ngay trong một clock.</li>
<li><b>Mẹo nhỏ:</b> ở hàng đầu tiên (y = 2) mạch ghi đè thay vì cộng, nên không cần tốn 128 clock xóa bảng.</li>
<li>Bộ đếm 8 bit là đủ, vì một hàng có tối đa 124 cạnh.</li></ul>
<h3>Dùng để làm gì?</h3><p>Để <b>lọc nền</b>. Hàng có biển báo chứa nhiều cạnh, hàng chỉ có nhiễu chứa rất ít. Cách dùng cụ thể ở mục 3.4.</p><h3>So với các cách tìm khung khác</h3>''')
a(tb(['Cách tìm khung bao','Ảnh đúng','Nhận xét'],[
['Khung thô (cạnh đầu và cuối trong ảnh)','29/40','Một chấm nhiễu ở góc cũng kéo khung ra. 15 trong 40 ảnh có khung rộng gần hết ảnh'],
['*Hình chiếu + ngưỡng max/8','34/40','Hơn 5 ảnh so với khung thô. Đây là bước có lợi ích rõ nhất'],
['Gán nhãn vùng liên thông','không đo','Tách được từng vật thể, nhưng phải quản lý bảng nhãn và gộp nhãn, mạch phức tạp hơn. Bản của Kowalczyk và Kryjak (2021) dùng 1.588 LUT, nhưng cho video 4K nên không so trực tiếp được']],'num2'))
a(src('Hình chiếu tích phân là kỹ thuật đã có từ lâu. Brunelli và Poggio (1993) dùng nó để định vị các bộ phận trên khuôn mặt. Đồ án áp dụng ý đó để tìm khung biển báo. Mức max/8 là thực nghiệm của đồ án.'))

a('''<h2>3.3 Multiplierless extent unit (<code>multiplierless_extent_unit.v</code>)</h2>
<h3>Thuật toán</h3><p>Với mỗi hàng y, nhớ ba thứ: <code>RL[y]</code> là vị trí cạnh trái nhất, <code>RR[y]</code> là vị trí cạnh phải nhất, và <code>HAS[y]</code> cho biết hàng có cạnh hay không.</p>
<h3>Cách hoạt động trong mạch</h3><p>Nhờ pixel đến từ trái sang phải, việc này rất rẻ. Cạnh <b>đầu tiên</b> gặp trong hàng là trái nhất: lưu lại và không đổi nữa. Cạnh <b>gần đây nhất</b> là phải nhất: cứ gặp cạnh là ghi đè. Hết hàng thì ghi cả hai vào bảng. Không cần cả phép so sánh.</p>
<p>Khối cũng tính khung bao toàn cục và tổng số pixel cạnh. Các giá trị này chỉ để kiểm tra, cây quyết định không dùng.</p>
<h3>Vì sao độ rộng là RR − RL + 1?</h3><p>Vì RL và RR là <b>số thứ tự của ô</b>, còn ta muốn <b>số lượng ô</b>. Phép trừ chỉ đếm số bước nhảy giữa hai ô, và số ô luôn nhiều hơn số bước nhảy đúng 1. Giống như hàng rào: 5 đoạn rào thì cần 6 cọc.</p>''')
a(fig(plus1(),'Vì sao phải +1: cạnh trái ở ô 24, cạnh phải ở ô 29, vật thể chiếm 6 ô.'))
a('''<p>Kiểm tra bằng trường hợp nhỏ nhất: hàng chỉ có một pixel cạnh thì RL = RR. Không có +1 thì độ rộng bằng 0, tức là "không có gì", sai rõ ràng. Có +1 thì ra 1, đúng. Lý do tương tự cho W = x1 − x0 + 1 và H = y1 − y0 + 1.</p>
<h3>Vì sao dùng mép trái và mép phải?</h3><p>Biển báo thường có viền màu, chữ và hình vẽ bên trong, tất cả đều sinh ra cạnh. Mép ngoài cùng không bị những thứ đó ảnh hưởng.</p>''')
a(tb(['Cách đo bề rộng hàng','Hàng y = 69 của tri_03','Nhận xét'],[
['*RR − RL + 1','102 − 26 + 1 = 77','Đúng bề rộng ngoài của biển'],
['Đếm pixel cạnh trong hàng (P_H)','35','Chỉ đếm nét viền và nét vẽ, không phải bề rộng'],
['Lưu mọi cạnh trong hàng rồi phân tích','tối đa 124 bit mỗi hàng','Đủ thông tin nhất, nhưng chính là lưu cả ảnh cạnh']],'num2'))
a('''<p><b>Điểm yếu:</b> nếu nền có cạnh ở hai bên biển, RL và RR sẽ bắt nhầm cạnh của nền. Đây là lý do hệ thống giới hạn ở nền sạch.</p>''')
a(src('Ý tưởng "đo khoảng cách từ mép ngoài để nhận hình dạng" có tiền lệ gần: Maldonado-Bascón và cộng sự (2007) đo khoảng cách từ mép biển báo đến khung bao (distance to borders) rồi phân loại bằng SVM. Đồ án đo bề rộng từng hàng và thay SVM bằng cây so sánh để không cần phép nhân.'))

a('''<h2>3.4 Hardware shape decision (<code>hardware_shape_decision.v</code>)</h2><p>Khối này chỉ chạy sau <code>frame_end</code>, khi hai khối trên đã ghi xong. Nó là một FSM nhỏ, mỗi clock đọc một địa chỉ.</p>''')
a(fig(hsdfsm(),'Các trạng thái của khối quyết định. k1 và k2 phụ thuộc vị trí biển trong ảnh.'))
a('''<h3>Bước 1. Lọc nền (LO, HI)</h3>
<pre class=block>thr_h = max(1, max_ph >> 3)
y0 = hàng đầu tiên  có P_H[y] >= thr_h
y1 = hàng cuối cùng có P_H[y] >= thr_h      // x0, x1 làm tương tự với P_V
W = x1 - x0 + 1 ;  H = y1 - y0 + 1</pre>
<p>Mạch dò từ trên xuống để tìm y0, rồi từ dưới lên để tìm y1. Hàng và cột dò cùng lúc vì hai bảng có cổng đọc riêng.</p>
<p><b>Vì sao ngưỡng tương đối (max/8) chứ không phải số cố định?</b> Biển lớn cho nhiều cạnh, biển nhỏ cho ít. Ngưỡng theo max tự co giãn theo kích thước biển. Phần <code>max(1, …)</code> để hàng trống không bao giờ được giữ, kể cả khi max nhỏ hơn 8.</p>
<div class=keep><p><b>Vì sao là 8?</b> Phải là lũy thừa của 2 để dùng dịch bit. Trong các mức đó, 8 cho kết quả tốt nhất:</p>''')
a(tb(['Ngưỡng','không lọc','max/2','max/4','max/8','max/16','max/32'],[['Số ảnh đúng / 40','29','12','26','<b>34</b>','30','29']],'num')+'</div>')
a('''<h3>Bước 2. Kiểm tra kích thước và tỉ lệ (CHECK)</h3><ul>
<li>W hoặc H nhỏ hơn 16: trả về <code>000</code>. Ở cỡ đó, 1/16 chiều cao chưa đến 1 hàng nên không đo được hình dạng.</li>
<li>W &gt; 2H hoặc H &gt; 2W: trả về <code>111</code>. Năm hình cần nhận đều có khung gần vuông, khung quá dẹt là dấu hiệu biển bị cắt mất một phần.</li></ul>
<p>Điều kiện gốc là W/H &gt; 2. Nhân hai vế với H thì thành W &gt; 2H, tức <code>W &gt; (H &lt;&lt; 1)</code>. Phép chia biến mất và kết quả vẫn chính xác tuyệt đối.</p>
<h3>Bước 3. Đo bề rộng ở 4 độ cao (SAMPLE)</h3><p>Lấy bề rộng tại 1/16, 1/8, 1/4 và 1/2 chiều cao tính từ đỉnh, đặt tên là r1, r2, r4, r8 (nghĩa là 1, 2, 4, 8 phần 16). Ở mỗi độ cao, đọc 5 hàng (hàng giữa và ±2 hàng), kẹp vào khung [x0, x1], rồi lấy bề rộng lớn nhất.</p>''')
a(fig('f_widths.png','Bốn đường đo trên năm ảnh thật. Số dưới mỗi ảnh là r1, r2, r4, r8 chia cho W. Đường được vẽ ở hàng giữa; độ dài là giá trị lớn nhất trong 5 hàng.'))
a(tb(['Câu hỏi','Trả lời'],[
['Vì sao chỉ đo nửa trên?','Từ giữa trở lên, năm hình đã khác nhau đủ để tách. Nửa dưới lại dễ dính cột và biển phụ'],
['Vì sao là 1/16, 1/8, 1/4, 1/2?','Vị trí hàng là y0 + H/16, H/8, … nên chỉ cần dịch bit. Tỉ lệ như 1/3 sẽ cần phép chia thật'],
['Vì sao chỉ 4 điểm đo?','Mỗi điểm phục vụ một nút của cây quyết định, vừa đủ để tách 5 hình'],
['Vì sao lấy max của 5 hàng?','Viền có thể đứt ở một hàng. Chỉ đọc 1 hàng: 32/40. Đọc 3 hàng: 34. Đọc 5 hàng: 34. Đọc 7 hàng: 35. Lợi ích có nhưng nhỏ'],
['Vì sao phải kẹp vào [x0, x1]?','Để một chấm nhiễu nằm ngoài khung không làm hàng đó rộng giả tạo']]))
a('''<p><b>Thanh ghi pipeline trong SAMPLE.</b> Ban đầu, tính địa chỉ hàng, đọc bảng, tính độ rộng và so max nằm chung một clock, mất khoảng 11,6 ns nên không đạt 100 MHz. Thêm một thanh ghi giữa "tính địa chỉ" và "đọc bảng" thì đạt, đổi lại chỉ thêm 1 clock mỗi ảnh. Vì vậy SAMPLE dài 21 clock chứ không phải 20.</p>
<h3>Bước 4. Cây quyết định (DECIDE)</h3>''')
a(fig(tree(),'Cây quyết định. Xét từ trái sang phải, điều kiện nào đúng trước thì dừng ở đó.'))
a('''<p>Vì sao bốn câu hỏi này tách được năm hình? Hãy nhìn bề rộng lý tưởng của từng hình:</p>''')
a(fig('f_prof.png','Bề rộng lý tưởng theo độ cao. Vạch đen là ngưỡng của đồ án tại điểm đo tương ứng.','80%'))
a(tb(['Thứ tự','Câu hỏi','Ý nghĩa'],[
['1','r8 &lt; 13/16 W: giữa chừng vẫn hẹp?','Chỉ tam giác mới vậy (lý tưởng 0,5; bốn hình kia bằng 1). Tam giác ngược cũng hẹp ở giữa nên cũng vào nhánh này'],
['2','r1 ≥ 11/16 W: sát đỉnh đã rộng?','Chỉ hình vuông (bằng 1). Tròn và bát giác khoảng 0,5'],
['3','r2 &lt; 7/16 W: ở 1/8 vẫn rất hẹp?','Hình thoi (0,25). Tròn và bát giác khoảng 0,66'],
['4','r4 &lt; 14/16 W?','Phân biệt bát giác với tròn. Đây là nút yếu nhất, xem mục 6.1']]))
a('''<p><b>Vì sao theo thứ tự này?</b> Đặc điểm nào tách rõ nhất thì hỏi trước. Loại được tam giác, vuông, thoi rồi thì nút cuối chỉ còn phải phân biệt hai hình giống nhau nhất.</p>
<div class=keep><h3>Làm sao so sánh tỉ lệ mà không nhân, không chia?</h3><p>Điều kiện là r/W &lt; q/16. Nhân cả hai vế với 16·W (số dương nên chiều bất đẳng thức giữ nguyên):</p>
<pre class=block>r/W < q/16   <=>   16·r < q·W   <=>   (r << 4) < q·W

13·W = (W << 3) + (W << 2) + W              // 13 = 8 + 4 + 1
11·W = (W << 3) + (W << 1) + W              // 11 = 8 + 2 + 1
 7·W = (W << 2) + (W << 1) + W              //  7 = 4 + 2 + 1
14·W = (W << 3) + (W << 2) + (W << 1)       // 14 = 8 + 4 + 2</pre></div>
<p>Vì q là hằng số, mỗi tích chỉ cần 2 bộ cộng. Phép biến đổi này <b>chính xác</b>, không có sai số. Phần xấp xỉ chỉ là ngưỡng được chọn theo bước 1/16.</p>
<h3>So với các bộ phân loại khác</h3>''')
a(tb(['Bộ phân loại','Chi phí với 4 đặc trưng, 5 lớp','Vì sao'],[
['*Cây quyết định','4 bộ so sánh, 8 bộ cộng, 1 clock','Rẻ, và giải thích được từng kết quả sai bằng đúng một điều kiện'],
['SVM tuyến tính','Tối thiểu 20 phép nhân với trọng số','Cần phép nhân. 40 ảnh quá ít để huấn luyện'],
['k láng giềng gần nhất (kNN)','Lưu mọi mẫu, tính khoảng cách tới từng mẫu','Bộ nhớ và số phép tính tăng theo số mẫu'],
['Mạng nơ-ron nhỏ','Hàng chục đến hàng trăm phép nhân','Cần DSP và nhiều dữ liệu, khó giải thích']]))
a('''<h3>Bốn con số 13, 11, 7, 14 lấy ở đâu?</h3><p>Không lấy từ công thức hình học. Script <code>tune_decision.py</code> thử <b>tất cả</b> 16⁴ = 65.536 bộ giá trị (mỗi ngưỡng từ 1 đến 16) trên ảnh thật. Bộ nào đúng nhiều ảnh nhất thì chọn; nếu hòa thì chọn bộ có khoảng cách an toàn tới ngưỡng lớn nhất. Hình học chỉ giải thích vì sao tách được, còn viền thật dày và méo hơn hình lý tưởng nên phải đo trên ảnh thật.</p>
<p>Vì ngưỡng được chọn trên chính 40 ảnh này, con số 85 % hơi lạc quan. Khi kiểm tra chéo kiểu leave-one-out (chọn ngưỡng trên 39 ảnh, thử trên ảnh còn lại, lặp 40 lần) kết quả là 82,5 %. Nên nêu cả hai số khi bảo vệ.</p>''')
a(src('Cây quyết định là phương pháp phân loại kinh điển (Quinlan, 1986), và đã được chứng minh hợp với FPGA: Summers và cộng sự (2020) chạy 100 cây trong 12 clock, không dùng DSP. Bốn vị trí đo, thứ tự câu hỏi và kết hợp với hình chiếu là thiết kế riêng của đồ án, xây dựng từ hình học ở hình trên; không chép từ một bài báo. Các ngưỡng là thực nghiệm.'))

a('<h1>4. Một ảnh đi qua toàn hệ thống</h1>')
a('''<p>Theo dõi ảnh <code>tri_03</code> (biển tam giác có dấu chấm than) từ đầu đến cuối. Mọi con số dưới đây lấy từ golden model và khớp với mô phỏng RTL.</p>''')
a(tb(['Clock','Việc xảy ra','Kết quả'],[
['1 đến 16.384','FSM đọc 16.384 pixel, Stage 1 dò cạnh, hai khối Stage 2 ghi bảng','max_ph = 86, max_pv = 82'],
['16.396','<code>frame_end</code>','khối quyết định bắt đầu'],
['LO, 11 clock','ngưỡng 86 &gt;&gt; 3 = 10 và 82 &gt;&gt; 3 = 10','y0 = 12, x0 = 8'],
['HI, 5 clock','dò ngược từ 125','y1 = 125, x1 = 121'],
['CHECK','W = 121 − 8 + 1 = 114, H = 125 − 12 + 1 = 114','đủ lớn, không dẹt'],
['SAMPLE, 21 clock','114 &gt;&gt; 4, 3, 2, 1 = 7, 14, 28, 57, nên đo quanh hàng 19, 26, 40, 69','r1, r2, r4, r8 = 22, 30, 72, 78'],
['DECIDE','78 &lt;&lt; 4 = 1.248; 13·114 = 912 + 456 + 114 = 1.482; 1.248 &lt; 1.482','<code>001</code> tam giác'],
['16.436','<code>class_valid</code> bật 1 clock','xong, 164,36 µs ở 100 MHz']]))
a('''<p>Đáng chú ý: r8/W = 78/114 = 0,68, trong khi tam giác lý tưởng là 0,5. Khung bao ở đây kéo xuống cả phần dưới biển nên điểm "giữa" bị thấp hơn giữa tam giác thật. Đây là ví dụ cụ thể cho thấy vì sao ngưỡng phải lấy từ ảnh thật (13/16 = 0,81), không lấy từ lý thuyết.</p>''')

a('<h1>5. Kết quả: nhanh, nhỏ và đúng đến đâu</h1>')
a('<h2>5.1 Mọi phép nhân, chia đã được thay thế thế nào</h2>')
a(tb(['Phép tính gốc','Thay bằng','Chính xác?'],[
['Nhân 4, chia 8 trong Gaussian','<code>&lt;&lt; 2</code>, <code>(s + 4) &gt;&gt; 3</code>','Làm tròn, sai tối đa 0,5 mức xám'],
['√(Gx² + Gy²)','|Gx| + |Gy|','Xấp xỉ, lớn hơn tối đa 1,41 lần'],
['Ngưỡng nền max/8','<code>max &gt;&gt; 3</code>','Làm tròn xuống, sai dưới 1'],
['W/H &gt; 2','<code>W &gt; (H &lt;&lt; 1)</code>','Chính xác'],
['Vị trí H·k/16','<code>H &gt;&gt; 4, 3, 2, 1</code>','Làm tròn xuống, sai dưới 1 hàng'],
['r/W &lt; q/16','<code>(r &lt;&lt; 4) &lt; q·W</code>, q·W là tổng các số dịch','Chính xác'],
['Địa chỉ y·128 + x','Bộ đếm +1','Chính xác']]))
a('<h2>5.2 Tài nguyên và tốc độ</h2>')
a(tb(['Chỉ tiêu','Giá trị','Ghi chú'],[
['LUT','625 / 41.000 (1,5 %)','trong đó 148 LUT dùng làm bộ nhớ nhỏ'],
['Flip-flop','412 / 82.000 (0,5 %)',''],['Block RAM','2 RAMB36','chứa ảnh'],['DSP','<b>0</b>','đúng mục tiêu'],
['Clock','100 MHz, WNS +0,842 ns','0 / 2.004 điểm vi phạm'],
['Thời gian một ảnh','trung bình 16.436 clock, khoảng 164 µs','từ lúc nhả reset đến khi có kết quả'],
['Thời gian ra quyết định','26 đến 71 clock, trung bình 40','sau <code>frame_end</code>; xấu nhất 250 clock'],
['Công suất','0,096 W','Vivado ghi độ tin cậy <b>thấp</b>, chỉ nên xem là ước lượng']],'',
'Vivado 2024.2, sau place and route, Kintex-7 xc7k70tfbv676-1. Số clock lấy từ mô phỏng 40 ảnh.'))
a('''<div class=keep><h2>5.3 Độ chính xác</h2><p>34/40 ảnh đúng, tức 85 %. Kết quả RTL trùng từng bit với golden model trên cả 40 ảnh, nên 6 ảnh sai là do thuật toán, không phải lỗi mạch.</p>''')
a(tb(['Hình thật','Số ảnh','Đúng','Nhầm thành'],[
['Tam giác','10','9','tri_13: không chắc chắn (biển bị cắt ở mép ảnh)'],['Tròn','9','6','cir_03: bát giác; cir_09: tam giác; cir_13: vuông'],['Vuông','9','8','sq_08: tam giác'],['Thoi','5','4','dia_16: bát giác'],['Bát giác','7','7','']])+'</div>')
a('''<h2>5.4 Đã kiểm chứng những gì</h2><ul>
<li><b>Mô phỏng:</b> mỗi khối có testbench tự kiểm tra với golden model. Toàn hệ thống được chạy trên 40 ảnh bằng cả Vivado XSim và Icarus Verilog.</li>
<li><b>Tổng hợp và đi dây:</b> đã chạy trên Vivado, đạt timing bên trong chip.</li>
<li><b>Chưa làm:</b> chưa nạp lên board thật; chưa gán chân và ràng buộc vào ra; chưa đo công suất với hoạt động thực; chưa so sánh với CPU.</li></ul>''')

a('<h1>6. Hạn chế và câu hỏi thường gặp</h1>')
a('''<h2>6.1 Ba hạn chế cần nói rõ</h2>
<p><b>Nền phải sạch.</b> Tập 40 ảnh được lọc từ 80 ảnh theo tiêu chí ít cạnh ở vùng viền ảnh, không nhìn nhãn. Trên cả 80 ảnh, kết quả chỉ khoảng 56 %. Nền cây cối, nhà cửa tạo cạnh khắp nơi nên khung bao và mép trái, phải đều sai.</p>
<p><b>Tròn và bát giác rất khó tách.</b> Lý thuyết cho r4/W của tròn là 0,87, của bát giác đều là 0,91. Trên ảnh thật thứ tự lại ngược: tròn từ 0,854 đến 0,932, bát giác từ 0,807 đến 0,855. Ngưỡng 14/16 = 0,875 vì vậy đúng với ảnh thật trong tập này, nhưng một bát giác vẽ hoàn hảo sẽ bị nhận là tròn. Chưa có thí nghiệm nào giải thích chắc chắn vì sao thứ tự bị đảo.</p>
<p><b>Tập ảnh nhỏ.</b> 40 ảnh, riêng hình thoi chỉ có 5. Mỗi ảnh nặng 2,5 %, nên khác biệt 1 đến 2 ảnh giữa các phương án không có nhiều ý nghĩa.</p>
<h2>6.2 Câu hỏi hội đồng có thể hỏi</h2>
<div class=qa><p class=q>Vì sao không dùng CNN cho chính xác hơn?</p><p>Mục tiêu là mạch nhỏ, không DSP, giải thích được. CNN có thể chính xác hơn nhưng cần nhiều phép nhân, bộ nhớ trọng số và dữ liệu huấn luyện. Hai hướng giải hai bài toán khác nhau về tài nguyên.</p></div>
<div class=qa><p class=q>Không dùng DSP thì có thật sự lợi không, khi FPGA đã có sẵn DSP?</p><p>Có lợi khi DSP cần dành cho phần khác, hoặc khi chuyển sang FPGA nhỏ, ASIC. Ở đây phần tính toán vốn đơn giản nên cả thiết kế vẫn chỉ tốn 625 LUT. Lợi ích về công suất thì chưa đo được nên chưa khẳng định.</p></div>
<div class=qa><p class=q>Làm mượt bằng Gaussian có thật sự cần không?</p><p>Trên 40 ảnh sạch thì không tạo khác biệt. Khi thêm nhiễu σ = 1 thì tăng từ 24,9 lên 29,6 ảnh đúng. Nó là lớp bảo vệ trước nhiễu, với giá 5 bộ cộng và một cặp line buffer.</p></div>
<div class=qa><p class=q>Vì sao không dùng Sobel như nhiều bài báo?</p><p>Sobel được 35/40, hơn 1 ảnh, nhưng tốn thêm khoảng 8 bộ cộng. Sobel đã kèm làm mượt bên trong, còn đồ án có khối làm mượt riêng nên dùng gradient đơn giản hơn.</p></div>
<div class=qa><p class=q>"Song song" ở đâu?</p><p>Hai khối integral projection và multiplierless extent xử lý cùng một pixel trong cùng một clock. Nếu chạy lần lượt thì phải lưu ảnh cạnh và đọc hai lượt.</p></div>
<div class=qa><p class=q>Các ngưỡng có phải chọn bừa không?</p><p>Không. T, mức lọc nền và bốn ngưỡng của cây đều được quét giá trị trên ảnh thật bằng golden model rồi mới đưa vào RTL. Cỡ tối thiểu 16 pixel và tỉ lệ 2:1 là quy tắc thiết kế, không phải kết quả quét.</p></div>
<div class=qa><p class=q>Nếu biển nằm lệch hoặc to nhỏ khác nhau thì sao?</p><p>Vị trí không ảnh hưởng vì mọi thứ tính từ khung [x0, x1], [y0, y1]. Kích thước không ảnh hưởng nhiều vì so theo tỉ lệ với W và H, miễn là biển từ 16 pixel trở lên. Biển bị nghiêng thì chưa được xử lý.</p></div>
<h2>6.3 Hướng cải tiến</h2><ul><li>Thử Gaussian 9 điểm: thêm 4 bộ cộng, không thêm bộ nhớ vì cửa sổ đã có đủ 9 pixel. Kết quả chịu nhiễu đo được tốt hơn cross.</li><li>Thêm đặc trưng khác cho cặp tròn và bát giác, ví dụ độ dài đoạn thẳng của cạnh trên.</li><li>Tăng tập ảnh, nhất là hình thoi, và tách riêng tập chọn ngưỡng với tập kiểm tra.</li></ul>''')
a('<h1 class=flow>7. Nguồn gốc các thuật toán</h1>')
a(tb(['Thành phần','Có sẵn hay tự thiết kế?'],[
['Line buffer, cửa sổ trượt, pipeline, FSM','Kỹ thuật thiết kế số phổ biến'],
['Làm mượt Gaussian, gradient |Gx| + |Gy|','Kỹ thuật xử lý ảnh kinh điển; bản 5 điểm với hệ số 4-1 là lựa chọn của đồ án'],
['Hình chiếu tích phân','Có sẵn (Brunelli và Poggio, 1993); đồ án dùng để cắt nền'],
['Nhận hình dạng từ mép ngoài','Có tiền lệ gần (Maldonado-Bascón và cộng sự, 2007); đồ án đơn giản hóa thành bề rộng hàng'],
['Cây quyết định','Phương pháp có sẵn (Quinlan, 1986); cấu trúc 4 nút do đồ án thiết kế từ hình học'],
['Nhân hằng số bằng dịch và cộng','Kỹ thuật phần cứng phổ biến (Garcia và Volkova, 2023)'],
['T = 3, max/8, 13/11/7/14','Thực nghiệm của đồ án trên ảnh thật']]))
a('''<h2>Tài liệu tham khảo</h2><p class=ref>Belim, S. V., Belim, S. Y., &amp; Khiryanov, E. V. (2023). Hierarchical system for recognition of traffic signs based on segmentation of their images. <i>Information, 14</i>(6), Article 335. https://doi.org/10.3390/info14060335</p>
<p class=ref>Brunelli, R., &amp; Poggio, T. (1993). Face recognition: Features versus templates. <i>IEEE Transactions on Pattern Analysis and Machine Intelligence, 15</i>(10), 1042–1052.</p>
<p class=ref>Canny, J. (1986). A computational approach to edge detection. <i>IEEE Transactions on Pattern Analysis and Machine Intelligence, PAMI-8</i>(6), 679–698.</p>
<p class=ref>Cintra, R. J., Martinez, P., Leite, A., Coutinho, V. A., Bayer, F. M., Madanayake, A., &amp; Coelho, D. F. G. (2024). Gaussian kernel approximations require only bit-shifts. <i>Information, 15</i>(10), Article 618. https://doi.org/10.3390/info15100618</p>
<p class=ref>Duda, R. O., &amp; Hart, P. E. (1972). Use of the Hough transformation to detect lines and curves in pictures. <i>Communications of the ACM, 15</i>(1), 11–15.</p>
<p class=ref>Dusek, B., &amp; Gede, M. (2021). Automatic mapping of traffic signs. <i>Proceedings of the ICA, 4</i>, Article 29. https://doi.org/10.5194/ica-proc-4-29-2021</p>
<p class=ref>Garcia, R., &amp; Volkova, A. (2023). Toward the multiple constant multiplication at minimal hardware cost. <i>IEEE Transactions on Circuits and Systems I: Regular Papers, 70</i>(5), 1976–1988. https://doi.org/10.1109/TCSI.2023.3241859</p>
<p class=ref>Hu, M.-K. (1962). Visual pattern recognition by moment invariants. <i>IRE Transactions on Information Theory, 8</i>(2), 179–187.</p>
<p class=ref>Kowalczyk, M., &amp; Kryjak, T. (2021). <i>A connected component labelling algorithm for multi-pixel per clock cycle video stream</i>. arXiv. https://arxiv.org/abs/2105.09658</p>
<p class=ref>Maldonado-Bascón, S., Lafuente-Arroyo, S., Gil-Jiménez, P., Gómez-Moreno, H., &amp; López-Ferreras, F. (2007). Road-sign detection and recognition based on support vector machines. <i>IEEE Transactions on Intelligent Transportation Systems, 8</i>(2), 264–278. https://doi.org/10.1109/TITS.2007.895311</p>
<p class=ref>Quinlan, J. R. (1986). Induction of decision trees. <i>Machine Learning, 1</i>(1), 81–106.</p>
<p class=ref>Shi, R., Wong, J. S. J., &amp; So, H. K.-H. (2019). High-throughput line buffer microarchitecture for arbitrary sized streaming image processing. <i>Journal of Imaging, 5</i>(3), Article 34. https://doi.org/10.3390/jimaging5030034</p>
<p class=ref>Smaali, A., Ben Alla, S., &amp; Touhafi, A. (2025). TSRACE-AI: Traffic sign recognition accelerated with co-designed edge AI based on hybrid FPGA architecture for ADAS. <i>Information, 16</i>(8), Article 703. https://doi.org/10.3390/info16080703</p>
<p class=ref>Summers, S., Di Guglielmo, G., Duarte, J., Harris, P., Hoang, D., Jindariani, S., Kreinar, E., Loncar, V., Ngadiuba, J., Pierini, M., Rankin, D., Tran, N., &amp; Wu, Z. (2020). Fast inference of boosted decision trees in FPGAs for particle physics. <i>Journal of Instrumentation, 15</i>(5), Article P05026. https://doi.org/10.1088/1748-0221/15/05/P05026</p><p class=small>Trích từ danh mục tài liệu tham khảo của báo cáo chính (chuẩn APA), để hai tài liệu thống nhất.</p>''')
