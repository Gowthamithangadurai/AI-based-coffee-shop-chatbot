from sqlalchemy import (
    create_engine, Column, Integer, String,
    Float, Boolean, DateTime, ForeignKey, Text, Enum
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from datetime import datetime
import enum
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/coffee_shop")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class OrderStatus(str, enum.Enum):
    PENDING    = "pending"
    CONFIRMED  = "confirmed"
    PREPARING  = "preparing"
    READY      = "ready"
    DELIVERED  = "delivered"
    CANCELLED  = "cancelled"


class MenuItem(Base):
    __tablename__ = "menu_items"
    id               = Column(Integer, primary_key=True, index=True)
    name             = Column(String(100), nullable=False)
    category         = Column(String(50),  nullable=False)
    description      = Column(Text)
    price            = Column(Float,        nullable=False)
    is_available     = Column(Boolean,      default=True)
    preparation_time = Column(Integer,      default=5)
    created_at       = Column(DateTime,     default=datetime.utcnow)


class Customer(Base):
    __tablename__ = "customers"
    id         = Column(Integer, primary_key=True, index=True)
    name       = Column(String(100))
    session_id = Column(String(100), unique=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    orders     = relationship("Order", back_populates="customer")


class Order(Base):
    __tablename__ = "orders"
    id           = Column(Integer, primary_key=True, index=True)
    customer_id  = Column(Integer, ForeignKey("customers.id"))
    status       = Column(Enum(OrderStatus), default=OrderStatus.PENDING)
    total_amount = Column(Float,   default=0.0)
    notes        = Column(Text)
    created_at   = Column(DateTime, default=datetime.utcnow)
    updated_at   = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    customer     = relationship("Customer", back_populates="orders")
    items        = relationship("OrderItem", back_populates="order")
    bill         = relationship("Bill", back_populates="order", uselist=False)


class OrderItem(Base):
    __tablename__ = "order_items"
    id           = Column(Integer, primary_key=True, index=True)
    order_id     = Column(Integer, ForeignKey("orders.id"))
    menu_item_id = Column(Integer, ForeignKey("menu_items.id"))
    quantity     = Column(Integer, default=1)
    unit_price   = Column(Float)
    subtotal     = Column(Float)
    order        = relationship("Order",    back_populates="items")
    menu_item    = relationship("MenuItem")


class Bill(Base):
    __tablename__ = "bills"
    id         = Column(Integer, primary_key=True, index=True)
    order_id   = Column(Integer, ForeignKey("orders.id"), unique=True)
    subtotal   = Column(Float)
    tax        = Column(Float)
    total      = Column(Float)
    is_paid    = Column(Boolean,  default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    order      = relationship("Order", back_populates="bill")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    Base.metadata.create_all(bind=engine)
    _seed_menu()


def _seed_menu():
    db = SessionLocal()
    try:
        if db.query(MenuItem).count() > 0:
            return
        items = [
            # Hot Drinks
            MenuItem(name="Espresso",    category="Hot Drinks", description="Strong Italian coffee shot",       price=2.50, preparation_time=3),
            MenuItem(name="Americano",   category="Hot Drinks", description="Espresso diluted with hot water",  price=3.00, preparation_time=3),
            MenuItem(name="Cappuccino",  category="Hot Drinks", description="Espresso with steamed milk foam",  price=3.50, preparation_time=5),
            MenuItem(name="Latte",       category="Hot Drinks", description="Espresso with lots of steamed milk", price=3.75, preparation_time=5),
            MenuItem(name="Mocha",       category="Hot Drinks", description="Espresso with chocolate & milk",   price=4.00, preparation_time=5),
            # Cold Drinks
            MenuItem(name="Iced Latte",  category="Cold Drinks", description="Chilled espresso with cold milk", price=4.00, preparation_time=4),
            MenuItem(name="Cold Brew",   category="Cold Drinks", description="12-hour steeped cold coffee",     price=4.50, preparation_time=2),
            MenuItem(name="Frappuccino", category="Cold Drinks", description="Blended iced coffee drink",       price=5.00, preparation_time=6),
            MenuItem(name="Iced Matcha", category="Cold Drinks", description="Japanese matcha with cold milk",  price=4.50, preparation_time=4),
            # Food
            MenuItem(name="Croissant",       category="Food", description="Buttery French pastry",        price=2.50, preparation_time=2),
            MenuItem(name="Blueberry Muffin",category="Food", description="Fresh baked muffin",           price=2.75, preparation_time=2),
            MenuItem(name="Avocado Toast",   category="Food", description="Sourdough with avocado",       price=6.50, preparation_time=8),
            MenuItem(name="Chocolate Cake",  category="Food", description="Rich dark chocolate slice",    price=4.00, preparation_time=2),
            MenuItem(name="Caesar Salad",    category="Food", description="Classic caesar with croutons", price=7.50, preparation_time=10, is_available=False),
        ]
        db.add_all(items)
        db.commit()
        print("✅ Menu seeded!")
    except Exception as e:
        db.rollback()
        print(f"Seed error: {e}")
    finally:
        db.close()
