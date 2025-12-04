from fastapi import FastAPI, Depends, HTTPException, Request, Header
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel, Field
from typing import Optional, List, Literal, Any
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.security import OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta, timezone

# Import models
from models import Base, User, RawMaterialTraceRecord, BatchTraceRelation, QualityRiskWarning, Client, ProductionOrder, CoreEntityRelation

# Auth settings
SECRET_KEY = "change-this-secret-key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 8
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

# Database setup (SQLite)
SQLALCHEMY_DATABASE_URL = "sqlite:///./app.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create tables
Base.metadata.create_all(bind=engine)

# Seed an admin user if none exists
with SessionLocal() as db:
    admin = db.query(User).filter(User.username == "admin").first()
    if not admin:
        hashed = pwd_context.hash("admin123")
        admin = User(username="admin", hashed_password=hashed, role="admin")
        db.add(admin)
        db.commit()

# Dependency

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Auth schemas
class Token(BaseModel):
    access_token: str
    token_type: str

class UserRead(BaseModel):
    id: int
    username: str
    role: str
    class Config:
        from_attributes = True

# Section 5.2 schemas
# 5.2.1 RawMaterialTraceRecord
class RawMaterialTraceCreate(BaseModel):
    traceid: str = Field(min_length=1, max_length=32)
    materialbatchno: str = Field(min_length=1, max_length=20)
    tracecode: str = Field(min_length=1, max_length=36)
    supplierid: str = Field(min_length=1, max_length=20)
    purchaseorderid: str = Field(min_length=1, max_length=20)
    incominginspectionid: str = Field(min_length=1, max_length=32)
    receivetime: Optional[datetime] = None
    storagelocation: str = Field(min_length=1, max_length=50)
    usedrecords: List[dict] = Field(default_factory=list)
    remainingqty: float = 0.0
    tracestatus: Literal['In Stock','In Use','Consumed','Scrapped'] = 'In Stock'

class RawMaterialTraceRead(BaseModel):
    traceid: str
    materialbatchno: str
    tracecode: str
    supplierid: str
    purchaseorderid: str
    incominginspectionid: str
    receivetime: datetime
    storagelocation: str
    usedrecords: List[dict]
    remainingqty: float
    tracestatus: str
    class Config:
        from_attributes = True

# 5.2.2 BatchTraceRelation
class BatchTraceRelationCreate(BaseModel):
    relationid: str = Field(min_length=1, max_length=32)
    productbatchno: str = Field(min_length=1, max_length=20)
    producttracecode: str = Field(min_length=1, max_length=36)
    materialtracecode: str = Field(min_length=1, max_length=36)
    equipmentid: str = Field(min_length=1, max_length=20)
    processschemeid: str = Field(min_length=1, max_length=32)
    inspectionpersonid: str = Field(min_length=1, max_length=20)
    inspectiontime: Optional[datetime] = None
    relationstage: str = Field(min_length=1, max_length=30)
    relationstatus: Literal['Valid','Invalid','Pending Confirmation'] = 'Valid'

class BatchTraceRelationRead(BaseModel):
    relationid: str
    productbatchno: str
    producttracecode: str
    materialtracecode: str
    equipmentid: str
    processschemeid: str
    inspectionpersonid: str
    inspectiontime: datetime
    relationstage: str
    relationstatus: str
    class Config:
        from_attributes = True

# 5.2.3 QualityRiskWarning
class QualityRiskWarningCreate(BaseModel):
    warningid: str = Field(min_length=1, max_length=32)
    warningobject: Literal['Raw Material','Semi-Finished Product','Finished Product']
    objectid: str = Field(min_length=1, max_length=32)
    risktype: str = Field(min_length=1, max_length=50)
    risklevel: int = Field(ge=1, le=5, default=3)
    triggercondition: str
    triggertime: Optional[datetime] = None
    handlerid: str = Field(min_length=1, max_length=20)
    handlestatus: Literal['Pending Handling','In Handling','Closed'] = 'Pending Handling'
    handleresult: Optional[str] = None

class QualityRiskWarningRead(BaseModel):
    warningid: str
    warningobject: str
    objectid: str
    risktype: str
    risklevel: int
    triggercondition: str
    triggertime: datetime
    handlerid: str
    handlestatus: str
    handleresult: Optional[str]
    class Config:
        from_attributes = True

