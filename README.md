# KubeLab

Trang luyện thi CKA cá nhân trên Ubuntu. Chạy `./start.sh` rồi mở http://127.0.0.1:8765. Nếu cài từ mã nguồn, cần Node.js 22, npm, Bubblewrap cho phép user namespace, Python 3 với PyYAML, bash, vim.tiny và nano. Chạy `npm ci` một lần để cài thư viện.

## Làm bài

- Nhấn **Bắt đầu** để tính giờ 120 phút hoặc làm tự do. Gõ `k help`, `k get nodes`, `k get pods -A` trong terminal.
- Dùng Ctrl+Shift+C/V để sao chép và dán. Dùng `EDITOR=nano k edit ...` nếu thích nano. Các tab cùng dùng thư mục làm việc và dữ liệu Kubernetes.
- Các câu có tổng trọng số 100. Mỗi tiêu chí trong một câu được chia đều điểm. Dấu “Đã làm” dùng để theo dõi. Nộp bài hoặc hết giờ sẽ chấm trạng thái hiện tại. Bấm vào từng câu trong kết quả để xem chi tiết.
- Mở **Tài liệu → Làm lại từ đầu** để xóa bài cũ và khởi tạo đề. Chỉ dùng một cửa sổ trình duyệt cho mỗi lượt thi.

## Phạm vi

Đề tự soạn. Bash chạy trong Bubblewrap, không có mạng ngoài và không gắn thư mục cá nhân của máy chủ. Kubectl mô phỏng các thao tác của đề bằng Python. Trạng thái Pod, scheduler, quyền, cấu hình mạng và lưu trữ chỉ được biểu diễn bằng dữ liệu. Không có Kubernetes API server, kubelet, container đang chạy hoặc bộ xác thực manifest đầy đủ. Một số lệnh, cờ và cấu hình tương đương có thể chưa được hỗ trợ.

Lab dành cho một người dùng tin cậy. Chỉ lắng nghe trên loopback. Không chuyển tiếp cổng ra ngoài. Tài nguyên và file lab được lưu ở `.lab/` và chia sẻ giữa các kết nối. Đồng hồ, cờ, điểm và ghi chú được lưu trong localStorage theo địa chỉ trình duyệt. Đóng trang sẽ ngắt Bash. Nếu hết giờ khi trang đóng, bài được chấm khi mở lại.

## Kiểm tra

Chạy `npm test` để kiểm tra bộ chấm trong bộ nhớ riêng. Khi server đang chạy, `node smoke.js` thử kết nối WebSocket và đọc danh sách tài nguyên của lab.

## Lab 02 nâng cao

Chạy `./start-advanced.sh` rồi mở http://127.0.0.1:8766. Lab 02 có 20 câu, 120 phút và 72 tiêu chí. Trạng thái nằm trong `.advanced/`. Hai máy chủ có thể chạy đồng thời. Dùng liên kết phía trên danh sách câu để chuyển lab sau khi đã khởi động cả hai.

Lệnh `ssh worker-1` trong terminal lab mở shell mô phỏng. Dùng `exit` để quay về. Các thao tác apt, kubeadm và systemctl trong shell này chỉ mô phỏng quy trình nâng cấp của đề, không thay đổi hệ điều hành. Gõ `k help` hoặc mở gợi ý của từng câu để xem cú pháp. Rollout sử dụng lịch sử Pod template. Lab không mô phỏng thời gian khởi động, quá trình phân phối tải hoặc lưu lượng mạng thật. Một số câu chấm cả lịch sử thao tác. Thao tác sai tạo thêm revision sẽ được giữ lại cho đến khi làm lại đề.

Chạy `npm test` để thử cả hai bộ đề trong bộ nhớ, không ảnh hưởng đến tiến độ.

## Phòng thi LAN nhiều tài khoản

Dịch vụ LAN riêng chạy HTTPS trên card VirtualBox `192.168.56.105:9443`. Cổng 8765 và 8766 vẫn là lab cá nhân. Không chia sẻ hai cổng này. Dùng bản LAN trong nhóm tin cậy có tài khoản riêng. Không công khai ra Internet. Đây là môi trường luyện tập có Bash và kubectl mô phỏng, không có cơ chế chống gian lận.

### Quản trị trên Ubuntu

Từ thư mục `~/ipa-dev/cka-lab` chạy `./run-lan.sh` sau khi khởi động lại VM nếu dịch vụ chưa chạy. Yêu cầu Ubuntu có systemd user manager, Bubblewrap, Node.js 22, openssl, npm, Python 3 với PyYAML, vim.tiny, nano. Địa chỉ VM được đặt ở accounts.js và Share-KubeLab.ps1.

```bash
systemctl --user status kubelab-lan
journalctl --user-unit=kubelab-lan -n 20
systemctl --user stop kubelab-lan
```

