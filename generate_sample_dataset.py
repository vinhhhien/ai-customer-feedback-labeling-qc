import csv
import random
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "vietnamese_customer_feedback_240.csv"

CHANNELS = ["Facebook", "Shopee", "Zalo", "Website"]

# Dữ liệu mẫu chia 5 nhóm độ khó thực tế để kiểm định chất lượng gán nhãn AI (QC)
CLEAR_SAMPLES = [
    ("Cho mình hỏi áo khoác này giá bao nhiêu và còn size M không shop?", "Hỏi giá & Tư vấn", "Trung tính", "Trung bình"),
    ("Sản phẩm này có bảo hành chính hãng mấy tháng vậy bạn?", "Hỏi giá & Tư vấn", "Trung tính", "Thấp"),
    ("Shop tư vấn giúp mình mẫu chuột không dây nào êm dùng ở thư viện nhé.", "Hỏi giá & Tư vấn", "Trung tính", "Thấp"),
    ("Đặt hôm nay thì khoảng mấy ngày nữa nhận được hàng ở Cầu Giấy ạ?", "Hỏi giá & Tư vấn", "Trung tính", "Trung bình"),
    ("Tai nghe này có kết nối được với laptop Windows và điện thoại không?", "Hỏi giá & Tư vấn", "Trung tính", "Thấp"),
    ("Bên mình có xuất hóa đơn đỏ VAT cho đơn công ty không shop?", "Hỏi giá & Tư vấn", "Trung tính", "Thấp"),
    ("Combo 2 hộp có được miễn phí vận chuyển nội thành Hà Nội không?", "Hỏi giá & Tư vấn", "Trung tính", "Thấp"),
    ("Mẫu bàn phím này có sẵn màu trắng không để mình đặt luôn?", "Hỏi giá & Tư vấn", "Trung tính", "Trung bình"),
    ("Mình nhận hàng rồi nhưng máy bị sập nguồn liên tục, không bật lên được.", "Khiếu nại & Báo lỗi", "Tiêu cực", "Cao"),
    ("Đặt hàng 5 ngày rồi mà đơn vẫn đứng yên ở kho, gọi hotline không ai nghe.", "Khiếu nại & Báo lỗi", "Tiêu cực", "Cao"),
    ("Tai nghe bên trái bị rè nặng ngay khi vừa bóc hộp, rất thất vọng.", "Khiếu nại & Báo lỗi", "Tiêu cực", "Cao"),
    ("Hàng nhận được bị móp méo vỏ hộp và trầy xước hết mặt lưng.", "Khiếu nại & Báo lỗi", "Tiêu cực", "Cao"),
    ("Shipper giao sai địa chỉ mà thái độ nói chuyện cực kỳ khó chịu.", "Khiếu nại & Báo lỗi", "Tiêu cực", "Cao"),
    ("Áo mới giặt lần đầu đã bị phai màu loang lổ, chất lượng quá kém.", "Khiếu nại & Báo lỗi", "Tiêu cực", "Cao"),
    ("Ứng dụng báo lỗi thanh toán trừ tiền hai lần mà đơn vẫn chưa xác nhận.", "Khiếu nại & Báo lỗi", "Tiêu cực", "Cao"),
    ("Quạt chạy được 10 phút thì nóng ran và có mùi khét, cực kỳ nguy hiểm.", "Khiếu nại & Báo lỗi", "Tiêu cực", "Cao"),
    ("Shop giao nhầm màu đen sang màu trắng rồi, hỗ trợ mình đổi lại nhé.", "Đổi trả & Hoàn tiền", "Tiêu cực", "Cao"),
    ("Mình mặc size L hơi chật, shop cho mình đổi sang size XL được không?", "Đổi trả & Hoàn tiền", "Trung tính", "Trung bình"),
    ("Hàng lỗi nên mình đã bấm trả hàng, bao giờ tiền hoàn về ví vậy shop?", "Đổi trả & Hoàn tiền", "Tiêu cực", "Cao"),
    ("Đơn giao thiếu mất 1 món phụ kiện, mình muốn hoàn tiền phần thiếu ạ.", "Đổi trả & Hoàn tiền", "Tiêu cực", "Cao"),
    ("Mình đặt nhầm phân loại, nhờ shop hướng dẫn thủ tục hoàn đơn đặt lại.", "Đổi trả & Hoàn tiền", "Trung tính", "Trung bình"),
    ("Chính sách đổi trả trong 7 ngày của cửa hàng áp dụng như thế nào?", "Đổi trả & Hoàn tiền", "Trung tính", "Thấp"),
    ("Đã gửi hàng hoàn về kho từ 3 ngày trước mà chưa thấy shop xác nhận.", "Đổi trả & Hoàn tiền", "Tiêu cực", "Cao"),
    ("Sản phẩm dùng rất mượt, pin trâu đúng như mô tả, 5 sao cho shop!", "Khen ngợi & Hài lòng", "Tích cực", "Thấp"),
    ("Giao hàng cực nhanh, hôm qua đặt nay đã nhận được rồi, đóng gói chắc chắn.", "Khen ngợi & Hài lòng", "Tích cực", "Thấp"),
    ("Nhân viên tư vấn nhiệt tình dễ thương, lần sau sẽ ủng hộ tiếp.", "Khen ngợi & Hài lòng", "Tích cực", "Thấp"),
    ("Chất lượng vượt mong đợi so với tầm giá, dùng rất ưng ý.", "Khen ngợi & Hài lòng", "Tích cực", "Thấp"),
    ("Bàn phím gõ êm ru, đèn nền đẹp, đáng tiền lắm mọi người ạ.", "Khen ngợi & Hài lòng", "Tích cực", "Thấp"),
]