# 新增：客户表 Schemas
class ClientCreate(BaseModel):
    clientid: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=100)
    category: str = Field(min_length=1, max_length=30)
    contact: Optional[str] = Field(default=None, max_length=50)
    phone: Optional[str] = Field(default=None, max_length=30)
    email: Optional[str] = Field(default=None, max_length=100)
    startdate: Optional[datetime] = None
    level: Optional[str] = Field(default=None, max_length=20)

class ClientRead(BaseModel):
    clientid: str
    name: str
    category: str
    contact: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    startdate: Optional[datetime]
    level: Optional[str]
    class Config:
        from_attributes = True

# 新增：生产订单 Schemas
class ProductionOrderCreate(BaseModel):
    orderid: str = Field(min_length=1, max_length=32)
    clientid: str = Field(min_length=1, max_length=32)
    category: str = Field(min_length=1, max_length=30)
    status: Literal['设计阶段','生产阶段','检测阶段','已交付','已取消'] = '设计阶段'
    orderdate: Optional[datetime] = None
    duedate: Optional[datetime] = None
    completedate: Optional[datetime] = None
    amount: Optional[float] = None

class ProductionOrderRead(BaseModel):
    orderid: str
    clientid: str
    category: str
    status: str
    orderdate: datetime
    duedate: Optional[datetime]
    completedate: Optional[datetime]
    amount: Optional[float]
    class Config:
        from_attributes = True

# 新增：核心实体关联 Schemas
class CoreEntityRelationCreate(BaseModel):
    relationid: str = Field(min_length=1, max_length=32)
    entityatype: str = Field(min_length=1, max_length=30)
    entityaid: str = Field(min_length=1, max_length=64)
    entitybtype: str = Field(min_length=1, max_length=30)
    entitybid: str = Field(min_length=1, max_length=64)
    relationtype: str = Field(min_length=1, max_length=50)
    createdat: Optional[datetime] = None

class CoreEntityRelationRead(BaseModel):
    relationid: str
    entityatype: str
    entityaid: str
    entitybtype: str
    entitybid: str
    relationtype: str
    createdat: datetime
    class Config:
        from_attributes = True

app = FastAPI()

# Mount static files and set up templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

@app.get("/", response_model=dict)
async def root():
    return {"message": "Hello World"}

# Auth helpers
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)) -> Any:
    token = (authorization or "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def require_admin(user: Any = Depends(get_current_user)) -> Any:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin privileges required")
    return user

