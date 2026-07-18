<!-- README.md -->
"# Project-3-at-school" 
- Python dùng bản 3.13.3  -> tải bản 3.13.x là đc rồi

- dùng lệnh này để cài các module/lib cần thiết: pip install -r requirements.txt

-> Trước tiên phải tạo database có tên: project_3

- Tạo migrate cho db: flask db init

- Commit db: flask db migrate -m "init"

- Tạo Bảng trong db: flask db upgrade

- Sau đó run server: python run.py

- Huy:
- pip install flask-cors
- ở phần config.py tôi dùng cái có mật khẩu
- Phần đăng nhập đăng xuất thêm trả về role để phân biệt khi đăng nhập
- 

====
Ví dụ khi sửa database thêm cột, sửa cột, xóa cột,...:

flask db migrate -m "add role column"
flask db upgrade

====
Tạo user role: admin -> chạy: python create_admin.py
