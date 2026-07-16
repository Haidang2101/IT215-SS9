from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field

app = FastAPI()

tickets_db = [
    {"id": 1, "movie_name": "Doctor Strange 3", "room_code": "IMAX-01", "quantity": 2, "status": "confirmed"},
    {"id": 2, "movie_name": "Avatar 3", "room_code": "PREMIUM-02", "quantity": 1, "status": "confirmed"}
]


class TicketCreate(BaseModel):
    movie_name: str = Field(..., min_length=1)
    room_code: str = Field(..., min_length=1)
    quantity: int = Field(..., ge=1, le=10)


def build_envelope(status_code: int, message: str, data, error, path: str):
    return {
        "statusCode": status_code,
        "message": message,
        "data": data,
        "error": error,
        "path": path
    }

@app.exception_handler(HTTPException)
def http_exception_handler(request: Request, exc: HTTPException):
    if isinstance(exc.detail, dict):
        message = exc.detail.get("message", "Đã có lỗi xảy ra")
        error = exc.detail.get("error", None)
    else:
        message = str(exc.detail)
        error = None

    return JSONResponse(
        status_code=exc.status_code,
        content=build_envelope(exc.status_code, message, None, error, str(request.url.path))
    )


@app.exception_handler(RequestValidationError)
def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=build_envelope(
            422,
            "Dữ liệu đầu vào không hợp lệ",
            None,
            str(exc.errors()),
            str(request.url.path)
        )
    )

@app.get("/tickets")
def get_tickets(request: Request):
    return build_envelope(
        200,
        "Lấy danh sách vé thành công!",
        tickets_db,
        None,
        str(request.url.path)
    )


@app.post("/tickets", status_code=status.HTTP_201_CREATED)
def create_ticket(ticket: TicketCreate, request: Request):
    for existing_ticket in tickets_db:
        if existing_ticket["movie_name"] == ticket.movie_name and existing_ticket["room_code"] == ticket.room_code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "message": "Lỗi: Vé xem phim tại phòng chiếu này đã được đặt!",
                    "error": "ERR-CINE-01: Ticket conflict for movie and room combination."
                }
            )

    new_ticket = {
        "id": len(tickets_db) + 1,
        "movie_name": ticket.movie_name,
        "room_code": ticket.room_code,
        "quantity": ticket.quantity,
        "status": "confirmed"
    }
    tickets_db.append(new_ticket)

    return build_envelope(
        201,
        "Đặt vé thành công!",
        new_ticket,
        None,
        str(request.url.path)
    )



@app.delete("/tickets/{ticket_id}")
def delete_ticket(ticket_id: int, request: Request):
    for ticket in tickets_db:
        if ticket["id"] == ticket_id:
            tickets_db.remove(ticket)
            return build_envelope(
                200,
                "Hủy vé thành công!",
                None,
                None,
                str(request.url.path)
            )

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={
            "message": "Lỗi: Không tìm thấy mã vé yêu cầu!",
            "error": "ERR-CINE-02: Ticket ID does not exist."
        }
    )