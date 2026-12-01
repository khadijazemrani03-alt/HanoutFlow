"""État de session partagé : navigation et paniers."""

from __future__ import annotations

import streamlit as st


def go(page: str, **kwargs) -> None:
    st.session_state["page"] = page
    for key, value in kwargs.items():
        st.session_state[key] = value
    st.rerun()


def set_page(page: str) -> None:
    st.session_state["page"] = page


def get_cart() -> list[dict]:
    return st.session_state.setdefault("cart", [])


def clear_cart() -> None:
    st.session_state["cart"] = []


def add_to_cart(product: dict, quantity: float = 1) -> tuple[bool, str]:
    if product["stock"] <= 0:
        return False, f"« {product['name']} » est en rupture de stock."
    cart = get_cart()
    existing = next((i for i in cart if i["product_id"] == product["id"]), None)
    if existing:
        if existing["quantity"] + quantity > product["stock"]:
            return False, f"Stock insuffisant : {product['stock']:g} disponible(s)."
        existing["quantity"] += quantity
    else:
        if quantity > product["stock"]:
            return False, f"Stock insuffisant : {product['stock']:g} disponible(s)."
        cart.append({
            "product_id": product["id"],
            "name": product["name"],
            "price": float(product["sale_price"]),
            "purchase_price": float(product.get("purchase_price", 0)),
            "quantity": float(quantity),
            "unit": product.get("unit", "pièce"),
            "stock": float(product["stock"]),
        })
    return True, f"« {product['name']} » ajouté au panier."


def remove_from_cart(product_id: int) -> None:
    st.session_state["cart"] = [
        i for i in get_cart() if i["product_id"] != product_id
    ]


def update_cart_quantity(product_id: int, quantity: float) -> None:
    for item in get_cart():
        if item["product_id"] == product_id:
            item["quantity"] = float(quantity)
            break


def cart_totals(discount: float = 0.0) -> dict:
    subtotal = round(sum(i["quantity"] * i["price"] for i in get_cart()), 2)
    discount = round(min(max(discount, 0), subtotal), 2)
    total = round(subtotal - discount, 2)
    cost = round(sum(i["quantity"] * i["purchase_price"] for i in get_cart()), 2)
    return {
        "subtotal": subtotal,
        "discount": discount,
        "total": total,
        "cost": cost,
        "margin": round(total - cost, 2),
        "count": len(get_cart()),
        "items": sum(i["quantity"] for i in get_cart()),
    }
