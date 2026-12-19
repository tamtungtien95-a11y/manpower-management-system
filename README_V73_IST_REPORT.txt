V73 IST REPORT – bản tích hợp thử nghiệm
1. Giữ nguyên SQL_V72.sql và mm-create-account. Không chạy lại SQL V72 nếu đã dùng V72.
2. Chạy SQL_V73_IST_REPORT.sql trong SQL Editor đúng project juifxigovxddvmbwquyf.
3. Deploy Edge Function ist-report (verify_jwt=false vì hàm tự xác minh JWT và quyền ADM).
4. Trong Supabase Edge Function Secrets đặt IST_BOT_TOKEN và IST_GROUP_ID. Không đưa token lên GitHub.
5. Upload index.html, automation/report.py và .github/workflows/ist-report.yml cùng các file mới lên nhánh thử nghiệm. Không xóa file cũ. Kiểm thử trước khi merge main.
6. Đăng nhập ADM, tab ZALO BOT, chọn ngày, gửi thử hai ảnh vào nhóm thử nghiệm. Ảnh dùng đúng hàm tạo ảnh V72. Caption @ Phạm Thang là văn bản, chưa phải mention thật.
7. GitHub Settings > Secrets and variables > Actions: tạo secrets IST_ADM_LOGIN, IST_ADM_PASSWORD (nên dùng tài khoản ADM riêng cho báo cáo, không dùng mật khẩu cá nhân). Chỉ người tin cậy được sửa workflow. Sau khi kiểm thử và merge main, tạo variable IST_ENABLED=true. Workflow dùng trình duyệt Chromium cloud, không cần bật PC. GitHub Actions có thể trễ hoặc bỏ lịch; không đảm bảo đúng phút. Repository công khai có thể bị tắt lịch sau thời gian không hoạt động. Không lưu ảnh/log nhân sự lên GitHub.
8. 09:30/21:30 báo cáo đi làm, 17:00/05:00 OT; 05:00 dùng ngày hôm trước. Chỉ gửi khi dữ liệu điểm danh ngày đó có đúng một loại ca khớp lịch; nếu thiếu hoặc lẫn ca thì bỏ qua để tránh gửi nhầm. Lịch tự động chống trùng bằng log; trạng thái check_required cần kiểm tra nhóm trước khi gửi thủ công.
9. Tắt lịch bằng IST_ENABLED=false. Chưa tích hợp lệnh chat Zalo/webhook; chưa kiểm thử gửi thật do chưa có token và group ID. Không chạy workflow khi chưa kiểm thử.
