# Bài làm Ngày 27 · FinOps

Họ tên: Nguyen Minh Duc
Mã sinh viên: 2A202603960

> Trả lời ngắn gọn, dẫn số liệu bạn chạy được. Câu hỏi đầy đủ nằm trong README của từng bài.

## Bài 1 · Unit economics

1. **So sánh A (Sonnet) và B (Haiku):**
   - Theo call: B (`$0.0005/call`) rẻ hơn A (`$0.0100/call`) **20 lần**.
   - Theo resolved ticket: B (`$0.6486/resolved ticket`) đắt hơn A (`$0.1652/resolved ticket`) **3.93 lần**.
   - Term chiếm phần lớn cost của B là **chi phí escalation sang người (`human_escalation_cost_usd`)**: 30 ticket lỗi × `$1.50` = `$45.00` trên tổng `$45.40` của 100 ticket (chiếm **99.1%** tổng cost của B).
2. **Điểm hoà vốn chi phí escalation:** A và B có cost per resolved ticket bằng nhau khi `human_cost_usd ≈ $0.0851/ticket` (giải từ `(3.20 + 8h)/92 = (0.40 + 30h)/70`). Khi chi phí escalation vượt `$0.0851`, cấu hình rẻ per call nhưng tỉ lệ giải quyết thấp (B) sẽ đắt hơn per resolved ticket.
3. **Vì sao "requests served" hay "per token" dễ đánh lừa:** Chúng không phản ánh chất lượng đầu ra và số bước lặp. Một model rẻ per token nhưng cần nhiều vòng retry, gọi tool nhiều lần hoặc tỉ lệ giải quyết thấp (buộc con người xử lý phần còn lại) sẽ đẩy tổng chi phí trên mỗi kết quả thành công lên cao hơn nhiều.

## Bài 2 · Visibility & attribution

1. **Trả lời CFO:** Trong môi trường `prod` (tổng `$0.3237`), tenant tốn nhất là **`acme`** (`$0.1320`, chiếm **40.8%**), tiếp theo là `lawfirm` (`$0.1160`, **35.8%**) và `startup_x` (`$0.0487`, **15.1%**). Nhóm **`(untagged)`** chiếm `$0.0270` (**8.3%**) theo tenant (và `5.8%` tổng spend prod thiếu tag bắt buộc: `req-007` thiếu `user_id`, `req-008` thiếu `feature`), khiến phần chi phí này không quy được về chủ sở hữu cụ thể — nếu tập trung vào một tenant thực tế, thứ hạng hoặc tỉ trọng có thể bị lệch.
2. **Luật gateway để `untagged_share` về 0:** Bắt buộc mọi request vào `prod` phải đi qua API key / service account đã gắn metadata mặc định ở lớp gateway (`tenant_id`, `env`, `feature`) hoặc từ chối (`400 Bad Request`) ở gateway với các request thiếu `user_id`/`feature`/`model`, đồng thời cấp cơ chế fallback tag theo `api_key -> team/tenant` cho các batch/internal job hợp lệ để không chặn nhầm traffic đã xác thực.
3. **Showback trước hay chargeback trước:** Nên bắt đầu bằng **showback** để các nhóm thấy rõ chi phí và làm sạch dữ liệu tag trước khi tính tiền thật. Rủi ro của showback là thiếu ràng buộc tài chính trực tiếp (team có thể chậm tối ưu vì chưa bị trừ ngân sách), nhưng an toàn hơn chargeback khi vẫn còn `8.3%` spend `(untagged)` dễ gây tranh cãi hoá đơn.

## Bài 3 · Routing & cascade theo Pareto

