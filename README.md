# 🎓 AttendAI — Hệ thống Điểm danh & Giám sát Trạng thái Học tập bằng Thị giác Máy tính

> Ứng dụng desktop AI tự động hóa điểm danh sinh viên và phân tích hành vi học tập (tập trung, xao nhãng, giơ tay phát biểu) theo thời gian thực, chỉ sử dụng một camera thường gắn trong lớp học — không cần thiết bị phần cứng chuyên dụng, không cần kết nối Internet.

**Đồ án cuối kỳ — Môn Xử lý ảnh số (DIPR430685_06CLC)**
Trường Đại học Công nghệ Kỹ thuật TP.HCM — Khoa Công nghệ Thông tin
GVHD: PGS.TS Hoàng Văn Dũng · Nhóm 06

---

## 📌 Giới thiệu

Việc điểm danh và giám sát thái độ học tập theo cách thủ công tốn thời gian, mang tính chủ quan và không thể áp dụng liên tục cho các lớp học đông sinh viên. **AttendAI** giải quyết bài toán này bằng cách kết hợp mô hình phát hiện/bám vết đối tượng và mô hình nhận diện khuôn mặt sâu để:

- Nhận diện chính xác danh tính sinh viên một cách thụ động, không cần tương tác (không quẹt thẻ, không xếp hàng).
- Tự động ghi nhận điểm danh đầu giờ.
- Giám sát liên tục trạng thái học tập (tập trung / xao nhãng / giơ tay) trong suốt buổi học.
- Tổng hợp dữ liệu thành báo cáo trực quan hỗ trợ giảng viên và quản trị viên.

Toàn bộ pipeline xử lý chạy **on-premise** (tại máy chủ cục bộ), không truyền video ra ngoài Internet, đảm bảo quyền riêng tư dữ liệu sinh viên.

---

## ✨ Tính năng chính

| Nhóm chức năng | Mô tả |
|---|---|
| **Điểm danh tự động** | Nhận diện khuôn mặt sinh viên từ camera góc rộng, ghi nhận trạng thái Present / Late / Absent theo từng phiên học. |
| **Giám sát hành vi thời gian thực** | Phân loại trạng thái tập trung, xao nhãng (gục đầu) và giơ tay phát biểu dựa trên hình học khung xương. |
| **Bám vết đa đối tượng** | Duy trì định danh ổn định cho từng sinh viên xuyên suốt video, không bị đứt gãy khi đổi tư thế hoặc bị che khuất tạm thời. |
| **Quản trị dữ liệu** | Quản lý sinh viên, lớp học, giảng viên, phiên học và lịch sử điểm danh qua giao diện đồ họa. |
| **Phân quyền người dùng** | Giao diện riêng cho Quản trị viên (Admin) và Giảng viên (Teacher). |
| **Trợ lý truy vấn dữ liệu (RAG)** | Module `brain/` cho phép truy vấn dữ liệu điểm danh/hành vi bằng ngôn ngữ tự nhiên. |

---

## 🧠 Công nghệ & Thuật toán cốt lõi

| Thành phần | Công nghệ sử dụng |
|---|---|
| Phát hiện & bám vết người | **YOLOv26-Pose (Ultralytics)** — trích xuất 17 điểm mốc khớp xương (keypoints) + thuật toán tracking đa đối tượng |
| Nhận diện khuôn mặt | **DeepFace** (mạng lõi **Facenet/ArcFace**) — trích xuất vector đặc trưng khuôn mặt |
| Đối sánh danh tính | **Cosine Similarity** giữa vector khuôn mặt trích xuất và vector đã đăng ký |
| Phân loại hành vi | Đại số tọa độ hình học giữa các keypoints (vai, mắt, cổ tay) — không dùng mạng học sâu bổ sung để giữ hệ thống nhẹ, real-time |
| Tăng tốc suy luận | **TensorRT** (biên dịch mô hình `.engine` từ PyTorch), input size tối ưu 416px |
| Ngôn ngữ lập trình | **Python 3.13** |
| Giao diện người dùng | GUI desktop (module `gui/`) |
| Cơ sở dữ liệu | **SQLite** (nhúng, không cần cài đặt server riêng) |
| Xử lý ảnh nền tảng | **OpenCV** |

---

## 🏗️ Kiến trúc hệ thống

