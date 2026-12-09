import json
import os
import urllib.error
import urllib.request
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from generate_sample_dataset import main as generate_dataset_main

# Cấu hình font tiếng Việt trên Windows
plt.rcParams["font.sans-serif"] = ["Segoe UI", "Arial", "Tahoma", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

BASE_DIR = Path(__file__).resolve().parent
DATA_CSV = BASE_DIR / "data" / "vietnamese_customer_feedback_240.csv"
OUT_EXCEL = BASE_DIR / "outputs" / "bao_cao_gan_nhan_va_qc_ai.xlsx"
CHART_QC = BASE_DIR / "charts" / "bieu_do_phan_bo_nhan_va_qc.png"
CHART_CM = BASE_DIR / "charts" / "ma_tran_nham_lan_qc.png"

CATEGORIES = [
    "Hỏi giá & Tư vấn",
    "Khiếu nại & Báo lỗi",
    "Đổi trả & Hoàn tiền",
    "Khen ngợi & Hài lòng",
    "Spam & Quảng cáo rác",
]

# Bộ từ khóa chuẩn tiếng Việt + Teencode cho chế độ chạy Offline Baseline
SPAM_KW = ["tuyển ctv", "zalo", "s.shopee.vn", "click link", "tăng like", "seeding", "vay tiền", "bán tài khoản", "mmo", "thu nhập thụ động", "giá chỉ từ 39k"]
EXCHANGE_KW = ["đổi trả", "đổi lại", "đổi size", "đổi sang", "đổi mới", "đổi nắp", "hoàn tiền", "trả hàng", "hoàn đơn", "hàng hoàn", "doi dc k", "doi lai", "tra hang", "hoan tien", "giao sai mau", "giao nhầm", "báo hoàn tiền"]
COMPLAINT_KW = ["lỗi", "loi", "hỏng", "hong", "vỡ", "rè", "bi re", "móp", "trầy xước", "sập nguồn", "k lên nguồn", "chậm", "cham", "khó chịu", "thất vọng", "quá kém", "lom", "phai màu", "nóng ran", "mùi khét", "giao thiếu", "thiếu mất", "sai địa chỉ", "không ai nghe", "tắt ngóm", "nứt"]
ASK_KW = ["giá bao nhiêu", "ib gia", "hoi gia", "bnh", "con sz", "còn size", "tư vấn giúp", "bảo hành", "bao hanh", "ship hn bn", "mấy ngày nữa", "kết nối được không", "hóa đơn", "miễn phí vận chuyển", "có sẵn màu", "dat hnay", "check tn giup"]
PRAISE_KW = ["tuyệt vời", "tuyệt hảo", "rất mượt", "vượt mong đợi", "ưng ý", "5 sao", "cực nhanh", "nhiệt tình dễ thương", "nhiệt tình dễ sợ", "êm ru", "đáng tiền", "ok la", "dep xiu", "10d", "xuất sắc", "quá đỉnh", "kỹ ghê", "cao cấp", "tốt", "đẹp"]


def rule_based_label(text: str) -> dict:
    """Bộ gán nhãn Heuristic Offline minh họa ưu/nhược điểm trước khi Human QC."""
    low = f" {text.lower()} "
    has_spam = any(k in low for k in SPAM_KW)
    has_exchange = any(k in low for k in EXCHANGE_KW)
    has_complaint = any(k in low for k in COMPLAINT_KW)
    has_ask = any(k in low for k in ASK_KW)
    has_praise = any(k in low for k in PRAISE_KW)

    # Quy tắc ưu tiên: Spam -> Đổi trả -> Khiếu nại -> Hỏi giá -> Khen ngợi
    if has_spam:
        return {
            "pred_category": "Spam & Quảng cáo rác",
            "pred_sentiment": "Trung tính",
            "pred_urgency": "Thấp",
            "confidence": 0.96,
            "reason": "Chứa từ khóa quảng cáo / link spam",
        }

    # Câu đa ý (vừa khen vừa phàn nàn / đòi đổi trả) -> độ tin cậy thấp hơn để đẩy sang QC tay
    conflict = has_praise and (has_exchange or has_complaint)
    if has_exchange:
        return {
            "pred_category": "Đổi trả & Hoàn tiền",
            "pred_sentiment": "Tiêu cực" if (has_complaint or "sai" in low or "nhầm" in low or "chưa thấy" in low) else "Trung tính",
            "pred_urgency": "Cao" if ("giao" in low or "lỗi" in low or "loi" in low or "hoàn" in low or "hoan" in low) else "Trung bình",
            "confidence": 0.68 if conflict else 0.90,
            "reason": "Đa ý (khen + đổi trả)" if conflict else "Khớp từ khóa đổi trả/hoàn tiền",
        }

    # Bẫy thực tế của Baseline: câu mỉa mai khen trước rồi mới nói giao chậm/không nghe máy sẽ dễ bị đoán nhầm nếu dính từ khen mạnh!
    if has_praise and ("tuyệt vời" in low or "quá đỉnh" in low or "xuất sắc" in low or "cao cấp" in low) and not ("vỡ" in low or "hỏng" in low or "tắt ngóm" in low):
        return {
            "pred_category": "Khen ngợi & Hài lòng",
            "pred_sentiment": "Tích cực",
            "pred_urgency": "Thấp",
            "confidence": 0.62,
            "reason": "Nhận diện từ khen bề mặt (nghi có thể là câu mỉa mai)",
        }

    if has_complaint:
        return {
            "pred_category": "Khiếu nại & Báo lỗi",
            "pred_sentiment": "Tiêu cực",
            "pred_urgency": "Cao",
            "confidence": 0.66 if conflict else 0.91,
            "reason": "Đa ý (khen + báo lỗi)" if conflict else "Khớp từ khóa báo lỗi/khiếu nại",
        }

    if has_ask:
        return {
            "pred_category": "Hỏi giá & Tư vấn",
            "pred_sentiment": "Trung tính",
            "pred_urgency": "Trung bình" if ("ship" in low or "nhận" in low or "giá" in low or "gia" in low or "sz" in low) else "Thấp",
            "confidence": 0.88,
            "reason": "Khớp từ khóa hỏi giá/tư vấn",
        }

    if has_praise:
        return {
            "pred_category": "Khen ngợi & Hài lòng",
            "pred_sentiment": "Tích cực",
            "pred_urgency": "Thấp",
            "confidence": 0.91,
            "reason": "Khớp từ khóa hài lòng",
        }

    return {
        "pred_category": "Hỏi giá & Tư vấn",
        "pred_sentiment": "Trung tính",
        "pred_urgency": "Thấp",
        "confidence": 0.45,
        "reason": "Không khớp rõ từ khóa — cần người kiểm tra",
    }


def gemini_batch_label(rows: list[dict], api_key: str) -> list[dict] | None:
    """Gọi Gemini REST API theo lô để gán nhãn theo Guideline chuẩn JSON."""
    guideline = (
        "Bạn là chuyên viên gán nhãn dữ liệu tiếng Việt. Hãy phân loại danh sách phản hồi sau "
        "vào ĐÚNG 1 trong 5 nhãn: 'Hỏi giá & Tư vấn', 'Khiếu nại & Báo lỗi', "
        "'Đổi trả & Hoàn tiền', 'Khen ngợi & Hài lòng', 'Spam & Quảng cáo rác'.\n"
        "QUY TẮC BẮT BUỘC:\n"
        "1. Câu đa ý (vừa khen vừa báo lỗi/đổi trả): ưu tiên chọn 'Đổi trả & Hoàn tiền' hoặc 'Khiếu nại & Báo lỗi'.\n"
        "2. Câu mỉa mai / khen đểu (ví dụ 'Tuyệt vời quá ha, đặt tuần trước chưa thấy đâu'): gán 'Khiếu nại & Báo lỗi', sentiment 'Tiêu cực', urgency 'Cao'.\n"
        "3. Hiểu teencode tiếng Việt ('ib gia', 'sz', 'r', 'k', 'loi', 'hoan tien').\n"
        "Trả về JSON array gồm các object có đúng các key: "
        "feedback_id, pred_category, pred_sentiment ('Tích cực'/'Trung tính'/'Tiêu cực'), "
        "pred_urgency ('Cao'/'Trung bình'/'Thấp'), confidence (0.0-1.0), reason (ngắn gọn)."
    )
    payload_items = [{"feedback_id": r["feedback_id"], "comment_text": r["comment_text"]} for r in rows]
    body = json.dumps(
        {
            "contents": [
                {
                    "parts": [
                        {"text": guideline + "\n\nDữ liệu:\n" + json.dumps(payload_items, ensure_ascii=False)}
                    ]
                }
            ],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
        }
    ).encode("utf-8")

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text_out = data["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text_out)
        if isinstance(parsed, list) and len(parsed) == len(rows):
            return parsed
    except (urllib.error.URLError, KeyError, json.JSONDecodeError, TimeoutError) as exc:
        print(f"Cảnh báo gọi Gemini API thất bại ({exc}) -> chuyển về Rule-based Offline cho lô này.")
    return None


def label_dataframe(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Chạy gán nhãn (Gemini API nếu có GEMINI_API_KEY, ngược lại dùng Offline Baseline)."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    records = df.to_dict(orient="records")
    predictions = []
    mode_used = "Offline Rule-Based Baseline (Không cần API Key)"

    if api_key:
        print("Phát hiện GEMINI_API_KEY -> Đang chạy chế độ Live Gemini API theo lô 30 dòng...")
        mode_used = "Live Gemini API (gemini-2.5-flash)"
        batch_size = 30
        for start in range(0, len(records), batch_size):
            batch = records[start : start + batch_size]
            res = gemini_batch_label(batch, api_key)
            if res is None:
                mode_used = "Hybrid (Gemini API + Offline Fallback)"
                res = [rule_based_label(r["comment_text"]) for r in batch]
            predictions.extend(res)
    else:
        print("Chưa đặt GEMINI_API_KEY -> Đang chạy chế độ Offline Rule-Based Baseline...")
        predictions = [rule_based_label(r["comment_text"]) for r in records]

    pred_df = pd.DataFrame(predictions)
    out = pd.concat([df.reset_index(drop=True), pred_df[["pred_category", "pred_sentiment", "pred_urgency", "confidence", "reason"]]], axis=1)
    out["is_category_match"] = out["human_category"] == out["pred_category"]
    out["is_sentiment_match"] = out["human_sentiment"] == out["pred_sentiment"]
    out["needs_human_review"] = (out["confidence"] < 0.75) | (~out["is_category_match"])
    return out, mode_used


def save_charts(df: pd.DataFrame, cm: pd.DataFrame, acc_by_case: pd.DataFrame) -> None:
    """Vẽ 2 biểu đồ phân tích gán nhãn & Ma trận nhầm lẫn QC."""
    # Biểu đồ 1: Phân bố nhãn dự đoán & Độ chính xác theo loại ca khó
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4))

    cat_counts = df["pred_category"].value_counts().reindex(CATEGORIES, fill_value=0).iloc[::-1]
    bars1 = ax1.barh(cat_counts.index, cat_counts.values, color="#2563EB", height=0.55)
    ax1.set_title("Phân bố 240 phản hồi theo 5 nhóm nhãn", fontsize=12, fontweight="bold")
    ax1.set_xlabel("Số lượng phản hồi")
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    for b in bars1:
        w = b.get_width()
        ax1.text(w + 1.5, b.get_y() + b.get_height() / 2, f"{int(w)} ({w/len(df)*100:.1f}%)", va="center", fontsize=8.8)
    ax1.set_xlim(0, cat_counts.max() * 1.28)

    plot_case = acc_by_case.sort_values("Độ chính xác nhãn (%)")
    colors = ["#DC2626" if v < 75 else ("#F59E0B" if v < 90 else "#0D9488") for v in plot_case["Độ chính xác nhãn (%)"]]
    bars2 = ax2.barh(plot_case["Nhóm độ khó (case_type)"], plot_case["Độ chính xác nhãn (%)"], color=colors, height=0.55)
    ax2.set_title("Độ chính xác trước QC tay theo từng loại câu", fontsize=12, fontweight="bold")
    ax2.set_xlabel("Độ chính xác (%)")
    ax2.grid(axis="x", linestyle="--", alpha=0.35)
    for b, n_row in zip(bars2, plot_case["Số dòng"]):
        w = b.get_width()
        ax2.text(w + 1.5, b.get_y() + b.get_height() / 2, f"{w:.1f}% ({n_row} câu)", va="center", fontsize=8.8)
    ax2.set_xlim(0, 136)

    plt.tight_layout()
    plt.savefig(CHART_QC, dpi=150, bbox_inches="tight")
    plt.close(fig)

    # Biểu đồ 2: Ma trận nhầm lẫn (Confusion Matrix) bằng pure matplotlib
    short_labels = ["Hỏi giá", "Khiếu nại", "Đổi trả", "Khen ngợi", "Spam"]
    cm_vals = cm.values
    fig2, ax = plt.subplots(figsize=(7.8, 6.2))
    im = ax.imshow(cm_vals, cmap="Blues")
    ax.set_xticks(range(len(short_labels)))
    ax.set_yticks(range(len(short_labels)))
    ax.set_xticklabels(short_labels, rotation=20, ha="right", fontsize=9.5)
    ax.set_yticklabels(short_labels, fontsize=9.5)
    ax.set_xlabel("Nhãn máy dự đoán (Predicted)", fontsize=10.5, fontweight="bold")
    ax.set_ylabel("Nhãn chuẩn người duyệt (Ground Truth)", fontsize=10.5, fontweight="bold")
    ax.set_title("Ma Trận Nhầm Lẫn Kiểm Định Gán Nhãn (Confusion Matrix)", fontsize=12, fontweight="bold", pad=12)

    thresh = cm_vals.max() / 2.0
    for i in range(cm_vals.shape[0]):
        for j in range(cm_vals.shape[1]):
            val = int(cm_vals[i, j])
            ax.text(j, i, str(val), ha="center", va="center", color="white" if val > thresh else "#111827", fontweight="bold" if val > 0 else "normal")

    fig2.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    plt.tight_layout()
    plt.savefig(CHART_CM, dpi=150, bbox_inches="tight")
    plt.close(fig2)


def main() -> None:
    if not DATA_CSV.exists():
        generate_dataset_main()

    OUT_EXCEL.parent.mkdir(parents=True, exist_ok=True)
    CHART_QC.parent.mkdir(parents=True, exist_ok=True)

    df_raw = pd.read_csv(DATA_CSV)
    df_labeled, mode_used = label_dataframe(df_raw)

    cat_acc = df_labeled["is_category_match"].mean() * 100
    sent_acc = df_labeled["is_sentiment_match"].mean() * 100
    review_df = df_labeled[df_labeled["needs_human_review"]].copy()
    disagree_count = int((~df_labeled["is_category_match"]).sum())

    acc_by_case = (
        df_labeled.groupby("case_type")
        .agg(
            so_dong=("feedback_id", "count"),
            chinh_xac_nhan=("is_category_match", "mean"),
            chinh_xac_cam_xuc=("is_sentiment_match", "mean"),
            can_review=("needs_human_review", "sum"),
        )
        .reset_index()
    )
    acc_by_case["chinh_xac_nhan"] = (acc_by_case["chinh_xac_nhan"] * 100).round(1)
    acc_by_case["chinh_xac_cam_xuc"] = (acc_by_case["chinh_xac_cam_xuc"] * 100).round(1)
    acc_by_case.columns = [
        "Nhóm độ khó (case_type)",
        "Số dòng",
        "Độ chính xác nhãn (%)",
        "Độ chính xác cảm xúc (%)",
        "Số ca đẩy Human QC",
    ]

    cm = pd.crosstab(df_labeled["human_category"], df_labeled["pred_category"]).reindex(
        index=CATEGORIES, columns=CATEGORIES, fill_value=0
    )

    overview_df = pd.DataFrame(
        {
            "Chỉ số QC": [
                "Chế độ gán nhãn đã chạy",
                "Tổng số phản hồi kiểm định",
                "Độ chính xác phân loại Nhãn (Category Accuracy)",
                "Độ chính xác Cảm xúc (Sentiment Accuracy)",
                "Số ca máy gán lệch so với chuẩn (Disagreement)",
                "Tổng số ca cờ Human-in-the-Loop cần người duyệt tay",
            ],
            "Giá trị": [
                mode_used,
                len(df_labeled),
                f"{cat_acc:.2f}%",
                f"{sent_acc:.2f}%",
                disagree_count,
                len(review_df),
            ],
        }
    )

    print(f"\n=== KẾT QUẢ GÁN NHÃN & KIỂM ĐỊNH CHẤT LƯỢNG ({mode_used}) ===")
    print(overview_df.to_string(index=False))
    print("\nĐộ chính xác theo từng nhóm độ khó:")
    print(acc_by_case.sort_values("Độ chính xác nhãn (%)", ascending=False).to_string(index=False))
    print("\nMa trận nhầm lẫn (Hàng = Chuẩn người, Cột = Máy dự đoán):")
    print(cm)

    with pd.ExcelWriter(OUT_EXCEL, engine="openpyxl") as writer:
        overview_df.to_excel(writer, sheet_name="1_Tong_Quan_QC", index=False)
        acc_by_case.to_excel(writer, sheet_name="1_Tong_Quan_QC", startrow=len(overview_df) + 3, index=False)
        cm.to_excel(writer, sheet_name="2_Ma_Tran_Nham_Lan")
        review_df[
            [
                "feedback_id",
                "channel",
                "case_type",
                "comment_text",
                "human_category",
                "pred_category",
                "confidence",
                "reason",
            ]
        ].to_excel(writer, sheet_name="3_Ca_Can_Review_Tay", index=False)
        df_labeled.to_excel(writer, sheet_name="4_Du_Lieu_Da_Gan_Nhan", index=False)

    save_charts(df_labeled, cm, acc_by_case)
    print(f"\nĐã xuất Excel 4 sheet: {OUT_EXCEL}")
    print(f"Đã xuất biểu đồ QC: {CHART_QC}")
    print(f"Đã xuất ma trận nhầm lẫn: {CHART_CM}")


if __name__ == "__main__":
    main()
