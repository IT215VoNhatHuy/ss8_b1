from fastapi import FastAPI, Request, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime, timezone, date

app = FastAPI()

class CarrierSchema(BaseModel):
    code: str = Field(..., min_length=1)
    name: str = Field(..., min_length=3)
    max_weight_capacity: int = Field(..., gt=0)
    status: str = Field(...)

class CarrierUpdateSchema(BaseModel):
    max_weight_capacity: int = Field(..., gt=0)
    status: str = Field(...)

class ShipmentSchema(BaseModel):
    carrier_id: int = Field(..., gt=0)
    order_reference: str = Field(..., min_length=2)
    total_weight: int = Field(..., gt=0)
    dispatch_date: date
    shift: str = Field(...)

class APIResponse(BaseModel):
    statusCode: int
    message: str
    data: Optional[Any]
    error: Optional[str]
    timestamp: str
    path: str

def success_announcement(statusCode: int, message: str, data: Any, request: Request):
    return APIResponse (
        statusCode= statusCode,
        message=message,
        data=data,
        error=None,
        timestamp= datetime.now(timezone.utc).isoformat(),
        path= request.url.path
    )

def fail_announcement(statusCode: int, message: str, error: str, request: Request):
    raise HTTPException (
        status_code= statusCode,
        detail= {
            "status_code": statusCode,
            "message": message,
            "data": None,
            "error": error,
            "time_stamp": datetime.now(timezone.utc).isoformat(),
            "path": request.url.path
        }
    )

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]


# THÊM MỚI
@app.post("/carriers", status_code= status.HTTP_201_CREATED)
def add_carrier(request: Request, carrier: CarrierSchema):
    list_codes = [carrier.get('code') for carrier in carriers]

    new_status = carrier.status.upper()
    if new_status not in ["ACTIVE", "INACTIVE", "SUSPENDED"]:
        return fail_announcement(status.HTTP_422_UNPROCESSABLE_CONTENT, "Trạng thái không hợp lệ!", "INVALID STATUS", request)

    new_code = carrier.code.upper()
    if new_code in list_codes:
        return fail_announcement(status.HTTP_422_UNPROCESSABLE_CONTENT, "ID đã tồn tại!", "ID ALREADY EXIST", request)
    new_carrier = {
        "id": len(carriers) + 1,
        "code": new_code,
        "name": carrier.name,
        "max_weight_capacity": carrier.max_weight_capacity,
        "status": carrier.status
    }
    carriers.append(new_carrier)
    return success_announcement(status.HTTP_201_CREATED, "Thêm hãng vận chuyển mới thành công!", new_carrier, request)


# LẤY DANH SÁCH
@app.get("/carriers/get")
def get_list(request: Request):
    if len(carriers) == 0:
        return fail_announcement(status.HTTP_200_OK, "Danh sách hiện không có hãng vận chuyển nào.", "NO CONTENT", request)
    return success_announcement (status.HTTP_200_OK, "Lấy danh sách hãng thành công", carriers, request)


# LẤY THEO ID
@app.get("/carriers/{id}")
def get_carrier_by_id(id: int, request: Request):
    if len(carriers) == 0:
        return fail_announcement(status.HTTP_200_OK, "Danh sách hiện không có hãng vận chuyển nào.", "NO CONTENT", request)
    curr_carrier = next((carrier for carrier in carriers if id == carrier.get('id')), None)
    if not curr_carrier:
        return fail_announcement (status.HTTP_404_NOT_FOUND, "ID không tồn tại!", "CARRIERS NOT FOUND", request)
    return success_announcement (status.HTTP_200_OK, f"Tìm thấy hãng có ID {id}", curr_carrier, request)


# LẤY THEO THUỘC TÍNH
@app.get("/carrier/get")
def get_carrier_by_attribute(
    request: Request,
    keyword: Optional[str] = None, 
    status_input: Optional[str] = None, 
    min_weight: Optional[int] = None,
):
    filtered_carrier = carriers
    if not filtered_carrier:
        return fail_announcement(status.HTTP_200_OK, "Danh sách hiện không có hãng vận chuyển nào.", "NO CONTENT", request)
    
    if keyword:
        filtered_carrier = next((c for c in carriers if keyword.lower() in c.get('name').lower() or keyword.lower() in c.get('code').lower()), None)
    
    if status_input is not None:
        format_status = status_input.upper()
        if format_status not in ["ACTIVE", "INACTIVE", "SUSPENDED"]:
            fail_announcement(status.HTTP_422_UNPROCESSABLE_CONTENT, "Trạng thái không hợp lệ!", "INVALID STATUS", request)
        filtered_carrier = next((c for c in carriers if format_status in c.get('status')), None)
    
    if min_weight is not None:
        filtered_carrier = next((c for c in carriers if c.get('max_weight_capacity') >= min_weight), None)
    
    if not filtered_carrier:
        return fail_announcement (status.HTTP_404_NOT_FOUND, "Không tìm thấy hãng nào dựa trên bộ lọc!", "CARRIER NOT FOUND", request)
    return success_announcement (status.HTTP_200_OK, "Tìm thấy danh sách theo bộ lọc", filtered_carrier, request)


