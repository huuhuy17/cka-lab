# KubeLab Offline — Hướng dẫn sử dụng và build

## 1. Mở bài thi trên Windows

1. Nhận KubeLab-Offline.zip từ người phụ trách qua kênh chia sẻ được phép.
2. Bấm chuột phải, chọn Extract All (Giải nén tất cả). Đặt thư mục ở vị trí ổn định.
3. Mở KubeLab.html bằng Chrome hoặc Edge trên máy tính. Thanh địa chỉ bắt đầu bằng file:///. Chờ đến khi thấy dấu nhắc candidate@cka.
4. Gõ k get nodes rồi Enter. Khi thấy ba node, môi trường đã sẵn sàng.
5. Mở Lab 02 bằng liên kết trên bảng số câu. Bấm Bắt đầu khi muốn tính giờ hoặc luyện tự do.

Bản dùng ngay chứa bộ chạy Python WebAssembly và các thư viện trong HTML. Không cần cài đặt Python, Node.js, Docker, kubectl, máy ảo hay extension. Không cần quyền quản trị, mở cổng, chạy web server, SSH tới máy chủ hay kết nối Internet để làm bài. Mỗi học viên dùng bản riêng trên máy của mình. Không cần gửi tài khoản, mật khẩu, khóa riêng hoặc cấu hình mạng.

## 2. Làm bài

| Đề | Nội dung | Thời gian |
| --- | --- | --- |
| Lab 01 | 16 câu cơ bản về Pod, Deployment, Service, Storage, NetworkPolicy, RBAC | 120 phút |
| Lab 02 | 20 câu nâng cao về nâng cấp node, rollout, annotation, probe, quyền, Ingress, CronJob | 120 phút |

- Nhấn dấu + trên thanh terminal để mở nhiều phiên dùng chung tài nguyên trong một đề.
- Bấm Tab để hoàn thành lệnh. Phím ↑ và ↓ xem lịch sử. Ctrl+U xóa phần trước con trỏ. Ctrl+C hủy dòng hiện tại. Ctrl+V dán từ clipboard.
- Đánh dấu và Đã làm chỉ phục vụ theo dõi. Nộp bài chấm tất cả tiêu chí trên thang 100. Chọn câu bị trừ điểm để so sánh yêu cầu, giá trị thực tế và lệnh kiểm tra.
- Đồng hồ đã khởi động vẫn tính thời gian khi đóng trang. Bấm tạm dừng trước khi rời máy nếu cần. Nếu hết giờ khi trang đóng, bài được chấm lúc mở lại.
- Chọn Tài liệu → Làm lại đề này để xóa tài nguyên, file ảo, ghi chú, điểm và đồng hồ của riêng đề đang mở. Bản sao lưu đã tải về vẫn còn.

## 3. Ví dụ thực hành trong terminal

Các lệnh sau chạy trong KubeLab, không chạy trong PowerShell.

    help
    k help
    k get pods -A
    k get nodes -o wide
    k -n prod get deploy -o yaml
    k get pods -A | grep prod
    k run demo --image=nginx:1.27 --dry-run=client -o yaml > demo.yaml
    vi demo.yaml
    cat demo.yaml
    k apply -f demo.yaml
    k get pod demo -o yaml
    k delete pod demo

Trong vi hoặc vim, bấm i để nhập, Esc để về chế độ lệnh, dd xóa dòng, u hoàn tác, /text rồi Enter để tìm. Dùng :w để lưu, :wq để lưu và đóng, :q! để bỏ thay đổi. Nếu không quen Vim, dùng nano demo.yaml và nút Lưu và thoát. Dùng k edit deploy TEN -n NAMESPACE để sửa tài nguyên đã có. Lưu file trong editor và đóng trước khi nộp hoặc chuyển lab.

Ví dụ riêng cho Lab 02

    k -n prod rollout history deploy/search
    k -n prod annotate deploy billing --list
    ssh worker-1
    kubelet --version
    exit

Các lệnh trên thao tác với dữ liệu mô phỏng. Shell hỗ trợ một tập con lệnh Linux, kubectl và Vim phục vụ đề. Không có Bash hệ thống, SSH thật, API server, scheduler hay container thật. File là văn bản ảo. Các lệnh k logs hiển thị log mẫu, không truyền log trực tiếp. grep tìm chuỗi thông thường. Không hỗ trợ đầy đủ script shell, biến, mọi cờ kubectl hay mọi dạng manifest tương đương. Xem help và Gợi ý khi gặp lỗi.

## 4. Sao lưu và chuyển máy

Dữ liệu lưu trong localStorage của trình duyệt theo từng đề. Giữ cùng vị trí file, trình duyệt và hồ sơ. Chỉ mở một cửa sổ của cùng đề mỗi lần. Không dùng cửa sổ ẩn danh nếu muốn giữ bài. Khi thay đổi vị trí file, đổi trình duyệt hoặc xóa dữ liệu duyệt web, tiến độ có thể mất.

