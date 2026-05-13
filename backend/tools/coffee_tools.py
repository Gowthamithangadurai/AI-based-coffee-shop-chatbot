from langchain_core.tools import tool
from typing import Optional
from db.models import SessionLocal, MenuItem, Customer, Order, OrderItem, Bill, OrderStatus
import json


def _db():
    return SessionLocal()


@tool
def get_menu(category: Optional[str] = None) -> str:
    """Show the coffee shop menu. category can be 'Hot Drinks', 'Cold Drinks', or 'Food'. Leave empty for full menu."""
    db = _db()
    try:
        q = db.query(MenuItem)
        if category:
            q = q.filter(MenuItem.category.ilike(f"%{category}%"))
        rows = q.all()
        if not rows:
            return "No items found."

        grouped: dict = {}
        for r in rows:
            grouped.setdefault(r.category, []).append(r)

        out = "☕ OUR MENU\n" + "─" * 38 + "\n"
        for cat, items in grouped.items():
            out += f"\n▸ {cat}\n"
            for i in items:
                tag = "✅" if i.is_available else "❌ unavailable"
                out += f"  {i.name} — ${i.price:.2f}  {tag}\n"
                out += f"    {i.description} | ⏱ {i.preparation_time} min\n"
        return out
    finally:
        db.close()


@tool
def check_availability(item_name: str) -> str:
    """Check if a specific menu item is available right now."""
    db = _db()
    try:
        item = db.query(MenuItem).filter(MenuItem.name.ilike(f"%{item_name}%")).first()
        if not item:
            return f"❌ '{item_name}' is not on our menu."
        if item.is_available:
            return f"✅ {item.name} is available — ${item.price:.2f} (ready in {item.preparation_time} min)"
        return f"❌ {item.name} is currently unavailable. Sorry about that!"
    finally:
        db.close()


@tool
def place_order(session_id: str, items: str, customer_name: Optional[str] = None, notes: Optional[str] = None) -> str:
    """Place a customer order.
    session_id: unique session string for the customer.
    items: JSON array like '[{\"name\": \"Latte\", \"quantity\": 2}]'
    customer_name: optional name.
    notes: optional special instructions.
    """
    db = _db()
    try:
        try:
            order_items = json.loads(items)
        except Exception:
            return "❌ Could not read items. Please list them clearly."

        # Get or create customer
        customer = db.query(Customer).filter(Customer.session_id == session_id).first()
        if not customer:
            customer = Customer(session_id=session_id, name=customer_name or "Guest")
            db.add(customer)
            db.flush()

        order = Order(customer_id=customer.id, notes=notes)
        db.add(order)
        db.flush()

        total = 0.0
        added, skipped = [], []

        for req in order_items:
            name = req.get("name", "")
            qty  = int(req.get("quantity", 1))
            item = db.query(MenuItem).filter(MenuItem.name.ilike(f"%{name}%")).first()

            if not item:
                skipped.append(f"{name} (not on menu)")
                continue
            if not item.is_available:
                skipped.append(f"{item.name} (unavailable)")
                continue

            sub = item.price * qty
            total += sub
            db.add(OrderItem(order_id=order.id, menu_item_id=item.id,
                             quantity=qty, unit_price=item.price, subtotal=sub))
            added.append(f"  • {qty}× {item.name}  ${sub:.2f}")

        if not added:
            db.rollback()
            return "❌ None of the requested items could be added: " + ", ".join(skipped)

        order.total_amount = total
        order.status = OrderStatus.CONFIRMED
        db.commit()

        result  = f"✅ Order #{order.id} confirmed!\n\n"
        result += "📋 Items:\n" + "\n".join(added)
        result += f"\n\n💰 Total: ${total:.2f}"
        if skipped:
            result += f"\n⚠️ Skipped: {', '.join(skipped)}"
        return result

    except Exception as e:
        db.rollback()
        return f"❌ Error placing order: {e}"
    finally:
        db.close()


@tool
def get_order_status(session_id: str, order_id: Optional[int] = None) -> str:
    """Check the status of a customer's orders.
    Pass order_id to check a specific order, or leave empty to see all recent orders."""
    db = _db()
    try:
        customer = db.query(Customer).filter(Customer.session_id == session_id).first()
        if not customer:
            return "No orders found for your session."

        q = db.query(Order).filter(Order.customer_id == customer.id)
        if order_id:
            q = q.filter(Order.id == order_id)
        orders = q.order_by(Order.created_at.desc()).limit(5).all()

        if not orders:
            return "You have no orders yet."

        icons = {"pending": "🕐", "confirmed": "✅", "preparing": "👨‍🍳",
                 "ready": "🔔", "delivered": "🎉", "cancelled": "❌"}

        out = "📦 YOUR ORDERS\n" + "─" * 38 + "\n"
        for o in orders:
            icon = icons.get(o.status.value, "📋")
            out += f"\nOrder #{o.id}  {icon} {o.status.value.upper()}\n"
            out += f"  Placed: {o.created_at.strftime('%I:%M %p')}\n"
            for oi in o.items:
                out += f"  • {oi.quantity}× {oi.menu_item.name}\n"
            out += f"  Total: ${o.total_amount:.2f}\n"
        return out
    finally:
        db.close()


@tool
def generate_bill(session_id: str, order_id: int) -> str:
    """Generate a bill/receipt for a specific order."""
    db = _db()
    try:
        customer = db.query(Customer).filter(Customer.session_id == session_id).first()
        if not customer:
            return "❌ Customer not found."

        order = db.query(Order).filter(
            Order.id == order_id, Order.customer_id == customer.id
        ).first()
        if not order:
            return f"❌ Order #{order_id} not found."

        bill = db.query(Bill).filter(Bill.order_id == order_id).first()
        if not bill:
            sub   = order.total_amount
            tax   = round(sub * 0.08, 2)
            total = round(sub + tax, 2)
            bill  = Bill(order_id=order_id, subtotal=sub, tax=tax, total=total)
            db.add(bill)
            db.commit()
            db.refresh(bill)

        out  = f"\n🧾 BILL — Order #{order_id}\n" + "═" * 35 + "\n"
        out += f"  Customer : {customer.name}\n"
        out += f"  Date     : {order.created_at.strftime('%b %d, %Y  %I:%M %p')}\n\n"
        out += "  Items:\n"
        for oi in order.items:
            out += f"    {oi.quantity}× {oi.menu_item.name}  ${oi.subtotal:.2f}\n"
        out += "\n" + "─" * 35 + "\n"
        out += f"  Subtotal : ${bill.subtotal:.2f}\n"
        out += f"  Tax (8%) : ${bill.tax:.2f}\n"
        out += f"  TOTAL    : ${bill.total:.2f}\n"
        out += "═" * 35 + "\n"
        out += "  Thank you! Come back soon ☕\n"
        return out
    finally:
        db.close()


ALL_TOOLS = [get_menu, check_availability, place_order, get_order_status, generate_bill]