```
Camera (video stream)
      │
      ▼
[YOLOv26-Pose + Tracking]  →  Hộp bao + 17 keypoints + ID bám vết
      │
      ├── ID mới? → Cắt khuôn mặt → [DeepFace/Facenet] → Vector đặc trưng
      │                                       │
      │                              [Cosine Similarity] → Đối chiếu CSDL sinh viên
      │
      ▼
[Phân tích hình học tọa độ] → Trạng thái: Tập trung / Xao nhãng / Giơ tay
      │
      ▼
[Buffer & Time-gate đồng bộ] → Ghi định kỳ xuống SQLite
      │
      ▼
[GUI hiển thị real-time + Dashboard thống kê]
```

**Nguyên tắc thiết kế đa luồng:** luồng giao diện (UI) và luồng xử lý thị giác máy tính tách biệt hoàn toàn, giao tiếp qua cơ chế truyền tín hiệu an toàn — đảm bảo UI không bị treo khi mô hình AI đang xử lý khung hình.

**Tối ưu tài nguyên:**
- Bộ đệm (cache) danh tính trong RAM: chỉ chạy DeepFace một lần cho mỗi ID mới, các khung hình sau đó tái sử dụng kết quả.
- Cơ chế "time-gate": chỉ ghi dữ liệu xuống SQLite theo chu kỳ vài giây thay vì mỗi khung hình, tránh nghẽn I/O đĩa cứng.
- TensorFlow Memory-Growth: cấp phát VRAM động cho DeepFace, nhường tài nguyên GPU cho TensorRT.

---

## 📁 Cấu trúc thư mục dự án

```
├── assets/                 # Icon và hình ảnh giao diện GUI
├── brain/                  # RAG agent — truy vấn dữ liệu bằng ngôn ngữ tự nhiên + vector DB
├── core/                   # Pipeline AI real-time: nhận diện khuôn mặt, pose estimation, điều phối frame
├── database/                # Kết nối SQLite + CRUD cho Student, User, Attendance, LectureSession, Classroom, LearningStatus
├── dataset_enrollment/      # Ảnh gốc sinh viên dùng để tính face embedding lúc đăng ký
├── gui/                     # Màn hình đăng nhập/điểm danh/quản lý, sidebar, controller, theme
├── voice/                   # (Định hướng phát triển) Module điều khiển bằng giọng nói
├── config.py                # Khai báo tập trung đường dẫn database, dataset
├── db_helper.py              # Lớp tiện ích thao tác nhanh với SQLite
├── delete_db.py               # Reset database
├── generate_icons.py          # Tạo/chuyển đổi icon giao diện
├── main.py                    # Điểm khởi động ứng dụng (entry point)
├── requirements.txt            # Danh sách thư viện phụ thuộc
├── test_db.py                   # Script kiểm tra kết nối database
├── view_db.py                    # Công cụ xem nhanh nội dung database (debug)
└── yolo26n-pose.pt                # Trọng số mô hình YOLO Pose (phát hiện người + 17 keypoints)
```

---

## 🗄️ Thiết kế cơ sở dữ liệu (SQLite)

Hệ thống gồm 6 bảng chính, liên kết qua khóa ngoại:

| Bảng | Vai trò |
|---|---|
| `Student` | Hồ sơ sinh viên: mã số, họ tên, lớp, email, đường dẫn ảnh, face embedding. |
| `User` | Tài khoản giảng viên/quản trị viên: mật khẩu đã hash, phân quyền (role), trạng thái hoạt động. |
| `Classroom` | Danh mục lớp học: mã lớp, tên lớp, khoa, niên khóa. |
| `LectureSession` | Phiên giảng dạy: môn học, lớp, giảng viên phụ trách, ngày giờ, trạng thái (scheduled/ongoing/completed). |
| `Attendance` | Bản ghi điểm danh: phiên học, sinh viên, thời gian check-in, trạng thái (Present/Absent/Late), hành vi ban đầu. |
| `LearningStatus` (nhật ký hành vi chu kỳ) | Log trạng thái tập trung/xao nhãng/giơ tay theo từng chu kỳ thời gian trong buổi học. |

> Sơ đồ ERD chi tiết được trình bày trong báo cáo đồ án (Chương 3, mục 3.2).

---

## ⚙️ Yêu cầu hệ thống

