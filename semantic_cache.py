import os
import time
import numpy as np
from google import genai

# Khởi tạo client (cần thiết lập biến môi trường GEMINI_API_KEY)
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))


def get_embedding(text: str) -> np.ndarray:
    """Chuyển đổi câu hỏi thành vector số học."""
    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents=text,
    )
    return np.array(response.embeddings[0].values)


def cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    """Tính độ tương đồng Cosine giữa 2 vector (giá trị từ -1 đến 1)."""
    return float(np.dot(vec_a, vec_b) / (np.linalg.norm(vec_a) * np.linalg.norm(vec_b)))


class SemanticCache:
    def __init__(self, threshold: float = 0.85):
        self.threshold = threshold
        self.cache = []  # Lưu danh sách các dict: {"query", "vector", "response"}

    def get(self, query_vector: np.ndarray):
        if not self.cache:
            return None, None  # Cache trống: chưa có gì để so sánh

        best_match = None
        best_score = -1.0

        for item in self.cache:
            score = cosine_similarity(query_vector, item["vector"])
            if score > best_score:
                best_score = score
                best_match = item

        if best_match and best_score >= self.threshold:
            return best_match["response"], best_score
        return None, best_score

    def set(self, query: str, query_vector: np.ndarray, response: str):
        self.cache.append(
            {"query": query, "vector": query_vector, "response": response}
        )


def call_llm_agent(query: str) -> str:
    """Giả lập Agent gọi LLM để trả lời dựa trên chính sách."""
    system_prompt = (
        "Bạn là nhân viên CSKH. Chính sách: Hàng lỗi được đổi mới 1-1 miễn phí "
        "trong vòng 7 ngày, phí vận chuyển do shop chịu. Trả lời ngắn gọn."
    )
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=f"{system_prompt}\n\nKhách hỏi: {query}",
    )
    return response.text.strip()


# --- CHẠY THỬ NGHIỆM ---
cache = SemanticCache(threshold=0.85)

queries = [
    "Shop ơi, hàng giao bị lỗi thì tôi có được đổi mới không và mất phí không?",
    "Mình nhận đồ bị hỏng, bên bạn có hỗ trợ 1 đổi 1 miễn phí ko?",
    "Làm sao để hủy đơn hàng khi chưa giao?",
]

for i, q in enumerate(queries, 1):
    start_time = time.time()
    q_vec = get_embedding(q)
    cached_answer, score = cache.get(q_vec)

    print(f"\n--- Khách hàng {i}: {q} ---")
    if cached_answer:
        elapsed = (time.time() - start_time) * 1000
        print(
            f"🟢 CACHE HIT (Độ tương đồng: {score:.4f} | Thời gian: {elapsed:.0f}ms | Cost LLM: $0)"
        )
        print(f"Trả lời: {cached_answer}")
    else:
        answer = call_llm_agent(q)
        cache.set(q, q_vec, answer)
        elapsed = (time.time() - start_time) * 1000
        score_str = f"{score:.4f}" if score is not None else "N/A"
        print(
            f"🔴 CACHE MISS (Độ tương đồng cao nhất: {score_str} | Thời gian: {elapsed:.0f}ms)"
        )
        print(f"Trả lời: {answer}")
