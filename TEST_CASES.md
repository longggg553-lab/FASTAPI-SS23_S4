# TEST CASES

## TC01 - Token hợp lệ

GET /exams

Authorization:
Bearer <valid_user_token>

Expected:
200 OK

---

## TC02 - Token không hợp lệ

GET /exams

Authorization:
Bearer invalid-token

Expected:
401 Unauthorized

---

## TC03 - Token hết hạn

GET /exams

Authorization:
Bearer <expired_token>

Expected:
401 Unauthorized

---

## TC04 - User truy cập Admin API

POST /admin/exams

Authorization:
Bearer <student01_token>

Expected:
403 Forbidden

---

## TC05 - Admin tạo ca thi

POST /admin/exams

Authorization:
Bearer <admin_token>

Expected:
200 OK

---

## TC06 - User khóa ca thi

PATCH /admin/exams/1/lock

Authorization:
Bearer <student01_token>

Expected:
403 Forbidden

---

## TC07 - User xem kết quả của chính mình

GET /users/student01/results

Authorization:
Bearer <student01_token>

Expected:
200 OK

Chỉ trả kết quả của student01.

---

## TC08 - User đổi ID trên URL

GET /users/student02/results

Authorization:
Bearer <student01_token>

Expected:
403 Forbidden

User không được xem kết quả của student02.

---

## TC09 - Admin xem kết quả của user khác

GET /users/student02/results

Authorization:
Bearer <admin_token>

Expected:
200 OK

---

## TC10 - Admin xem toàn bộ kết quả

GET /admin/results

Authorization:
Bearer <admin_token>

Expected:
200 OK

---

## TC11 - User xem toàn bộ kết quả

GET /admin/results

Authorization:
Bearer <student01_token>

Expected:
403 Forbidden

---

## TC12 - OPTIONS CORS preflight

OPTIONS /admin/exams

Origin:
http://localhost:5173

Access-Control-Request-Method:
POST

Expected:

Không trả 401 vì thiếu JWT.

CORS preflight được xử lý.

---

## TC13 - Health public

GET /health

Không gửi Authorization.

Expected:
200 OK

---

## TC14 - Path parameter

PATCH /admin/exams/10/lock

Authorization:
Bearer <admin_token>

Expected:

Không bị lỗi vì Middleware không so sánh path bằng chuỗi cứng.

Dependency require_admin xử lý quyền.

---

## TC15 - Endpoint mới vẫn được bảo vệ

DELETE /admin/exams/1

Authorization:
Bearer <student01_token>

Expected:
403 Forbidden

---

## TC16 - Header request ID

GET /health

Expected response có:

X-Request-ID

---

## TC17 - Header process time

GET /health

Expected response có:

X-Process-Time