# CẬP NHẬT
@app.put("/carriers/{id}")
def update_carrier(id: int, carrier_update: CarrierUpdateSchema, request: Request):
    if len(carriers) == 0:
        return fail_announcement(status.HTTP_200_OK, "Danh sách hiện không có hãng vận chuyển nào.", "NO CONTENT", request)
    curr_carrier = next((carrier for carrier in carriers if id == carrier.get('id')), None)
    if not curr_carrier:
        return fail_announcement (status.HTTP_404_NOT_FOUND, "ID không tồn tại!", "CARRIERS NOT FOUND", request)

    new_status = carrier_update.status.upper()
    if new_status not in ["ACTIVE", "INACTIVE", "SUSPENDED"]:
        return fail_announcement(status.HTTP_422_UNPROCESSABLE_CONTENT, "Trạng thái không hợp lệ!", "INVALID STATUS", request)
    curr_carrier['status'] = new_status
    return success_announcement (status.HTTP_200_OK, "Cập nhật hãng vận chuyển thành công!", curr_carrier, request)


# XÓA HÃNG VẬN CHUYỂN
@app.delete("/carriers/{id}")
def delete_carrier(id: int, request: Request):
    if len(carriers) == 0:
        return fail_announcement(status.HTTP_200_OK, "Danh sách hiện không có hãng vận chuyển nào.", "NO CONTENT", request)
    curr_carrier = next((carrier for carrier in carriers if id == carrier.get('id')), None)
    if not curr_carrier:
        return fail_announcement (status.HTTP_404_NOT_FOUND, "ID không tồn tại!", "CARRIERS NOT FOUND", request)

    carriers.remove(curr_carrier)
    return success_announcement (status.HTTP_200_OK, "Xóa hãng vận chuyển thành công!", curr_carrier, request)


# THÊM MỚI 
@app.post("/shipment")
def add_shipment(request: Request, shipment: ShipmentSchema):
    new_shift = shipment.shift.upper()
    if new_shift not in ["MORNING", "AFTERNOON", "NOON"]:
        return fail_announcement(status.HTTP_422_UNPROCESSABLE_CONTENT, "Ca làm việc không hợp lệ!", "INVALID SHIFT", request)
    new_carrier_id = shipment.carrier_id
    new_total_weight = shipment.total_weight
    curr_carrier = next((c for c in carriers if c.get('id') == new_carrier_id), None)
    if not curr_carrier:
        return fail_announcement (status.HTTP_422_UNPROCESSABLE_CONTENT, "ID hãng không tồn tại trong danh sách!", "CARRIER ID NOT FOUND", request)
    if new_total_weight > curr_carrier.get('max_weight_capacity'):
        return fail_announcement (status.HTTP_422_UNPROCESSABLE_CONTENT, "Khối lượng chuyến hàng không được phép vượt quá năng lực vận chuyển tối đa!", "INVALID TOTAL WEIGHT", request)
    new_shipment = {
        "id": len(shipments) + 1,
        "carrier_id": new_carrier_id,
        "order_reference": shipment.order_reference,
        "total_weight": new_total_weight,
        "dispatch_date": shipment.dispatch_date,
        "shift": new_shift
    }
    shipments.append(new_shipment)
    return success_announcement (status.HTTP_201_CREATED, "Thêm đơn hàng mới thành công!", new_shipment, request)
    

# LẤY DANH SÁCH ĐƠN HÀNG
@app.get("/shipments")
def get_shipments(request: Request):
    if len(shipments) == 0:
        return fail_announcement (status.HTTP_404_NOT_FOUND, "Danh sách đơn hàng hiện đang rỗng!", "NO CONTENT", request)
    return success_announcement (status.HTTP_200_OK, "Lấy danh sách đơn hàng thành công", shipments, request)