TEENCODE_SAMPLES = [
    ("ib gia sp nay vs shop oi, con sz M k?", "Hỏi giá & Tư vấn", "Trung tính", "Trung bình"),
    ("check tn giup e vs, e hoi gia bo sac nhanh 20w", "Hỏi giá & Tư vấn", "Trung tính", "Trung bình"),
    ("sp nay dung cho ip 15 dc k b, bao hanh bnh thang", "Hỏi giá & Tư vấn", "Trung tính", "Thấp"),
    ("ship hn bn v shop, dat hnay mai nhan dc k", "Hỏi giá & Tư vấn", "Trung tính", "Trung bình"),
    ("hang loi r doi dc k shop, moi khui hop k len nguon", "Đổi trả & Hoàn tiền", "Tiêu cực", "Cao"),
    ("giao sai mau r shop oi, e dat den ma giao trang, doi lai dum e", "Đổi trả & Hoàn tiền", "Tiêu cực", "Cao"),
    ("tra hang r ma chua thay hoan tien v ad", "Đổi trả & Hoàn tiền", "Tiêu cực", "Cao"),
    ("hang lom qua troi, dung 2 hom da hong r", "Khiếu nại & Báo lỗi", "Tiêu cực", "Cao"),
    ("giao hang cham vkl, cho ca tuan chua thay dau", "Khiếu nại & Báo lỗi", "Tiêu cực", "Cao"),
    ("tai nghe bi re ben phai r shop oi, check tn gium", "Khiếu nại & Báo lỗi", "Tiêu cực", "Cao"),
    ("sp ok la lam nhe, ship nhanh dong goi can than 10d", "Khen ngợi & Hài lòng", "Tích cực", "Thấp"),
    ("hang dep xiu, gia re ma chat luong k che dc", "Khen ngợi & Hài lòng", "Tích cực", "Thấp"),
    ("shop rep nhanh nhe, tu van co tam, se ung ho tiep", "Khen ngợi & Hài lòng", "Tích cực", "Thấp"),
]

MIXED_INTENT_SAMPLES = [
    ("Vải áo đẹp lắm shop ơi nhưng giao nhầm size mất rồi, hỗ trợ mình đổi size nhé.", "Đổi trả & Hoàn tiền", "Tiêu cực", "Cao"),
    ("Chuột dùng rất thích, đóng gói đẹp, mỗi tội bị giao thiếu mất sợi cáp sạc.", "Khiếu nại & Báo lỗi", "Tiêu cực", "Cao"),
    ("Tư vấn nhiệt tình nhưng giao hàng hơi chậm và hộp bị móp một góc.", "Khiếu nại & Báo lỗi", "Tiêu cực", "Trung bình"),
    ("Sản phẩm nhìn rất ưng mắt nhưng bấm hoàn tiền 2 ngày rồi chưa thấy phản hồi.", "Đổi trả & Hoàn tiền", "Tiêu cực", "Cao"),
    ("Pin dùng khá ổn nhưng sạc vào hơi nóng, shop kiểm tra giúp mình xem có đổi mới được không.", "Đổi trả & Hoàn tiền", "Tiêu cực", "Cao"),
    ("Màu sắc chuẩn đẹp như ảnh, nhưng mình đặt nhầm dòng máy nên xin phép đổi sang bản khác.", "Đổi trả & Hoàn tiền", "Trung tính", "Trung bình"),
    ("Giá hợp lý và ship nhanh, nhưng thiếu mất phiếu bảo hành trong hộp.", "Khiếu nại & Báo lỗi", "Tiêu cực", "Trung bình"),
    ("Bình giữ nhiệt đẹp xỉu nhưng nắp bị nứt một đường nhỏ, hỗ trợ đổi nắp khác giúp mình.", "Đổi trả & Hoàn tiền", "Tiêu cực", "Cao"),
]