Tài khoản do quản trị viên cấp. Đọc mật khẩu ban đầu trong `.lan/initial.txt` trên VM, gửi riêng cho từng người rồi xóa file này khi đã bàn giao. Mật khẩu lưu trong file này không được cập nhật khi đặt lại. Mã băm mật khẩu và dữ liệu học viên nằm trong `.lan/`. Không chia sẻ thư mục này. Dùng từng lệnh riêng khi cần.

| Lệnh | Tác dụng |
| --- | --- |
| `./lan.sh list` | Liệt kê tài khoản, kể cả tài khoản bị khóa |
| `./lan.sh add an01 binh02` | Tạo hai tài khoản, in mật khẩu ngẫu nhiên một lần |
| `./lan.sh password an01` | Cấp mật khẩu mới và mở khóa tài khoản |
| `./lan.sh disable an01` | Khóa đăng nhập và ngắt phiên, giữ dữ liệu |
| `./lan.sh init` | Hiển thị địa chỉ và dấu vân tay SHA256 của chứng chỉ |
| `./lan.sh renew` | Cấp lại chứng chỉ tự ký, cần thông báo SHA256 mới |

Mỗi tài khoản có một phiên đăng nhập trong 8 giờ. Đăng nhập lại ngắt phiên trước. Mở lại cùng đề sẽ ngắt tab trình duyệt cũ của đề đó. Phiên terminal ngắt sau 45 phút không hoạt động. Tải lại trang để kết nối lại. Điểm, ghi chú và thời gian lưu theo từng tài khoản và đề trên máy chủ. Điểm chốt khi nộp hoặc khi trang đang mở và hết giờ. Nếu đã đóng trang, hệ thống chấm khi mở lại. File chưa lưu trong vi có thể mất khi ngắt shell.

### Bật chia sẻ trên máy Windows chạy VirtualBox

Dùng PowerShell Run as Administrator trong thư mục cá nhân. Cần OpenSSH Client, IP Helper và kết nối từ Windows tới VM qua card host-only. Script dùng netsh portproxy và tạo quy tắc Windows Firewall cho mạng con và card mạng tương ứng với IP đã chọn, chỉ trên mạng Private hoặc Domain. Script không tự thay đổi loại mạng. Ngoài các địa chỉ riêng, script chấp nhận 107.98.39.29 khi IP được gán trực tiếp cho card mạng Windows. Nếu có nhiều card, dùng tham số `-LanIP` với IPv4 mạng LAN của máy Windows.

```powershell
Set-Location $HOME
scp dev@192.168.56.105:/home/dev/ipa-dev/cka-lab/Share-KubeLab.ps1 .
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\Share-KubeLab.ps1
```

Script dùng SSH để thêm IP Windows vào chứng chỉ của VM và in địa chỉ truy cập. Nếu mở trang thấy cảnh báo chứng chỉ tự ký, kiểm tra SHA256 của chứng chỉ qua kênh tin cậy với quản trị viên trước khi nhập tài khoản. Không đăng nhập nếu thông tin không khớp. Có thể cấu hình chứng chỉ của tổ chức bằng cách thay cặp cert.pem và key.pem trong thư mục được chỉ định tại `.lan/network.json` rồi khởi động lại dịch vụ. Lệnh renew và đổi IP tạo lại cặp chứng chỉ.

Kiểm tra từ máy Windows khác bằng `Test-NetConnection -ComputerName <IP-Windows> -Port 9443`. Máy chủ Windows và VM đều cần chạy. Nếu Windows đổi IP, dừng chia sẻ và chạy lại script. Dừng chia sẻ bằng PowerShell quản trị viên tại cùng thư mục.

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\Share-KubeLab.ps1 -Stop
```

Tài liệu Microsoft về [netsh interface portproxy](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/netsh-interface) và [New-NetFirewallRule](https://learn.microsoft.com/en-us/powershell/module/netsecurity/new-netfirewallrule).

### Giới hạn vận hành

Mỗi terminal dùng namespace Bubblewrap và systemd scope riêng. Giới hạn tài nguyên phụ thuộc controller được cấp cho systemd user. Có giới hạn kích thước mỗi file, chưa có hạn mức tổng dung lượng theo học viên. Kiểm tra `df -h .` trước khi tăng số người. Dịch vụ là transient user service, không tự cài khởi động sau reboot. Sau khi VM hoạt động trở lại, chạy `./run-lan.sh` nếu cần.

Để kiểm thử lại, tạo hai tài khoản thử có tiền tố test_ bằng `./lan.sh add test_one test_two | node test_lan.js`. Bài kiểm thử reset dữ liệu của tài khoản thử thứ nhất. Sau đó khóa cả hai bằng `./lan.sh disable test_one test_two`.

## Bản offline độc lập

Mở `offline/dist/KubeLab.html` trực tiếp bằng trình duyệt. Chia sẻ `offline/dist/KubeLab-Offline.zip` cho học viên. Xem [hướng dẫn build và sử dụng](offline/GUIDE.md) để đóng gói lại. Bản offline không dùng máy chủ hay tài khoản LAN.