1. Trước khi đóng, chọn Tài liệu → Xuất bản sao. Trình duyệt tải xuống KubeLab-01.json hoặc KubeLab-02.json.
2. Trên máy đích mở đúng Lab 01 hoặc 02, chọn Tài liệu → Nhập bản sao và chọn file JSON tương ứng. Thao tác thay thế bài hiện tại. Chỉ dùng bản sao do bạn tạo.
3. Làm riêng cho từng đề. Bản sao bao gồm cả tài nguyên, ghi chú và file đã lưu. Không nhập dữ liệu nhạy cảm hay mật khẩu thật vào lab. Không chia sẻ file JSON kèm đề cho đồng nghiệp.

Bản offline không đồng bộ với VM hoặc tài khoản LAN. Học viên bắt đầu từ đề trắng. Người tổ chức không nhận điểm tự động. Có thể gửi ảnh chụp màn hình kết quả theo quy định của đơn vị. Đây là công cụ tự luyện, không có cơ chế chống gian lận.

## 5. Build lại không cần Internet

Chỉ cần phần này khi sửa mã nguồn. Dùng KubeLab-Source.zip và Python 3.10 đến 3.12. Thư viện cần thiết đã có trong offline/vendor. Các bước build thông thường chỉ dùng thư viện chuẩn Python, không cần npm install hay pip install.

Windows PowerShell, từ thư mục chứa KubeLab-Source.zip

    Expand-Archive -Path .\KubeLab-Source.zip -DestinationPath .\KubeLab-build
    Set-Location .\KubeLab-build\KubeLab\offline
    py -3 test_shell.py
    py -3 build.py
    Start-Process .\dist\KubeLab.html

Nếu không có lệnh py, thay py -3 bằng python sau khi kiểm tra python --version.

Ubuntu hoặc macOS, từ thư mục chứa KubeLab-Source.zip

    unzip KubeLab-Source.zip -d KubeLab-build
    cd KubeLab-build/KubeLab/offline
    python3 test_shell.py
    python3 build.py

Nếu đang ở thư mục dự án gốc trên Ubuntu, chạy trực tiếp hai lệnh sau

    python3 offline/test_shell.py
    python3 offline/build.py

Đầu ra trong thư mục offline/dist

- KubeLab.html — trang tự chứa, có thể mở trực tiếp.
- KubeLab-Offline.zip — chia sẻ gói này cho người làm bài, có hướng dẫn và giấy phép.
- KubeLab-Source.zip — bộ mã nguồn, bài kiểm thử và thư viện để build lại. Có chứa lời giải kiểm thử.
- HUONG-DAN.txt — bản hướng dẫn UTF-8 cho Notepad.

Build in giá trị SHA256 của hai gói. Có thể so sánh bản tải về trên Windows bằng Get-FileHash .\KubeLab-Offline.zip -Algorithm SHA256.

## 6. Chỉnh sửa và kiểm tra

- public/app.js chứa giao diện và Lab 01. public/advanced.js chứa Lab 02.
- lab.py và advanced.py cung cấp tài nguyên, thao tác mô phỏng và tiêu chí chấm. Khi sửa đề, đảm bảo số tiêu chí và thứ tự khớp với yêu cầu trên màn hình.
- offline/shell.py xử lý lệnh, offline/worker.js chạy Python, offline/offline.js quản lý terminal, editor và lưu trữ. offline/build.py ghép thành một trang HTML.
- Giữ nguyên cấu trúc thư mục của mã nguồn. build.py kiểm tra các đoạn tích hợp với giao diện gốc và có thể báo lỗi nếu đổi tên các hàm.
- Chỉ khi cần lấy lại thư viện từ npm và có quyền truy cập mạng, chạy npm ci --ignore-scripts rồi python3 vendor.py tại thư mục offline. Sau đó chạy kiểm thử và build lại. Thao tác này không cần cho gói nguồn đã phát hành.
- Kiểm tra nhanh sau build bằng cách ngắt mạng, mở file trực tiếp, chạy k get nodes, thử Tab, sửa YAML, nộp bài và tải lại. Chuyển sang Lab 02, thử rollout history và làm lại đề này. Xác minh Lab 01 giữ nguyên kết quả.

## 7. Xử lý sự cố

- Không thấy terminal khi mở file ZIP trực tiếp hoặc trong ứng dụng xem trước tài liệu. Giải nén trước, chọn Open with → Chrome hoặc Edge.
- Trình duyệt chặn WebAssembly, Worker hoặc file HTML nội bộ. Dùng trình duyệt được đơn vị cho phép hoặc liên hệ IT. Không cần thay đổi tường lửa hay tắt cơ chế bảo vệ của trình duyệt.
- Không lưu được dữ liệu. Xuất bản sao ngay, kiểm tra dung lượng lưu trữ của trình duyệt và thử trong hồ sơ thường. Chỉ dùng file văn bản nhỏ.
- Dán bằng Ctrl+Shift+V bị từ chối. Đặt con trỏ trong terminal và dùng Ctrl+V. Trong Vim, bấm i trước khi dán.