@app.post("/auth/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    access_token = create_access_token({"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/me", response_model=UserRead)
def me(current: User = Depends(get_current_user)):
    return current

# Dashboard route
@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

# CRUD for RawMaterialTraceRecord
@app.post("/raw-material-trace", response_model=RawMaterialTraceRead, status_code=201)
def create_raw_material_trace(payload: RawMaterialTraceCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    # uniqueness checks
    if db.query(RawMaterialTraceRecord).filter(RawMaterialTraceRecord.traceid == payload.traceid).first():
        raise HTTPException(status_code=400, detail="traceid already exists")
    if db.query(RawMaterialTraceRecord).filter(RawMaterialTraceRecord.tracecode == payload.tracecode).first():
        raise HTTPException(status_code=400, detail="tracecode already exists")
    receivetime = payload.receivetime or datetime.now(timezone.utc)
    record = RawMaterialTraceRecord(
        traceid=payload.traceid,
        materialbatchno=payload.materialbatchno,
        tracecode=payload.tracecode,
        supplierid=payload.supplierid,
        purchaseorderid=payload.purchaseorderid,
        incominginspectionid=payload.incominginspectionid,
        receivetime=receivetime,
        storagelocation=payload.storagelocation,
        usedrecords=payload.usedrecords,
        remainingqty=payload.remainingqty,
        tracestatus=payload.tracestatus,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record

@app.get("/raw-material-trace", response_model=List[RawMaterialTraceRead])
def list_raw_material_trace(db: Session = Depends(get_db)):
    return db.query(RawMaterialTraceRecord).order_by(RawMaterialTraceRecord.receivetime.desc()).all()

@app.get("/raw-material-trace/{traceid}", response_model=RawMaterialTraceRead)
def get_raw_material_trace(traceid: str, db: Session = Depends(get_db)):
    record = db.query(RawMaterialTraceRecord).filter(RawMaterialTraceRecord.traceid == traceid).first()
    if not record:
        raise HTTPException(status_code=404, detail="RawMaterialTraceRecord not found")
    return record

@app.delete("/raw-material-trace/{traceid}", status_code=204)
def delete_raw_material_trace(traceid: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    record = db.query(RawMaterialTraceRecord).filter(RawMaterialTraceRecord.traceid == traceid).first()
    if not record:
        raise HTTPException(status_code=404, detail="RawMaterialTraceRecord not found")
    db.delete(record)
    db.commit()
    return None

# CRUD for BatchTraceRelation
@app.post("/batch-trace-relations", response_model=BatchTraceRelationRead, status_code=201)
def create_batch_trace_relation(payload: BatchTraceRelationCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    if db.query(BatchTraceRelation).filter(BatchTraceRelation.relationid == payload.relationid).first():
        raise HTTPException(status_code=400, detail="relationid already exists")
    if db.query(BatchTraceRelation).filter(BatchTraceRelation.producttracecode == payload.producttracecode).first():
        raise HTTPException(status_code=400, detail="producttracecode already exists")
    # validate materialtracecode exists in RawMaterialTraceRecord
    if not db.query(RawMaterialTraceRecord).filter(RawMaterialTraceRecord.tracecode == payload.materialtracecode).first():
        raise HTTPException(status_code=400, detail="materialtracecode not found in raw material records")
    inspectiontime = payload.inspectiontime or datetime.now(timezone.utc)
    rel = BatchTraceRelation(
        relationid=payload.relationid,
        productbatchno=payload.productbatchno,
        producttracecode=payload.producttracecode,
        materialtracecode=payload.materialtracecode,
        equipmentid=payload.equipmentid,
        processschemeid=payload.processschemeid,
        inspectionpersonid=payload.inspectionpersonid,
        inspectiontime=inspectiontime,
        relationstage=payload.relationstage,
        relationstatus=payload.relationstatus,
    )
    db.add(rel)
    db.commit()
    db.refresh(rel)
    return rel

@app.get("/batch-trace-relations", response_model=List[BatchTraceRelationRead])
def list_batch_trace_relations(db: Session = Depends(get_db)):
    return db.query(BatchTraceRelation).order_by(BatchTraceRelation.inspectiontime.desc()).all()

@app.get("/batch-trace-relations/{relationid}", response_model=BatchTraceRelationRead)
def get_batch_trace_relation(relationid: str, db: Session = Depends(get_db)):
    rel = db.query(BatchTraceRelation).filter(BatchTraceRelation.relationid == relationid).first()
    if not rel:
        raise HTTPException(status_code=404, detail="BatchTraceRelation not found")
    return rel

@app.delete("/batch-trace-relations/{relationid}", status_code=204)
def delete_batch_trace_relation(relationid: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    rel = db.query(BatchTraceRelation).filter(BatchTraceRelation.relationid == relationid).first()
    if not rel:
        raise HTTPException(status_code=404, detail="BatchTraceRelation not found")
    db.delete(rel)
    db.commit()
    return None

# CRUD for QualityRiskWarning
@app.post("/quality-risk-warnings", response_model=QualityRiskWarningRead, status_code=201)
def create_quality_risk_warning(payload: QualityRiskWarningCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    if db.query(QualityRiskWarning).filter(QualityRiskWarning.warningid == payload.warningid).first():
        raise HTTPException(status_code=400, detail="warningid already exists")
    triggertime = payload.triggertime or datetime.now(timezone.utc)
    warn = QualityRiskWarning(
        warningid=payload.warningid,
        warningobject=payload.warningobject,
        objectid=payload.objectid,
        risktype=payload.risktype,
        risklevel=payload.risklevel,
        triggercondition=payload.triggercondition,
        triggertime=triggertime,
        handlerid=payload.handlerid,
        handlestatus=payload.handlestatus,
        handleresult=payload.handleresult,
    )
    db.add(warn)
    db.commit()
    db.refresh(warn)
    return warn

@app.get("/quality-risk-warnings", response_model=List[QualityRiskWarningRead])
def list_quality_risk_warnings(db: Session = Depends(get_db)):
    return db.query(QualityRiskWarning).order_by(QualityRiskWarning.triggertime.desc()).all()

@app.get("/quality-risk-warnings/{warningid}", response_model=QualityRiskWarningRead)
def get_quality_risk_warning(warningid: str, db: Session = Depends(get_db)):
    warn = db.query(QualityRiskWarning).filter(QualityRiskWarning.warningid == warningid).first()
    if not warn:
        raise HTTPException(status_code=404, detail="QualityRiskWarning not found")
    return warn

@app.delete("/quality-risk-warnings/{warningid}", status_code=204)
def delete_quality_risk_warning(warningid: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    warn = db.query(QualityRiskWarning).filter(QualityRiskWarning.warningid == warningid).first()
    if not warn:
        raise HTTPException(status_code=404, detail="QualityRiskWarning not found")
    db.delete(warn)
    db.commit()
    return None

# CRUD: Client
@app.post("/clients", response_model=ClientRead, status_code=201)
def create_client(payload: ClientCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    if db.query(Client).filter(Client.clientid == payload.clientid).first():
        raise HTTPException(status_code=400, detail="clientid already exists")
    obj = Client(
        clientid=payload.clientid,
        name=payload.name,
        category=payload.category,
        contact=payload.contact,
        phone=payload.phone,
        email=payload.email,
        startdate=payload.startdate,
        level=payload.level,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj

@app.get("/clients", response_model=List[ClientRead])
def list_clients(db: Session = Depends(get_db)):
    return db.query(Client).order_by(Client.name.asc()).all()

@app.delete("/clients/{clientid}", status_code=204)
def delete_client(clientid: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    obj = db.query(Client).filter(Client.clientid == clientid).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Client not found")
    db.delete(obj)
    db.commit()
    return None

# CRUD: ProductionOrder
@app.post("/production-orders", response_model=ProductionOrderRead, status_code=201)
def create_production_order(payload: ProductionOrderCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    if db.query(ProductionOrder).filter(ProductionOrder.orderid == payload.orderid).first():
        raise HTTPException(status_code=400, detail="orderid already exists")
    # client exists check
    if not db.query(Client).filter(Client.clientid == payload.clientid).first():
        raise HTTPException(status_code=400, detail="clientid not found")
    orderdate = payload.orderdate or datetime.now(timezone.utc)
    obj = ProductionOrder(
        orderid=payload.orderid,
        clientid=payload.clientid,
        category=payload.category,
        status=payload.status,
        orderdate=orderdate,
        duedate=payload.duedate,
        completedate=payload.completedate,
        amount=payload.amount,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj

@app.get("/production-orders", response_model=List[ProductionOrderRead])
def list_production_orders(db: Session = Depends(get_db)):
    return db.query(ProductionOrder).order_by(ProductionOrder.orderdate.desc()).all()

@app.delete("/production-orders/{orderid}", status_code=204)
def delete_production_order(orderid: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    obj = db.query(ProductionOrder).filter(ProductionOrder.orderid == orderid).first()
    if not obj:
        raise HTTPException(status_code=404, detail="ProductionOrder not found")
    db.delete(obj)
    db.commit()
    return None

# CRUD: CoreEntityRelation
@app.post("/core-entity-relations", response_model=CoreEntityRelationRead, status_code=201)
def create_core_entity_relation(payload: CoreEntityRelationCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    if db.query(CoreEntityRelation).filter(CoreEntityRelation.relationid == payload.relationid).first():
        raise HTTPException(status_code=400, detail="relationid already exists")
    created = payload.createdat or datetime.now(timezone.utc)
    obj = CoreEntityRelation(
        relationid=payload.relationid,
        entityatype=payload.entityatype,
        entityaid=payload.entityaid,
        entitybtype=payload.entitybtype,
        entitybid=payload.entitybid,
        relationtype=payload.relationtype,
        createdat=created,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj

@app.get("/core-entity-relations", response_model=List[CoreEntityRelationRead])
def list_core_entity_relations(db: Session = Depends(get_db)):
    return db.query(CoreEntityRelation).order_by(CoreEntityRelation.createdat.desc()).all()

@app.delete("/core-entity-relations/{relationid}", status_code=204)
def delete_core_entity_relation(relationid: str, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    obj = db.query(CoreEntityRelation).filter(CoreEntityRelation.relationid == relationid).first()
    if not obj:
        raise HTTPException(status_code=404, detail="CoreEntityRelation not found")
    db.delete(obj)
    db.commit()
    return None

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