SARCASM_SAMPLES = [
    ("Tuyệt vời quá ha, đặt từ tuần trước mà giờ vẫn chưa thấy mặt mũi đơn hàng đâu.", "Khiếu nại & Báo lỗi", "Tiêu cực", "Cao"),
    ("Đóng gói kỹ ghê luôn á, mở hộp ra thấy sản phẩm vỡ nát làm đôi.", "Khiếu nại & Báo lỗi", "Tiêu cực", "Cao"),
    ("Dịch vụ quá đỉnh, nhắn tin hỏi bảo hành từ sáng tới tối không buồn trả lời.", "Khiếu nại & Báo lỗi", "Tiêu cực", "Cao"),
    ("Chất lượng tuyệt hảo thật, vừa cắm điện 5 phút đã tắt ngóm luôn rồi.", "Khiếu nại & Báo lỗi", "Tiêu cực", "Cao"),
    ("Shop nhiệt tình dễ sợ, giao sai màu xong bắt khách tự chịu phí ship đổi trả.", "Đổi trả & Hoàn tiền", "Tiêu cực", "Cao"),
    ("Đúng là hàng cao cấp có khác, dùng đúng 1 ngày là hỏng nút nguồn.", "Khiếu nại & Báo lỗi", "Tiêu cực", "Cao"),
    ("Chăm sóc khách hàng xuất sắc, gọi 10 cuộc tổng đài đều bận không ai nghe.", "Khiếu nại & Báo lỗi", "Tiêu cực", "Cao"),
]

SPAM_SAMPLES = [
    ("Tuyển CTV bán hàng online tại nhà thu nhập 500k/ngày inbox zalo 09xx...", "Spam & Quảng cáo rác", "Trung tính", "Thấp"),
    ("Xả kho giày dép Quảng Châu giá chỉ từ 39k click link s.shopee.vn ngay!", "Spam & Quảng cáo rác", "Trung tính", "Thấp"),
    ("Nhận tăng like, follow, seeding bình luận Facebook giá rẻ uy tín.", "Spam & Quảng cáo rác", "Trung tính", "Thấp"),
    ("Vay tiền online giải ngân trong 5 phút không cần thế chấp liên hệ ngay.", "Spam & Quảng cáo rác", "Trung tính", "Thấp"),
    ("Bán tài khoản ChatGPT Plus, Canva Pro giá sinh viên bảo hành full.", "Spam & Quảng cáo rác", "Trung tính", "Thấp"),
    ("Mở khóa học kiếm tiền MMO thu nhập thụ động nghìn đô mỗi tháng.", "Spam & Quảng cáo rác", "Trung tính", "Thấp"),
]

SUFFIX_CLEAR = [" ạ", " nha", " nhé shop", "!", ""]
SUFFIX_SOCIAL = [" ...", " mn ơi", " ad ơi", ""]


def build_dataset(total_rows: int = 240, seed: int = 42) -> list[dict]:
    """Sinh 240 phản hồi khách hàng tiếng Việt cân đối theo 5 nhóm độ khó."""
    rng = random.Random(seed)
    plan = [
        ("Câu chuẩn rõ ràng", CLEAR_SAMPLES, 110),
        ("Teencode & Viết tắt", TEENCODE_SAMPLES, 45),
        ("Đa ý (Vừa khen vừa báo lỗi/đổi trả)", MIXED_INTENT_SAMPLES, 35),
        ("Mỉa mai / Khen đểu", SARCASM_SAMPLES, 25),
        ("Spam & Quảng cáo rác", SPAM_SAMPLES, 25),
    ]
    rows = []
    idx = 1
    for case_type, pool, count in plan:
        for i in range(count):
            text, cat, sent, urg = pool[i % len(pool)]
            # Thêm biến thể tự nhiên nhỏ ở các lượt lặp lại
            if i >= len(pool):
                suffix = rng.choice(SUFFIX_SOCIAL if case_type != "Câu chuẩn rõ ràng" else SUFFIX_CLEAR)
                if text.endswith(("!", "?", ".")):
                    text = text[:-1] + suffix + text[-1]
                else:
                    text = text + suffix
            rows.append(
                {
                    "feedback_id": f"FB-{idx:03d}",
                    "channel": rng.choice(CHANNELS),
                    "case_type": case_type,
                    "comment_text": text,
                    "human_category": cat,
                    "human_sentiment": sent,
                    "human_urgency": urg,
                }
            )
            idx += 1

    rng.shuffle(rows)
    for new_idx, row in enumerate(rows, start=1):
        row["feedback_id"] = f"FB-{new_idx:03d}"
    return rows


def main() -> None:
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    rows = build_dataset(240)
    fieldnames = [
        "feedback_id",
        "channel",
        "case_type",
        "comment_text",
        "human_category",
        "human_sentiment",
        "human_urgency",
    ]
    with open(DATA_PATH, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Đã tạo {len(rows)} phản hồi mẫu tiếng Việt tại: {DATA_PATH}")


if __name__ == "__main__":
    main()