1. **Ngưỡng chọn với gate 90%:** Ngưỡng **`0.6`** (resolution rate **90.5%**, escalation rate **17.4%**, cost **`$0.00199/resolved`**). So với baseline gọi thẳng Sonnet (`$0.00819/resolved`, resolution `98.3%`), ngưỡng `0.6` tiết kiệm **75.7%** cost per resolved ticket (`1 - 0.00199 / 0.00819`).
2. **Khi `human_cost_usd = 1.5`:** Ngưỡng tối ưu nhảy từ `0.6` lên **`1.0`** (`$0.03454/resolved`, resolution `98.3%`), và gọi thẳng Sonnet còn rẻ hơn một chút (`$0.03413/resolved`). Lý do: chi phí escalation sang người (`$1.50`) đắt gấp ~180 lần chi phí gọi Sonnet (`~$0.008`), nên chỉ cần giảm vài phần trăm ticket không giải quyết được đã tiết kiệm nhiều hơn tiền model; mọi ngưỡng thấp hơn `1.0` đều bị chi phí con người kéo vọt lên.
3. **Khi nào cascade đắt hơn gọi thẳng Sonnet:** Tại ngưỡng **`1.0`** (`$0.00860/resolved` so với `$0.00819/resolved` của 100% Sonnet). Vì mọi ticket đều có `confidence < 1.0` nên 100% bị escalate, khiến hệ thống phải trả **cả hai lần call** (Haiku + Sonnet) cho mọi ticket trong khi resolution rate không hơn Sonnet đơn lẻ.
4. **Cần kiểm thêm trước khi đưa vào production:** Kiểm tra trên dữ liệu production thật (calibration của `small_confidence` có phản ánh đúng xác suất đúng không, phân bố ticket dễ/khó theo thời gian), đo độ trễ end-to-end (p95 latency / TTFT khi phải gọi tuần tự 2 model), và theo dõi drift sau khi triển khai (shadow/canary + eval gate định kỳ).

## Bài 4 · Prompt caching

1. **Hit rate hoà vốn (Sonnet):** TTL 5 phút là **20.8%**; TTL 1 giờ là **51.3%**. Chỉ nên trả thêm cho TTL 1 giờ khi traffic thưa (khoảng cách giữa các request dùng chung prefix > 5 phút nhưng < 1 giờ) và hit rate kỳ vọng vượt 51.3% để bù chi phí write `2.0x`.
2. **Vì sao "order ID lên đầu" làm hit rate ~0 nhưng vẫn tốn write premium:** `order_id` thay đổi theo từng đơn hàng nên toàn bộ phần prefix phía sau (`system`, `policy`, `tools`) không khớp cache tại bất kỳ breakpoint nào. Mỗi đơn hàng mới đều bị cache miss và phải trả phí **ghi cache (`1.25x` ở TTL 5m)** mà gần như không có cơ hội đọc lại giá rẻ (`0.05x`), khiến tổng cost còn đắt hơn không bật cache.
3. **Tỉ trọng output sau khi cache & đòn bẩy tiếp theo:** Ở hit rate 80%, cost mỗi request là `$0.01004`, trong đó output (`500` token × `$10/MTok` = `$0.00500`) chiếm **49.8%** (~một nửa tổng cost). Đòn bẩy tiếp theo là **giảm output token** (ràng buộc độ dài, structured/concise output) và **routing/cascade** sang model nhỏ hơn cho các câu hỏi dễ.
4. *(Tuỳ chọn)* Không chạy phần lab llama.cpp trong bài nộp offline.

## Bài 5 · Semantic-cache trap

1. **Ở ngưỡng 0.85:** Có 8 hits gồm 1 true hit và **7 false hits**, tương ứng **false-hit rate = 88%** (`7/8 = 87.5%`). Một false hit trả về câu trả lời của mã đơn, số điện thoại hoặc mã giảm giá khác cho khách hàng (sai thông tin giao hàng, hoàn tiền, phí ship hoặc áp nhầm điều kiện khuyến mãi).
2. **Vì sao tăng ngưỡng lên 0.95 không phải lời giải tốt:** Ở `0.95`, cả near-miss lẫn paraphrase đều có `0 hits` — cache bị vô hiệu hoá hoàn toàn (hit rate = 0%), mất sạch lợi ích tiết kiệm chi phí dù false-hit rate bằng 0%.
3. **Hạn chế của entity guard:** Entity guard hiện chỉ bắt các chuỗi có chữ số (`extract_entities`), nên sẽ bỏ sót các khác biệt về ngữ nghĩa không chứa số như **phủ định** (`"có"` vs `"không"`, `"được"` vs `"chưa"`), **tên riêng/sản phẩm** không có số, hoặc **ngày tháng/trạng thái viết bằng chữ** (`"thứ hai"` vs `"chủ nhật"`).
4. *(Tuỳ chọn)* Với embedding ngữ nghĩa thật, paraphrase thường có similarity cao hơn so với character trigram, nhưng các cặp near-miss chỉ khác 1–2 ký tự trong mã số cũng có embedding rất gần nhau nên **bẫy near-miss vẫn nghiêm trọng** nếu thiếu entity guard hoặc kiểm tra tham số định danh trước khi trả cache.

## Bài 6 · Log sampling