| Thành phần | Cấu hình tối thiểu / khuyến nghị |
|---|---|
| CPU | Intel Core i5 / AMD Ryzen 5 thế hệ mới trở lên |
| RAM | Tối thiểu 16GB DDR4 |
| Lưu trữ | SSD ≥ 256GB |
| GPU | NVIDIA GTX/RTX có CUDA cores (khuyến nghị RTX 3050 trở lên) |
| Camera | USB, độ phân giải 720p/1080p, góc rộng |
| Hệ điều hành | Windows 10/11 hoặc Linux tương đương |
| Python | 3.13 |

---

## 🚀 Cài đặt & Chạy chương trình

```bash
# 1. Clone dự án
git clone <repository-url>
cd <project-folder>

# 2. Tạo môi trường ảo (khuyến nghị)
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Linux/macOS

# 3. Cài đặt thư viện phụ thuộc
pip install -r requirements.txt

# 4. Khởi động ứng dụng
python main.py
```

> **Lưu ý:** `requirements.txt` yêu cầu `numpy>=1.26.0` (tương thích Python 3.13) và `tensorrt>=10.0.0,<11.0.0` để chạy pipeline tăng tốc GPU. Cần cài driver NVIDIA + CUDA Toolkit tương ứng trước khi chạy suy luận TensorRT.

---

## 📊 Kết quả thực nghiệm

**Hiệu năng xử lý** (đo trên GPU NVIDIA RTX 3050, input size 416px, model TensorRT `.engine` ~16MB):

| Kịch bản | Tốc độ xử lý | Độ trễ luồng | VRAM sử dụng |
|---|---|---|---|
| Sảnh chờ / Lớp trống | 30.0 FPS | Dưới 5ms | ~850 MiB |
| Lớp nhỏ (1–5 SV) | 29.8 FPS | 12–15ms | ~1.6 GiB |
| Giảng đường vừa (10–20 SV) | 28.5 FPS | 22–28ms | ~2.1 GiB |
| Tải đỉnh (mật độ SV cao) | 25.4 FPS | — | — |

**Độ chính xác các module:**

| Module | Số mẫu thử | Số lượng đúng | Tỷ lệ chính xác |
|---|---|---|---|
| Nhận diện điểm danh | 10 | 10 | 100% |
| Nhận diện trạng thái tập trung | 10 | 9 | 90% |
| Nhận diện hành vi mất tập trung | 10 | 8 | 80% |

*Sai số chủ yếu do ngược sáng mạnh, góc nghiêng mặt lớn hoặc sinh viên bị che khuất bởi hàng ghế phía trước.*

---

## ⚠️ Hạn chế hiện tại

- Độ chính xác phụ thuộc vào điều kiện ánh sáng và góc lắp đặt camera.
- Hiệu quả giảm khi mật độ chỗ ngồi dày đặc gây che khuất một phần cơ thể sinh viên.
- Phù hợp nhất với lớp học quy mô vừa và nhỏ, vị trí ngồi tương đối ổn định.

## 🔭 Hướng phát triển

- Hỗ trợ đa camera để tạo góc nhìn 3 chiều, giảm điểm mù trong lớp đông.
- Tích hợp phân tích dữ liệu lớn để tự động trực quan hóa xu hướng tập trung theo từng chủ đề bài giảng.
- Hoàn thiện module điều khiển bằng giọng nói (`voice/`).

---

## 👥 Nhóm thực hiện — Nhóm 06

| MSSV | Họ và tên | Mức độ đóng góp |
|---|---|---|
| 23110136 | Trần Huỳnh Chí Nguyên (Trưởng nhóm) | 100% |
| 23110097 | Phan Phúc Hậu | 100% |
| 23110122 | Trần Cẩm Long | 100% |

---

## 📚 Tài liệu tham khảo

1. [Python Documentation](https://docs.python.org/3/)
2. [OpenCV Documentation](https://docs.opencv.org/)
3. [SQLite3 — Python Docs](https://docs.python.org/3/library/sqlite3.html)
4. [YOLO Pose Estimation — Ultralytics](https://docs.ultralytics.com/tasks/pose/)
5. [DeepFace](https://github.com/serengil/deepface)
6. [Cosine Similarity](https://www.geeksforgeeks.org/cosine-similarity/)
7. [Multi-Object Tracking — Ultralytics](https://docs.ultralytics.com/modes/track/)
