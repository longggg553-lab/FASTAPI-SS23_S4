from datetime import datetime, timedelta, timezone
import time
import uuid

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt


app = FastAPI(title="Online Exam System")


# ============================================================
# CONFIG
# ============================================================

SECRET_KEY = "training-secret-key"
ALGORITHM = "HS256"

ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:5173",
]


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=[
        "GET",
        "POST",
        "PATCH",
        "OPTIONS",
    ],
    allow_headers=[
        "Authorization",
        "Content-Type",
    ],
)


# ============================================================
# SAMPLE USERS
# ============================================================

USERS = {
    "admin01": {
        "username": "admin01",
        "role": "admin",
        "is_active": True,
    },
    "student01": {
        "username": "student01",
        "role": "user",
        "is_active": True,
    },
    "student02": {
        "username": "student02",
        "role": "user",
        "is_active": True,
    },
}


# ============================================================
# SAMPLE EXAMS
# ============================================================

EXAMS = [
    {
        "id": 1,
        "name": "Python Basic",
        "is_locked": False,
    },
    {
        "id": 2,
        "name": "FastAPI Security",
        "is_locked": False,
    },
]


# ============================================================
# SAMPLE RESULTS
# ============================================================

RESULTS = [
    {
        "id": 1,
        "username": "student01",
        "exam_id": 1,
        "score": 85,
    },
    {
        "id": 2,
        "username": "student02",
        "exam_id": 1,
        "score": 90,
    },
]


# ============================================================
# JWT
# ============================================================

def create_token(username: str, role: str):
    expire = datetime.now(timezone.utc) + timedelta(minutes=30)

    payload = {
        "sub": username,
        "role": role,
        "exp": expire,
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM,
    )


# ============================================================
# MIDDLEWARE
# ============================================================

@app.middleware("http")
async def request_middleware(
    request: Request,
    call_next,
):
    request_id = str(uuid.uuid4())
    start_time = time.perf_counter()

    # Không chặn OPTIONS.
    # CORS middleware sẽ xử lý preflight.
    if request.method == "OPTIONS":
        response = await call_next(request)

        process_time = time.perf_counter() - start_time

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = (
            f"{process_time:.6f}"
        )

        return response

    response = await call_next(request)

    process_time = time.perf_counter() - start_time

    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time"] = (
        f"{process_time:.6f}"
    )

    print(
        f"[REQUEST] "
        f"id={request_id} "
        f"method={request.method} "
        f"path={request.url.path} "
        f"status={response.status_code} "
        f"time={process_time:.6f}s"
    )

    return response


# ============================================================
# AUTHENTICATION DEPENDENCY
# ============================================================

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login"
)


def get_current_user(
    token: str = Depends(oauth2_scheme),
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={
            "WWW-Authenticate": "Bearer"
        },
    )

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
        )

        username = payload.get("sub")

        if not username:
            raise credentials_exception

    except JWTError:
        raise credentials_exception

    user = USERS.get(username)

    if user is None:
        raise credentials_exception

    if not user["is_active"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )

    return user


# ============================================================
# AUTHORIZATION DEPENDENCY
# ============================================================

def require_admin(
    current_user: dict = Depends(get_current_user),
):
    if current_user["role"] != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin permission required",
        )

    return current_user


# ============================================================
# PUBLIC HEALTH
# ============================================================

@app.get("/health")
def health():
    return {
        "status": "UP"
    }


# ============================================================
# DEMO LOGIN
# ============================================================

@app.post("/auth/login")
def login(username: str, role: str):
    user = USERS.get(username)

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="User not found",
        )

    if not user["is_active"]:
        raise HTTPException(
            status_code=403,
            detail="User account is inactive",
        )

    # Role được lấy từ hệ thống,
    # không tin role do client gửi lên.
    token = create_token(
        username=username,
        role=user["role"],
    )

    return {
        "access_token": token,
        "token_type": "bearer",
    }


# ============================================================
# GET EXAMS
# ============================================================

@app.get("/exams")
def get_exams(
    current_user: dict = Depends(get_current_user),
):
    return {
        "items": EXAMS
    }


# ============================================================
# GET CURRENT USER RESULTS
# ============================================================

@app.get("/users/me/results")
def get_my_results(
    current_user: dict = Depends(get_current_user),
):
    username = current_user["username"]

    my_results = [
        result
        for result in RESULTS
        if result["username"] == username
    ]

    return {
        "items": my_results
    }


# ============================================================
# GET USER RESULTS BY USERNAME
# ============================================================

@app.get("/users/{username}/results")
def get_user_results(
    username: str,
    current_user: dict = Depends(get_current_user),
):
    # User chỉ được xem dữ liệu của chính mình.
    if current_user["role"] != "admin":
        if current_user["username"] != username:
            raise HTTPException(
                status_code=403,
                detail="You can only view your own results",
            )

    target_user = USERS.get(username)

    if target_user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    results = [
        result
        for result in RESULTS
        if result["username"] == username
    ]

    return {
        "username": username,
        "items": results,
    }


# ============================================================
# CREATE EXAM - ADMIN ONLY
# ============================================================

@app.post("/admin/exams")
def create_exam(
    name: str,
    current_user: dict = Depends(require_admin),
):
    new_id = max(
        [exam["id"] for exam in EXAMS],
        default=0,
    ) + 1

    exam = {
        "id": new_id,
        "name": name,
        "is_locked": False,
    }

    EXAMS.append(exam)

    return {
        "message": "Exam created",
        "exam": exam,
        "created_by": current_user["username"],
    }


# ============================================================
# LOCK EXAM - ADMIN ONLY
# ============================================================

@app.patch("/admin/exams/{exam_id}/lock")
def lock_exam(
    exam_id: int,
    current_user: dict = Depends(require_admin),
):
    exam = next(
        (
            exam
            for exam in EXAMS
            if exam["id"] == exam_id
        ),
        None,
    )

    if exam is None:
        raise HTTPException(
            status_code=404,
            detail="Exam not found",
        )

    exam["is_locked"] = True

    return {
        "message": "Exam locked",
        "exam": exam,
        "locked_by": current_user["username"],
    }


# ============================================================
# DELETE EXAM - ADMIN ONLY
# ============================================================

@app.delete("/admin/exams/{exam_id}")
def delete_exam(
    exam_id: int,
    current_user: dict = Depends(require_admin),
):
    exam_index = next(
        (
            index
            for index, exam in enumerate(EXAMS)
            if exam["id"] == exam_id
        ),
        None,
    )

    if exam_index is None:
        raise HTTPException(
            status_code=404,
            detail="Exam not found",
        )

    deleted_exam = EXAMS.pop(exam_index)

    return {
        "message": "Exam deleted",
        "exam": deleted_exam,
        "deleted_by": current_user["username"],
    }


# ============================================================
# GET ALL RESULTS - ADMIN ONLY
# ============================================================

@app.get("/admin/results")
def get_all_results(
    current_user: dict = Depends(require_admin),
):
    return {
        "items": RESULTS
    }