1. **Mức giảm volume đo được:** Từ `50,000` log giảm còn `8,538` log (**giảm 5.9×**, giữ được `98/98` log `ERROR`; chi phí cho 1M log/ngày, 4 KB/log giảm từ `$2.10/ngày` xuống `$0.36/ngày`). Mức giảm thấp hơn con số `10–100×` trên slide vì trong tập giả lập có tỉ lệ trace phải giữ 100% khá cao (`5%` WARN, `2%` ERROR, `3%` chậm > 10s, `1%` cost > `$1`, tổng cộng ~10.6% số trace được giữ nguyên vẹn cả 10 log) và 60% log của trace thường là `INFO` (giữ 10%).
2. **Vì sao dùng chung `bucket(trace_id)` cho mọi log của một trace:** Để giữ tính toàn vẹn của cả trace khi debug: hoặc giữ nhất quán các bước trong cùng một agent loop, hoặc bỏ cùng nhau, tránh tình trạng chỉ giữ được 1–2 log rời rạc không đủ ngữ cảnh để tái hiện luồng chạy.
3. **Head sampling sẽ bỏ sót gì:** Head sampling quyết định ngay từ đầu request khi chưa biết tổng latency hay tổng cost cuối cùng, nên sẽ **bỏ sót các trace chậm hơn 10s** và **các trace có cost > $1** (chỉ biết sau khi agent loop kết thúc, cần tail sampling).
4. **Chỉnh policy để xem pattern request bình thường mà không vỡ ngân sách:** Bổ sung giữ một tỉ lệ nhỏ **whole-trace sampling** cho trace bình thường (ví dụ `1%` số trace bình thường giữ toàn bộ `INFO`, vẫn giữ `DEBUG` ở mức 0–1% hoặc tách retention ngắn hơn), hoặc hạ tỉ lệ `INFO` rời rạc từ `10%` xuống `2–5%` để lấy phần ngân sách đó cho trace mẫu đầy đủ.

## Bài 7 · Cut-validation gate

Kết quả chạy 4 ứng viên so với `baseline.json` (`eval 0.920`, `cost $0.00819`):
- `cut_cascade_th06.json`: `eval 0.905 | p95 latency 3900 ms | p95 TTFT 700 ms | cost -76%` → **PASS** (`exit=0`)
- `cut_haiku_only.json`: `eval 0.818 | p95 latency 1900 ms | p95 TTFT 300 ms | cost -94%` → **FAIL** (`eval_below_min`, `eval_regression`, `exit=1`)
- `cut_prefix_order_id_first.json`: `eval 0.920 | p95 latency 3350 ms | p95 TTFT 560 ms | cost +11%` → **FAIL** (`no_savings`, `exit=1`)
- `cut_scale_to_zero.json`: `eval 0.920 | p95 latency 9400 ms | p95 TTFT 8900 ms | cost -17%` → **FAIL** (`latency_p95`, `ttft_p95`, `exit=1`)

1. **Ứng viên rẻ nhất & lý do bị loại:** **`cut_haiku_only.json`** (`100% Haiku 5.5`, giảm **94%** cost per resolved) là rẻ nhất nhưng bị loại vì vi phạm cả 2 ngưỡng chất lượng: `eval_below_min` (`0.818 < 0.880`) và `eval_regression` (giảm `0.102 > 0.030` so với baseline `0.920`).
2. **Cách sửa cho `scale-to-zero` để giữ tiết kiệm mà vẫn qua TTFT SLO:** Giữ tối thiểu **1 warm instance** (min-replicas = 1) hoặc chỉ **scale-to-zero theo lịch ngoài giờ cao điểm** kèm pre-warming trước giờ mở cửa, hoặc route các request cold-start đầu tiên sang API dự phòng (hybrid fallback) để không dính cold start 8.9s ở p95 TTFT.
3. **Vì sao phải fail khi cost không giảm (`order ID lên đầu`):** Một thay đổi tối ưu chi phí nhưng lại làm **tăng cost (`+11%`)** là vô nghĩa về mặt FinOps (tốn công vận hành/phức tạp hệ thống mà không tiết kiệm tiền), nên gate phải chặn ngay thay đổi phản tác dụng.
4. **Vị trí gắn gate trong quy trình & quyền override:** Gắn trực tiếp vào **CI/CD pipeline** như một bước bắt buộc trước khi merge/deploy cấu hình router, model hoặc prompt template mới lên staging/production. Chỉ **Tech Lead / FinOps Owner phối hợp với Service Owner** mới có quyền override (có lý do ghi nhận và thời hạn rõ ràng) trong tình huống khẩn cấp.
