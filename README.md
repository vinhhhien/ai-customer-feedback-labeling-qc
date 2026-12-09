# Vietnamese Customer Feedback AI Labeling & Quality Control (QC) Pipeline

Pipeline tự động **gán nhãn phản hồi khách hàng tiếng Việt** (5 nhóm nghiệp vụ + cảm xúc + mức độ khẩn cấp) và **kiểm định chất lượng dữ liệu (Human-in-the-Loop QC)** bằng Python, Pandas, Matplotlib và tích hợp Gemini REST API.

---

## 1. Bài toán & Quy trình xử lý

Trong các dự án vận hành dữ liệu AI (AI Data Operations / Data Annotation), việc chạy gán nhãn tự động hàng loạt thường mắc sai lệch ở **câu mỉa mai (khen đểu)**, **câu đa ý** và **teencode**. Project này xây dựng quy trình 4 bước để kiểm soát chất lượng trước khi đưa dữ liệu vào hệ thống:

1. **Tập dữ liệu chuẩn hóa (`240` phản hồi đa kênh):** Phủ 4 kênh (`Facebook`, `Shopee`, `Zalo`, `Website`) và 5 nhóm độ khó (`Câu chuẩn rõ ràng`, `Teencode & Viết tắt`, `Đa ý`, `Mỉa mai / Khen đểu`, `Spam & Quảng cáo rác`) kèm nhãn chuẩn do người duyệt (`Ground Truth`).
2. **Gán nhãn 2 chế độ (Dual-Mode Tagging):**
   - **Live Gemini API (`gemini-2.5-flash`):** Tự động kích hoạt khi có biến môi trường `GEMINI_API_KEY`, gửi Prompt kèm Bộ quy tắc gán nhãn (Annotation Guideline) yêu cầu trả về JSON chuẩn.
   - **Offline Heuristic Baseline:** Chạy ngay không cần API key dựa trên bộ từ khóa + quy tắc ưu tiên tiếng Việt/teencode để làm mốc đối chứng QC.
3. **Kiểm định & Lọc ca nghi ngờ (Human-in-the-Loop QC):**
   - Đối chiếu nhãn máy vs nhãn chuẩn bằng **Ma trận nhầm lẫn (Confusion Matrix)**.
   - Tự động gắn cờ `needs_human_review = True` cho các ca có điểm tin cậy thấp (`confidence < 0.75`, ví dụ câu vừa khen vừa báo lỗi hoặc câu mỉa mai) để đẩy về sheet kiểm tra tay.
4. **Xuất báo cáo tự động:** Tạo workbook Excel 4 sheet (`outputs/bao_cao_gan_nhan_va_qc_ai.xlsx`) và 2 biểu đồ phân tích QC.

---

## 2. Bộ quy tắc gán nhãn (Annotation Guideline)

| Nhãn chuẩn | Phạm vi áp dụng & Quy tắc ưu tiên |
| :--- | :--- |
| **Spam & Quảng cáo rác** | Tuyển CTV, link affiliate/seeding, bán tài khoản, vay tiền *(ưu tiên tách lọc đầu tiên)*. |
| **Đổi trả & Hoàn tiền** | Giao nhầm mẫu/size, trả hàng, hỏi tiến độ hoàn tiền *(nếu vừa khen chất lượng vừa xin đổi size -> gán `Đổi trả & Hoàn tiền`)*. |
| **Khiếu nại & Báo lỗi** | Sản phẩm hỏng/lỗi, giao thiếu, thái độ kém, trễ đơn *(kể cả câu mỉa mai kiểu `"Tuyệt vời quá ha, tuần rồi chưa thấy giao"` -> bắt buộc gán `Khiếu nại`, cảm xúc `Tiêu cực`)*. |
| **Hỏi giá & Tư vấn** | Hỏi giá, size, bảo hành, thời gian giao, hóa đơn VAT *(bao gồm viết tắt `ib gia`, `sz`, `bn`)*. |
| **Khen ngợi & Hài lòng** | Đánh giá tích cực thuần túy, không kèm lỗi sản phẩm hay yêu cầu đổi trả. |

---

## 3. Kết quả kiểm định QC thực tế (Offline Baseline trên 240 mẫu)

- **Độ chính xác phân loại Nhãn (Category Accuracy):** **`94,17%`** (`226 / 240` mẫu đúng; **`14` ca** lệch cần hiệu chỉnh)
- **Độ chính xác Cảm xúc (Sentiment Accuracy):** **`87,92%`**
- **Tổng số ca đẩy sang Human QC (`needs_human_review`):** **`50 / 240` mẫu (`20,8%`)**

| Nhóm độ khó (`case_type`) | Số dòng | Chính xác nhãn (%) | Chính xác cảm xúc (%) | Số ca đẩy Human QC | Nhận xét thực tế |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Câu chuẩn rõ ràng** | `110` | **`100,0%`** | `96,4%` | `4` | Bắt chính xác tuyệt đối các câu rõ nghĩa. |
| **Spam & Quảng cáo rác** | `25` | **`100,0%`** | `100,0%` | `0` | Tách lọc rác sạch sẽ ngay tầng đầu. |
| **Đa ý (Vừa khen vừa báo lỗi/đổi trả)** | `35` | **`100,0%`** | `77,1%` | `18` | Quy tắc ưu tiên bắt đúng nhãn chính, đồng thời tự gắn cờ `18` ca mâu thuẫn cảm xúc để người duyệt lại. |
| **Teencode & Viết tắt** | `45` | **`93,3%`** | `86,7%` | `3` | Còn `3` ca khen teencode bị lẫn từ hỏi đáp. |
| **Mỉa mai / Khen đểu** | `25` | **`56,0%`** | `56,0%` | **`25`** | Baseline bị đánh lừa bởi từ khen bề mặt (`11` ca `Khiếu nại` bị đoán thành `Khen ngợi`), nhưng hệ thống cờ QC đã tóm trúng **`25/25` ca** để đẩy sang người duyệt hoặc LLM. |

![Phân bố nhãn và Độ chính xác theo nhóm độ khó](charts/bieu_do_phan_bo_nhan_va_qc.png)

![Ma trận nhầm lẫn kiểm định gán nhãn](charts/ma_tran_nham_lan_qc.png)

---

## 4. Cấu trúc thư mục & Cách chạy trên máy

```text
ai-customer-feedback-labeling-qc/
├── charts/
│   ├── bieu_do_phan_bo_nhan_va_qc.png
│   └── ma_tran_nham_lan_qc.png
├── data/
│   └── vietnamese_customer_feedback_240.csv
├── outputs/
│   └── bao_cao_gan_nhan_va_qc_ai.xlsx
├── .gitignore
├── ai_labeling_qc_pipeline.py
├── generate_sample_dataset.py
├── README.md
└── requirements.txt
```

```bash
git clone https://github.com/vinhhhien/ai-customer-feedback-labeling-qc.git
cd ai-customer-feedback-labeling-qc
pip install -r requirements.txt

# Chạy chế độ Offline Baseline (không cần API key):
python ai_labeling_qc_pipeline.py

# Hoặc chạy chế độ Live Gemini API (PowerShell):
$env:GEMINI_API_KEY="YOUR_API_KEY"
python ai_labeling_qc_pipeline.py
```
